#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
评论情感分析模块

使用 SnowNLP 进行中文评论情感分析，计算：
1. 整体情感倾向
2. 按景点/城市的情感分布
3. 情感关键词提取（正面/负面）
4. 单景点深度分析
5. 维度评分（风景、服务、价格、交通）
6. 用户画像

防御性编程（防重复、防限流、防惰性计算）：
1. 全局去重：先提取唯一评论文本再调用API
2. 微批处理：每批20-50条，平滑QPS
3. 指数退避：429错误时强制休眠2s/4s/8s/16s
4. 强制落盘：API调用完成后立即写Parquet文件
"""

import json
import logging
import asyncio
import time
from collections import Counter
from datetime import datetime
from typing import Dict, List, Any, Optional

import jieba
import jieba.analyse
import pandas as pd
from pyspark.sql import DataFrame, SparkSession
from pyspark.sql import functions as F
from pyspark.sql.functions import col, avg, count, desc, pandas_udf, when, year, month
from pyspark.sql.types import DoubleType, StringType, MapType, StructType, StructField

from .config import SENTIMENT_ANALYSIS_OUTPUT, SENTIMENT_CONFIG

logger = logging.getLogger(__name__)

# ------------------------------------------------------------------ #
# SnowNLP 情感分析 (0成本，快速)
# ------------------------------------------------------------------ #
try:
    from snownlp import SnowNLP
    SNOWNLP_AVAILABLE = True
    print("[情感分析] 使用 SnowNLP 进行情感分析")
except ImportError as e:
    SNOWNLP_AVAILABLE = False
    print(f"[情感分析] SnowNLP 未安装，将使用简单情感词典: {e}")

# 移除DeepSeek LLM相关代码

# ------------------------------------------------------------------ #
# 简单情感词典（备选）
# ------------------------------------------------------------------ #
_POSITIVE = {
    "好","优秀","很棒","漂亮","美丽","壮观","值得","推荐","满意","开心",
    "愉快","惊喜","超值","完美","不错","喜欢","方便","干净","舒适","热情",
    "专业","有趣","震撼","难忘","性价比","划算","贴心","周到","丰富","精彩",
    "独特","清新","浪漫","温馨","刺激","放松","悠闲","便捷",
}
_NEGATIVE = {
    "差","糟糕","不好","失望","贵","脏","乱","拥挤","坑","骗","后悔",
    "不值","垃圾","恶心","讨厌","麻烦","困难","危险","吵","无聊","骗子",
}


def _sentiment_analyze_text(text: str) -> float:
    """
    模块级情感分析函数。
    返回 0~1 的情感得分（>0.5 为正面）。
    """
    if not text or len(text.strip()) < SENTIMENT_CONFIG["min_comment_length"]:
        return 0.5

    # 优先使用 SnowNLP (0成本，快速)
    if SNOWNLP_AVAILABLE:
        try:
            s = SnowNLP(text)
            return s.sentiments  # 返回 0~1 的情感得分
        except Exception as e:
            logger.warning(f"SnowNLP 分析失败: {e}")

    # 备选：简单词典
    words = jieba.lcut(text)
    pos = sum(1 for w in words if w in _POSITIVE)
    neg = sum(1 for w in words if w in _NEGATIVE)
    total = pos + neg
    return pos / total if total > 0 else 0.5


# 使用 pandas_udf 向量化执行，避免序列化问题
@pandas_udf(DoubleType())
def _sentiment_udf(series: pd.Series) -> pd.Series:
    """pandas_udf 版本的情感分析，支持向量化执行"""
    return series.apply(_sentiment_analyze_text)


# ------------------------------------------------------------------ #
# LLM 批量分析（使用 mapPartitions + asyncio）
# ------------------------------------------------------------------ #
_llm_analyzer = None

def _get_llm_analyzer():
    """获取 LLM 分析器单例"""
    global _llm_analyzer
    if _llm_analyzer is None and USE_LLM:
        try:
            _llm_analyzer = get_analyzer()
        except Exception as e:
            logger.warning(f"无法初始化 LLM 分析器: {e}")
    return _llm_analyzer


def _call_llm_with_retry(texts: list, analyzer, max_retries: int = 4) -> list:
    """
    带有指数退避重试机制的 LLM 调用
    防御性编程：捕获429限流错误，强制休眠 2s/4s/8s/16s
    """
    if not texts:
        return [analyzer._default_result() for _ in texts]

    base_sleep = 2  # 初始等待 2 秒

    for attempt in range(max_retries):
        try:
            # 真实 API 调用
            results = analyzer.analyze_batch(texts)
            # 调试：打印结果类型和内容
            print(f"[调试] API返回结果类型: {type(results)}")
            if results:
                print(f"[调试] 第一个结果类型: {type(results[0])}")
                print(f"[调试] 第一个结果keys: {list(results[0].keys()) if isinstance(results[0], dict) else '不是dict'}")
                # 调试：确保返回不是默认值
                default_count = sum(1 for r in results if r.get("sentiment_score", 0.5) == 0.5)
                if default_count > 0:
                    print(f"[警告] API 返回 {default_count}/{len(results)} 个默认结果!")
                    if default_count == len(results):
                        print(f"[严重] 批次全部返回默认值! 样本: {texts[0][:50]}..." if texts else "批次全部返回默认值!")
                    else:
                        # 至少有一些非默认结果，显示第一个非默认结果
                        non_default = [r for r in results if r.get("sentiment_score", 0.5) != 0.5]
                        if non_default:
                            print(f"[调试] 非默认结果示例: score={non_default[0].get('sentiment_score')}, category={non_default[0].get('category')}")
            return results
        except Exception as e:
            print(f"\n{'!'*60}")
            print(f"!!! API调用失败 (尝试 {attempt+1}/{max_retries}) !!!")
            print(f"!!! 错误类型: {type(e).__name__}")
            print(f"!!! 错误详情: {str(e)}")
            import traceback
            traceback.print_exc()
            print(f"!!! 样本文本: {texts[0][:100] if texts else '无文本'}")
            print('!'*60 + '\n')

            err_msg = str(e).lower()
            if "429" in err_msg or "rate limit" in err_msg or "too many requests" in err_msg:
                sleep_time = base_sleep * (2 ** attempt)  # 2s, 4s, 8s, 16s
                logger.warning(f"[限流拦截] 触发限流，等待 {sleep_time} 秒后进行第 {attempt+1} 次重试...")
                print(f"[限流拦截] 触发限流，等待 {sleep_time} 秒后进行第 {attempt+1} 次重试...")
                time.sleep(sleep_time)
            elif "500" in err_msg or "502" in err_msg or "503" in err_msg:
                # 服务器端错误，稍微等一下重试
                logger.warning(f"[服务端错误] 等待 5 秒后重试: {e}")
                time.sleep(5)
            else:
                # 其他代码错误（如格式不规范），不再重试
                logger.error(f"[严重错误] API 调用失败: {e}")
                print(f"[严重错误] API 调用失败: {e}")
                break

    # 所有重试均失败，返回默认中性兜底结果
    logger.error(f"[降级] API 重试全部失败，返回默认结果")
    return [analyzer._default_result() for _ in texts]


def _analyze_partition_llm(partition):
    """
    使用 asyncio 并发分析一个 partition 的所有评论
    防御性编程改进：
    1. 微批处理：每批 20-50 条，平滑 QPS
    2. 指数退避重试：捕获 429 错误
    3. 批次间休眠：避免瞬间高并发

    返回: 包含原始行数据和 LLM 分析结果的字典
    """
    analyzer = _get_llm_analyzer()
    if not analyzer:
        # 如果没有 LLM，返回默认结果
        for row in partition:
            row_dict = row.asDict() if hasattr(row, 'asDict') else dict(row)
            row_dict.update({
                "sentiment_score": 0.5,
                "sentiment_label": "中性",
                "category": "neutral",
                "positive_keywords": "[]",
                "negative_keywords": "[]",
                "aspect_scores": "{}",
                "user_persona": "",
                "core_complaint": "",
                "highlight_quote": ""
            })
            yield row_dict
        return

    # 收集该 partition 的所有文本
    partition_data = []
    total_rows = 0
    empty_comments = 0
    short_comments = 0
    valid_comments = 0

    for row in partition:
        total_rows += 1
        row_dict = row.asDict() if hasattr(row, 'asDict') else dict(row)
        comment = row_dict.get("comment_content", "")

        if not comment:
            empty_comments += 1
        elif len(comment.strip()) < SENTIMENT_CONFIG["min_comment_length"]:
            short_comments += 1
        else:
            valid_comments += 1
            partition_data.append({
                "row": row_dict,
                "text": comment[:500]  # 限制长度
            })

    # 调试信息
    if total_rows > 0:
        print(f"[分区调试] 分区处理统计: 总行数={total_rows}, 空评论={empty_comments}, 过短={short_comments}, 有效={valid_comments}")
        if empty_comments > 0 and empty_comments == total_rows:
            print(f"[分区调试] 警告: 整个分区所有评论都为空!")
            sample_row = next(iter(partition)).asDict() if hasattr(next(iter(partition)), 'asDict') else dict(next(iter(partition)))
            print(f"[分区调试] 样本行字段: {list(sample_row.keys())}")

    if not partition_data:
        print(f"[分区调试] 无有效评论，返回默认结果")
        for row in partition:
            row_dict = row.asDict() if hasattr(row, 'asDict') else dict(row)
            row_dict.update({
                "sentiment_score": 0.5,
                "sentiment_label": "中性",
                "category": "neutral",
                "positive_keywords": "[]",
                "negative_keywords": "[]",
                "aspect_scores": "{}",
                "user_persona": "",
                "core_complaint": "",
                "highlight_quote": ""
            })
            yield row_dict
        return

    # ===== 防御性编程：微批处理 =====
    BATCH_SIZE = 15  # 每批处理 15 条，避免JSON被截断
    MICRO_BATCH_SLEEP = 0.5  # 批次间强制休眠 0.5 秒，平滑全局 QPS

    batch_data = []
    for data in partition_data:
        batch_data.append(data)

        # 攒够一个批次，开始处理
        if len(batch_data) >= BATCH_SIZE:
            texts = [d["text"] for d in batch_data]
            print(f"[微批处理] 发送 {len(texts)} 条评论到 LLM...")
            results = _call_llm_with_retry(texts, analyzer)

            # 合并结果并 yield
            for i, r in enumerate(results):
                batch_data[i] = {**batch_data[i], **r}
                yield _format_result(batch_data[i])

            batch_data = []  # 清空批次
            time.sleep(MICRO_BATCH_SLEEP)  # 批次间休眠

    # 处理剩余的尾部数据
    if batch_data:
        texts = [d["text"] for d in batch_data]
        print(f"[微批处理] 处理尾部 {len(texts)} 条评论...")
        results = _call_llm_with_retry(texts, analyzer)
        for i, r in enumerate(results):
            batch_data[i] = {**batch_data[i], **r}
            yield _format_result(batch_data[i])


def _format_result(data_with_result: dict) -> dict:
    """格式化 LLM 返回结果为标准字段"""
    row_dict = data_with_result.get("row", data_with_result)
    # 确保 row_dict 是普通 dict，不是 Row 对象
    if hasattr(row_dict, 'asDict'):
        row_dict = row_dict.asDict()
    elif not isinstance(row_dict, dict):
        row_dict = dict(row_dict)

    r = {k: v for k, v in data_with_result.items() if k != "row"}

    # 防御性编程：确保所有值都不是 generator
    def _ensure_serializable(obj):
        import collections.abc
        if isinstance(obj, collections.abc.Generator):
            print(f"[警告] 发现 generator 对象: {type(obj)}")
            return list(obj)
        if isinstance(obj, (list, tuple)):
            return [_ensure_serializable(item) for item in obj]
        if isinstance(obj, dict):
            return {k: _ensure_serializable(v) for k, v in obj.items()}
        return obj

    r = _ensure_serializable(r)

    score = r.get("sentiment_score", 0.5)
    category = r.get("category", "neutral")

    # 修复：使用 sentiment_score 判断情感，而不是 category
    # 因为 API 可能返回正确的分数但 category 却是 neutral
    if score >= 0.6:
        label = "正面"
    elif score <= 0.4:
        label = "负面"
    else:
        label = "中性"

    row_dict.update({
        "sentiment_score": score,
        "sentiment_label": label,
        "category": category,
        "positive_keywords": json.dumps(r.get("positive_keywords", []), ensure_ascii=False),
        "negative_keywords": json.dumps(r.get("negative_keywords", []), ensure_ascii=False),
        "aspect_scores": json.dumps(r.get("aspect_scores", {}), ensure_ascii=False),
        "user_persona": r.get("user_persona", ""),
        "core_complaint": r.get("core_complaint", ""),
        "highlight_quote": r.get("highlight_quote", "")
    })
    return row_dict


class SentimentAnalyzer:
    """评论情感分析器（支持 SnowNLP）"""

    def __init__(self, spark_session: SparkSession):
        self.spark = spark_session
        self.use_snownlp = SNOWNLP_AVAILABLE
        if not SNOWNLP_AVAILABLE:
            self._init_simple_dict()

    def _init_simple_dict(self):
        """初始化实例级情感词典"""
        self.positive_words = _POSITIVE
        self.negative_words = _NEGATIVE

    # ------------------------------------------------------------------ #
    # 单条文本分析（Python 侧，非 Spark）
    # ------------------------------------------------------------------ #

    def analyze_sentiment(self, text: str) -> float:
        """分析单条文本情感得分（0~1）"""
        return _sentiment_analyze_text(text)

    # ------------------------------------------------------------------ #
    # 批量 DataFrame 分析
    # ------------------------------------------------------------------ #

    def analyze_comments_sentiment(self, comments_df: DataFrame, limit: int = None) -> DataFrame:
        """
        对评论 DataFrame 做情感打分。

        防御性编程（四步防线）：
        1. 全局去重：先提取唯一评论文本再调用API
        2. 微批处理：每批25条，批次间休眠0.5秒
        3. 指数退避：429错误时强制休眠2s/4s/8s/16s
        4. 强制落盘：API调用完成后立即写Parquet文件，阻断惰性计算

        Args:
            comments_df: 评论 DataFrame
            limit: 测试模式限制评论数量，None 表示全量分析

        使用 SnowNLP 进行分析，返回情感数据。
        """
        print("\n[情感分析] 开始分析评论情感...")
        logger.info("开始分析评论情感...")

        total_comments = comments_df.count()
        print(f"[情感分析] 原始评论总数: {total_comments}")
        logger.info(f"原始评论总数: {total_comments}")

        # 过滤有效评论
        valid = comments_df.filter(
            col("comment_content").isNotNull() &
            (col("comment_content") != "") &
            (F.length(col("comment_content")) >= SENTIMENT_CONFIG["min_comment_length"]) &
            (F.length(col("comment_content")) <= SENTIMENT_CONFIG["max_comment_length"])
        )

        # 测试模式：限制评论数量
        if limit:
            valid = valid.limit(limit)
            print(f"[情感分析] 测试模式：只处理前 {limit} 条评论")

        valid_count = valid.count()
        print(f"[情感分析] 有效评论: {valid_count} / {total_comments}")
        logger.info(f"有效评论: {valid_count} / {total_comments}")

        if self.use_snownlp:
            # ===== SnowNLP 情感分析：快速且0成本 =====
            print("[情感分析] 步骤1: 提取唯一评论文本进行去重...")
            unique_comments = valid.select("comment_content").distinct()
            unique_count = unique_comments.count()
            print(f"[情感分析] 去重后实际需要分析的文本条数: {unique_count}")
            logger.info(f"去重后唯一文本数: {unique_count} (原始: {valid_count})")

            if unique_count == 0:
                print("[情感分析] 没有有效评论，返回空结果")
                return valid

            # ===== 强制落盘路径 =====
            # 检查是否有已缓存的结果
            temp_path = SENTIMENT_ANALYSIS_OUTPUT.parent / "temp_scored_unique.parquet"

            # 检查缓存是否有效（数量匹配再去重去调用）
            cached_count = 0
            if temp_path.exists():
                try:
                    cached_df = self.spark.read.parquet(str(temp_path))
                    cached_count = cached_df.count()
                except:
                    cached_count = 0

            if temp_path.exists() and cached_count == unique_count:
                print(f"[情感分析] 检测到有效缓存: {cached_count} 条，匹配需求，直接使用")
                print("[情感分析] 如需重新分析，请删除缓存文件")
                safe_scored_unique_df = self.spark.read.parquet(str(temp_path))
            else:
                # ===== 步骤2：使用Spark的pandas_udf进行向量化分析 =====
                # 直接在Spark中向量化执行SnowNLP，速度快
                print("[情感分析] 正在使用 SnowNLP 进行情感打分...")
                logger.info("使用 SnowNLP 进行情感分析...")

                # 使用pandas_udf向量化执行
                scored_unique_df = unique_comments.withColumn(
                    "sentiment_score", _sentiment_udf(col("comment_content"))
                ).withColumn(
                    "sentiment_label",
                    when(col("sentiment_score") >= 0.6, "正面")
                    .when(col("sentiment_score") <= 0.4, "负面")
                    .otherwise("中性")
                )

                # 添加其他字段的默认值
                scored_unique_df = scored_unique_df.withColumn("category", col("sentiment_label"))
                scored_unique_df = scored_unique_df.withColumn("positive_keywords", F.lit("[]"))
                scored_unique_df = scored_unique_df.withColumn("negative_keywords", F.lit("[]"))
                scored_unique_df = scored_unique_df.withColumn("aspect_scores", F.lit("{}"))
                scored_unique_df = scored_unique_df.withColumn("user_persona", F.lit(""))
                scored_unique_df = scored_unique_df.withColumn("core_complaint", F.lit(""))
                scored_unique_df = scored_unique_df.withColumn("highlight_quote", F.lit(""))

                # ===== 步骤3：强制落盘！阻断惰性计算 =====
                print(f"[情感分析] 正在将结果落盘至 {temp_path} ...")
                scored_unique_df.write.mode("overwrite").parquet(str(temp_path))
                logger.info(f"结果已落盘: {temp_path}")

                # 重新读取落盘后的数据
                safe_scored_unique_df = self.spark.read.parquet(str(temp_path))

            print(f"[情感分析] 成功加载 {safe_scored_unique_df.count()} 条评分结果")

            # ===== 步骤5：将打分结果 Join 回原始的完整数据集 =====
            print("[情感分析] 步骤5: 将评分结果 Join 回原始数据集...")
            # 添加后缀避免列名冲突
            result = valid.join(
                safe_scored_unique_df.select(
                    "comment_content",
                    "sentiment_score",
                    "sentiment_label",
                    "category",
                    "positive_keywords",
                    "negative_keywords",
                    "aspect_scores",
                    "user_persona",
                    "core_complaint",
                    "highlight_quote"
                ),
                on="comment_content",
                how="left"
            )

            # 调试：打印前3条结果的 category
            print("[调试] 转换后检查前3条:")
            try:
                checked = result.limit(3).collect()
                for i, row in enumerate(checked):
                    print(f"  行{i}: category={row['category']}, score={row['sentiment_score']}")
            except Exception as e:
                print(f"[调试] 检查失败: {e}")

            # 添加更详细的调试：统计默认值比例
            try:
                score_stats = result.agg(
                    F.sum(F.when(F.col("sentiment_score") == 0.5, 1).otherwise(0)).alias("default_count"),
                    F.count("*").alias("total_count")
                ).collect()[0]
                default_count = score_stats["default_count"] or 0
                total_count = score_stats["total_count"] or 0

                if total_count > 0:
                    default_ratio = default_count / total_count * 100
                    print(f"[调试] 默认值统计: {default_count}/{total_count} ({default_ratio:.1f}%) 的评论得分为0.5")

                    if default_ratio == 100:
                        print("[⚠️ 严重警告] 所有情感得分都是默认值0.5！")
                        print("  可能原因:")
                        print("  1. API调用完全失败")
                        print("  2. 所有评论都被过滤（长度不足等）")
                        print("  3. 临时文件缓存了旧的默认结果")

                        # 检查safe_scored_unique_df中的得分
                        try:
                            temp_stats = safe_scored_unique_df.agg(
                                F.sum(F.when(F.col("sentiment_score") == 0.5, 1).otherwise(0)).alias("default_count"),
                                F.count("*").alias("total_count")
                            ).collect()[0]
                            temp_default = temp_stats["default_count"] or 0
                            temp_total = temp_stats["total_count"] or 0
                            print(f"[调试] 临时文件得分: {temp_default}/{temp_total} ({temp_default/temp_total*100:.1f}%) 为0.5")
                        except Exception as e:
                            print(f"[调试] 检查临时文件失败: {e}")
            except Exception as e:
                print(f"[调试] 统计默认值失败: {e}")

            print("[情感分析] LLM 评论情感分析完成")
            logger.info("LLM 评论情感分析完成")
        else:
            # 使用简单的情感分析
            print("[情感分析] 正在对评论进行情感打分 (请稍候)...")
            result = valid.withColumn(
                "sentiment_score", _sentiment_udf(col("comment_content"))
            ).withColumn(
                "sentiment_label",
                when(col("sentiment_score") >= 0.7, "正面")
                .when(col("sentiment_score") <= 0.3, "负面")
                .otherwise("中性"),
            ).withColumn("category", col("sentiment_label"))
            # 添加 LLM 字段的空值
            result = result.withColumn("positive_keywords", F.lit("[]"))
            result = result.withColumn("negative_keywords", F.lit("[]"))
            result = result.withColumn("aspect_scores", F.lit("{}"))
            result = result.withColumn("user_persona", F.lit(""))
            result = result.withColumn("core_complaint", F.lit(""))
            result = result.withColumn("highlight_quote", F.lit(""))
            print("[情感分析] 评论情感分析完成")

        return result

    # ------------------------------------------------------------------ #
    # 单景点深度分析
    # ------------------------------------------------------------------ #

    def analyze_single_spot(self, scored_df: DataFrame, poi_id: int) -> Optional[Dict[str, Any]]:
        """
        分析单个景点的深度数据

        Returns:
            包含以下内容的字典：
            - 基础信息 (poi_id, name, city)
            - 统计 (total_comments, avg_rating, rating_distribution)
            - 情感 (avg_sentiment, positive/negative/neutral_ratio, keywords)
            - 时间分布 (yearly, monthly)
        """
        print(f"[单景点分析] 开始分析 poi_id={poi_id}...")

        # 筛选该景点的评论
        spot_df = scored_df.filter(col("poi_id") == poi_id)
        total = spot_df.count()

        if total == 0:
            print(f"[单景点分析] poi_id={poi_id} 没有评论数据")
            return None

        print(f"[单景点分析] poi_id={poi_id} 有 {total} 条评论")

        # 1. 基础信息
        spot_info = spot_df.select("poi_id", "name", "city").limit(1).collect()
        if spot_info:
            name = spot_info[0]["name"]
            city = spot_info[0]["city"]
        else:
            name = None
            city = None

        # 2. 评分统计
        rating_stats = spot_df.agg(
            avg("user_rating").alias("avg_rating"),
            F.sum(when(col("user_rating") == 5, 1).otherwise(0)).alias("rating_5"),
            F.sum(when(col("user_rating") == 4, 1).otherwise(0)).alias("rating_4"),
            F.sum(when(col("user_rating") == 3, 1).otherwise(0)).alias("rating_3"),
            F.sum(when(col("user_rating") == 2, 1).otherwise(0)).alias("rating_2"),
            F.sum(when(col("user_rating") == 1, 1).otherwise(0)).alias("rating_1"),
        ).collect()[0]

        rating_distribution = {
            "5星": rating_stats["rating_5"] or 0,
            "4星": rating_stats["rating_4"] or 0,
            "3星": rating_stats["rating_3"] or 0,
            "2星": rating_stats["rating_2"] or 0,
            "1星": rating_stats["rating_1"] or 0,
        }

        # 3. 情感分析
        sentiment_stats = spot_df.agg(
            avg("sentiment_score").alias("avg_sentiment"),
            F.sum(when(col("sentiment_label") == "正面", 1).otherwise(0)).alias("positive"),
            F.sum(when(col("sentiment_label") == "负面", 1).otherwise(0)).alias("negative"),
            F.sum(when(col("sentiment_label") == "中性", 1).otherwise(0)).alias("neutral"),
        ).collect()[0]

        total_sentiment = total
        positive_ratio = (sentiment_stats["positive"] or 0) / total_sentiment * 100
        negative_ratio = (sentiment_stats["negative"] or 0) / total_sentiment * 100
        neutral_ratio = (sentiment_stats["neutral"] or 0) / total_sentiment * 100

        # 4. 提取情感关键词
        positive_keywords, negative_keywords = self._extract_sentiment_keywords(spot_df)

        # 5. 时间分布 - 年份
        yearly_data = []
        try:
            # 尝试从 publish_time 提取年份（包含评分和情感）
            yearly_df = spot_df.filter(col("publish_time").isNotNull())
            yearly_df = yearly_df.withColumn("year", year(col("publish_time")))
            yearly_agg = yearly_df.groupBy("year").agg(
                count("*").alias("count"),
                avg("user_rating").alias("avg_rating"),
                avg("sentiment_score").alias("avg_sentiment")
            ).orderBy("year")
            for r in yearly_agg.collect():
                yearly_data.append({
                    "year": int(r["year"]) if r["year"] else 0,
                    "count": int(r["count"]) if r["count"] else 0,
                    "avg_rating": round(float(r["avg_rating"] or 0), 2) if r["avg_rating"] else 0,
                    "avg_sentiment": round(float(r["avg_sentiment"] or 0), 3) if r["avg_sentiment"] else 0
                })
        except Exception as e:
            print(f"[单景点分析] 年份提取失败: {e}")

        # 6. 时间分布 - 月份（包含年份和情感得分）
        monthly_data = []
        try:
            monthly_df = spot_df.filter(col("publish_time").isNotNull())
            monthly_df = monthly_df.withColumn("year", year(col("publish_time")))
            monthly_df = monthly_df.withColumn("month", month(col("publish_time")))
            monthly_agg = monthly_df.groupBy("year", "month").agg(
                count("*").alias("count"),
                avg("sentiment_score").alias("avg_sentiment")
            ).orderBy("year", "month")
            for r in monthly_agg.collect():
                monthly_data.append({
                    "year": int(r["year"]) if r["year"] else 0,
                    "month": int(r["month"]) if r["month"] else 0,
                    "count": int(r["count"]) if r["count"] else 0,
                    "avg_sentiment": round(float(r["avg_sentiment"] or 0), 3) if r["avg_sentiment"] else 0
                })
        except Exception as e:
            print(f"[单景点分析] 月份提取失败: {e}")

        # 7. 提取多维度评分、用户画像、问题摘要、代表性评论
        aspect_scores_list = []
        user_personas = []
        core_complaints = []
        highlight_quotes = []

        try:
            # 获取有这些字段的评论数据
            detail_df = spot_df.select(
                "aspect_scores", "user_persona", "core_complaint", "highlight_quote"
            ).collect()

            for row in detail_df:
                # aspect_scores - 取非空的平均值 (Row对象用row[]访问)
                aspect_scores_str = row["aspect_scores"] if "aspect_scores" in row else "{}"
                if aspect_scores_str and aspect_scores_str != "{}":
                    try:
                        import ast
                        aspect_scores_dict = ast.literal_eval(aspect_scores_str)
                        if aspect_scores_dict:
                            aspect_scores_list.append(aspect_scores_dict)
                    except:
                        pass

                # user_persona - 收集非空的
                user_persona = row["user_persona"] if "user_persona" in row else ""
                if user_persona and str(user_persona) not in [str(p) for p in user_personas]:
                    user_personas.append(str(user_persona))

                # core_complaint - 收集非空的
                core_complaint = row["core_complaint"] if "core_complaint" in row else ""
                if core_complaint and len(str(core_complaint)) > 0:
                    if str(core_complaint) not in [str(c) for c in core_complaints] and len(core_complaints) < 5:
                        core_complaints.append(str(core_complaint))

                # highlight_quote - 收集代表性评论
                highlight_quote = row["highlight_quote"] if "highlight_quote" in row else ""
                if highlight_quote and len(str(highlight_quote)) > 10:
                    if str(highlight_quote) not in [str(q) for q in highlight_quotes] and len(highlight_quotes) < 4:
                        highlight_quotes.append(str(highlight_quote))
        except Exception as e:
            print(f"[单景点分析] 详细信息提取失败: {e}")

        # 计算平均 aspect_scores
        avg_aspect_scores = {}
        if aspect_scores_list:
            from collections import defaultdict
            aspect_totals = defaultdict(list)
            for scores in aspect_scores_list:
                for k, v in scores.items():
                    if isinstance(v, (int, float)):
                        aspect_totals[k].append(v)
            for k, v in aspect_totals.items():
                if v:
                    avg_aspect_scores[k] = round(sum(v) / len(v), 1)

        result = {
            "poi_id": poi_id,
            "name": name,
            "city": city,
            "statistics": {
                "total_comments": total,
                "avg_rating": float(rating_stats["avg_rating"] or 0),
                "rating_distribution": rating_distribution,
            },
            "sentiment": {
                "avg_sentiment": float(sentiment_stats["avg_sentiment"] or 0),
                "positive_ratio": round(positive_ratio, 2),
                "negative_ratio": round(negative_ratio, 2),
                "neutral_ratio": round(neutral_ratio, 2),
                "positive_keywords": positive_keywords,
                "negative_keywords": negative_keywords,
            },
            "temporal": {
                "yearly": yearly_data,
                "monthly": monthly_data,
            },
            # 新增：详细分析字段
            "aspect_scores": avg_aspect_scores if avg_aspect_scores else None,
            "user_personas": user_personas if user_personas else [],
            "core_complaints": core_complaints if core_complaints else [],
            "highlight_quotes": highlight_quotes if highlight_quotes else [],
        }

        print(f"[单景点分析] poi_id={poi_id} 分析完成")
        return result

    def _extract_sentiment_keywords(self, df: DataFrame, limit: int = 15) -> tuple:
        """从正面和负面评论中提取关键词"""
        # 需要过滤的地点相关词汇
        LOCATION_WORDS = {
            # 地名/位置词
            '上海', '外滩', '夜景', '黄浦江', '江边', '浦东', '浦西', '南京', '路', '街', '道',
            '北京', '故宫', '天安门', '长城', '景山', '北海', '公园', '什刹海',
            '杭州', '西湖', '断桥', '雷峰塔', '苏堤', '白堤', '灵隐', '宋城',
            '成都', '宽窄巷子', '锦里', '春熙路', '太古里', '杜甫草堂', '青羊宫',
            '重庆', '洪崖洞', '解放碑', '磁器口', '长江', '嘉陵江', '南山', '江北区',
            '西安', '城墙', '大雁塔', '小雁塔', '钟楼', '鼓楼', '回民街', '碑林',
            '广州', '珠江', '天河', '越秀公园', '中山纪念堂', '陈家祠', '沙面',
            '深圳', '世界之窗', '欢乐谷', '东部华侨城', '莲花山', '大小梅沙',
            '苏州', '拙政园', '狮子林', '虎丘', '留园', '周庄', '同里', '平江路',
            '南京', '中山陵', '夫子庙', '总统府', '玄武湖', '雨花台',
            '厦门', '鼓浪屿', '中山路', '曾厝垵', '环岛路', '南普陀',
            '青岛', '栈桥', '五四广场', '八大关', '崂山', '金沙滩', '银沙滩',
            '丽江', '古城', '大研古镇', '泸沽湖', '玉龙雪山', '束河',
            '大理', '古城', '洱海', '双廊', '苍山', '三塔',
            '三亚', '天涯海角', '亚龙湾', '大东海', '鹿回头', '南山文化旅游区',
            '黄山', '光明顶', '迎客松', '西海', '北海', '云谷', '温泉',
            '泰山', '玉皇顶', '岱庙', '中天门', '十八盘', '红门',
            '九寨沟', '五彩池', '珍珠滩', '诺日朗', '树正群海', '火花海',
            '峨眉山', '金顶', '万年寺', '清音阁', '报国寺', '伏虎寺',
            '乐山', '大佛', '凌云寺', '麻浩崖墓',
            '桂林', '漓江', '阳朔', '象山', '独秀峰', '芦笛岩', '七星岩',
            '昆明', '石林', '翠湖', '滇池', '西山', '龙门', '大观楼',
            '拉萨', '布达拉宫', '大昭寺', '八廓街', '纳木错', '羊卓雍错',
            '乌镇', '西栅', '东栅', '茅盾故居', '水上集市',
            '周庄', '双桥', '沈厅', '张厅', '全福寺', '迷楼',
            '威尼斯', '佛罗伦萨', '罗马', '巴黎', '伦敦', '纽约', '东京', '悉尼', '马尔代夫',
            # 方位词
            '上面', '下面', '前面', '后面', '左边', '右边', '对面', '旁边', '四周', '中间', '中心',
            '左侧', '右侧', '前方', '后方', '上方', '下方', '内外', '东西', '南北',
            # 旅游相关通用词
            '景点', '景区', '公园', '广场', '博物馆', '纪念馆', '展览馆', '大学', '校园',
            '门票', '票价', '票', '门票价格', '入场', '开放时间', '游览', '参观',
            '酒店', '民宿', '客栈', '宾馆', '饭店', '餐厅', '小吃', '美食',
            '地铁', '公交', '出租车', '打车', '停车', '停车场', '自驾', '包车',
            '天气', '气温', '温度', '下雨', '晴天', '阴天', '雪', '风', '雾',
            '人', '人太多', '人多', '人少', '排队', '拥挤', '堵车',
            '地方', '地方', '位置', '地方', '这里', '那里',
            '时间', '分钟', '小时', '天', '天', '天',
            '时候', '时候', '一次', '第一次', '第二次',
            '朋友', '家人', '情侣', '孩子', '老人', '父母',
            '公司', '同事', '领导', '员工',
            '照片', '图片', '手机', '相机', '摄像头',
            '电梯', '楼梯', '台阶', '山', '山', '路', '桥',
        }

        try:
            # 正面评论关键词
            positive_df = df.filter(col("sentiment_label") == "正面")
            positive_texts = " ".join(
                r["comment_content"]
                for r in positive_df.select("comment_content").limit(500).collect()
                if r["comment_content"]
            )
            positive_keywords = []
            if positive_texts:
                pos_kw = jieba.analyse.extract_tags(
                    positive_texts, topK=limit * 2, withWeight=False, allowPOS=("n", "ns", "v", "a", "ad", "an")
                )
                # 过滤地点词，获取真正有情感意义的词
                for kw in pos_kw:
                    if kw not in LOCATION_WORDS and len(kw) >= 2 and kw not in positive_keywords:
                        positive_keywords.append(kw)
                        if len(positive_keywords) >= limit:
                            break

            # 负面评论关键词
            negative_df = df.filter(col("sentiment_label") == "负面")
            negative_texts = " ".join(
                r["comment_content"]
                for r in negative_df.select("comment_content").limit(500).collect()
                if r["comment_content"]
            )
            negative_keywords = []
            if negative_texts:
                neg_kw = jieba.analyse.extract_tags(
                    negative_texts, topK=limit * 2, withWeight=False, allowPOS=("n", "ns", "v", "a", "ad", "an")
                )
                # 过滤地点词，获取真正有情感意义的词
                for kw in neg_kw:
                    if kw not in LOCATION_WORDS and len(kw) >= 2 and kw not in negative_keywords:
                        negative_keywords.append(kw)
                        if len(negative_keywords) >= limit:
                            break

            return positive_keywords, negative_keywords
        except Exception as e:
            print(f"[关键词提取] 失败: {e}")
            return [], []

    def analyze_all_spots(self, comments_df: DataFrame, spots_df: DataFrame) -> List[Dict[str, Any]]:
        """
        对所有景点进行深度分析

        Args:
            comments_df: 带有情感得分的评论DataFrame
            spots_df: 景点DataFrame

        Returns:
            每个景点的分析结果列表
        """
        print("\n[单景点分析] ================= 开始单景点深度分析 =================")
        logger.info("开始对所有景点进行深度分析...")

        # 先对评论进行情感打分
        print("[单景点分析] 步骤1: 对评论进行情感打分...")
        scored_df = self.analyze_comments_sentiment(comments_df)
        scored_df = scored_df.repartition(5).cache()
        scored_df.count()

        return self._run_single_spot_analysis(scored_df)

    def run_single_spot_with_scored_df(self, scored_df: DataFrame, spots_df: DataFrame) -> List[Dict[str, Any]]:
        """
        使用已评分的评论DataFrame进行单景点分析

        Args:
            scored_df: 已带有情感得分的评论DataFrame
            spots_df: 景点DataFrame

        Returns:
            每个景点的分析结果列表
        """
        print("\n[单景点分析] ================= 使用已有评分数据进行单景点分析 =================")
        logger.info("使用已有评分数据进行单景点深度分析...")
        return self._run_single_spot_analysis(scored_df)

    def _run_single_spot_analysis(self, scored_df: DataFrame) -> List[Dict[str, Any]]:
        """内部方法：执行单景点分析核心逻辑"""
        # 获取所有有评论的景点poi_id
        print("[单景点分析] 步骤2: 获取有评论的景点列表...")
        poi_ids = [
            r["poi_id"]
            for r in scored_df.select("poi_id").distinct().collect()
        ]
        print(f"[单景点分析] 共有 {len(poi_ids)} 个景点有评论数据")

        # 对每个景点进行分析
        results = []
        for i, poi_id in enumerate(poi_ids):
            if (i + 1) % 50 == 0:
                print(f"[单景点分析] 进度: {i+1}/{len(poi_ids)}")

            result = self.analyze_single_spot(scored_df, poi_id)
            if result:
                results.append(result)

        print(f"[单景点分析] ================= 分析完成，共 {len(results)} 个景点 =================")

        # 保存结果
        self.save_single_spot_results(results)

        return results

    def save_single_spot_results(self, results: List[Dict[str, Any]]):
        """保存单景点分析结果到JSON文件"""
        output_file = SENTIMENT_ANALYSIS_OUTPUT.parent / "sentiment_analysis_spots.json"
        try:
            with open(output_file, "w", encoding="utf-8") as f:
                json.dump({"spot_analysis": results}, f, ensure_ascii=False, indent=2, default=str)
            logger.info(f"单景点分析结果已保存到: {output_file}")
            print(f"[单景点分析] 结果已保存到: {output_file}")
        except Exception as e:
            logger.error(f"保存单景点分析结果失败: {e}")
            print(f"[单景点分析] 保存失败: {e}")

    # ------------------------------------------------------------------ #
    # 主入口
    # ------------------------------------------------------------------ #

    def run_all_analysis(self, comments_df: DataFrame, limit: int = 0) -> Dict[str, Any]:
        """
        运行完整情感分析流程，保存结果到 JSON

        Args:
            comments_df: 评论 DataFrame
            limit: 测试模式限制评论数量，0=全量
        """
        print("\n[情感分析] ================= 开始运行情感分析 =================")
        logger.info("开始运行所有情感分析...")
        try:
            print("[情感分析] 步骤1: 对评论进行情感打分...")
            scored_df = self.analyze_comments_sentiment(comments_df, limit=limit)

            # 🚀 核心优化：缓存情感结果（否则 SnowNLP 会重复跑！！）
            scored_df = scored_df.repartition(5).cache()
            scored_df.count()

            print("[情感分析] 步骤2: 汇总景点情感数据...")
            sentiment_summary = self.analyze_spot_sentiment_summary(scored_df)

            print("[情感分析] 步骤3: 提取评论关键词...")
            keywords = self.extract_keywords(scored_df)

            results = {
                "sentiment_analysis": sentiment_summary,
                "keywords": keywords,
                "analysis_method": "SnowNLP" if self.use_snownlp else "SimpleDictionary",
                "timestamp": datetime.now().isoformat(),  # 修复：不再用 Column 对象
            }
            print("[情感分析] 步骤4: 保存结果到JSON文件...")
            self.save_results(results)
            logger.info("情感分析完成")
            print("[情感分析] ================= 情感分析完成 =================")
            return results
        except Exception as e:
            logger.error(f"情感分析失败: {e}")
            raise

    def save_results(self, results: Dict[str, Any]):
        """保存分析结果到 JSON 文件"""
        try:
            with open(SENTIMENT_ANALYSIS_OUTPUT, "w", encoding="utf-8") as f:
                json.dump(results, f, ensure_ascii=False, indent=2, default=str)
            logger.info(f"情感分析结果已保存到: {SENTIMENT_ANALYSIS_OUTPUT}")
        except Exception as e:
            logger.error(f"保存情感分析结果失败: {e}")


if __name__ == "__main__":
    import logging
    from data_loader import DataLoader

    logging.basicConfig(level=logging.INFO)

    loader = DataLoader()
    try:
        df = loader.load_data()
        comments_df = loader.parse_comments_json(df)

        analyzer = SentimentAnalyzer(loader.spark)
        results = analyzer.run_all_analysis(comments_df)

        print("\n" + "=" * 60)
        print("情感分析测试完成")
        print("=" * 60)
        s = results["sentiment_analysis"]["overall"]
        print(f"\n总体情感分析:")
        print(f"  总评论数: {s['total_comments']}")
        print(f"  平均情感得分: {s['avg_sentiment']:.3f}")
        print(f"  正面比例: {s['positive_percentage']:.1f}%")
        print(f"  负面比例: {s['negative_percentage']:.1f}%")

        print(f"\nTop 10 关键词:")
        for i, kw in enumerate(results["keywords"][:10], 1):
            print(f"  {i}. {kw['word']} (权重: {kw['weight']:.3f})")
    finally:
        loader.stop_spark()