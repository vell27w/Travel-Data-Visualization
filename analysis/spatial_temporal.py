#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
时空特征分析模块

分析景点数据的空间和时间特征：
1. 空间分布分析（热力图、聚类）
2. 地理位置与评分/价格关系
3. 时间特征分析（评论时间分布）
"""

import json
import logging
from datetime import datetime
from typing import Dict, List, Any
from pyspark.sql import DataFrame, SparkSession
from pyspark.sql.functions import col, count, avg, desc, when, lit
from pyspark.sql.types import DoubleType
import pyspark.sql.functions as F

from .config import SPATIAL_ANALYSIS_OUTPUT, TEMPORAL_ANALYSIS_OUTPUT

logger = logging.getLogger(__name__)

# 用于安全收集数据（限制条数，防止OOM）
_COLLECT_LIMIT = 200


def _safe_collect(df: DataFrame, limit: int = _COLLECT_LIMIT) -> list:
    """限制条数后收集，避免大数据量OOM"""
    return df.limit(limit).collect()


def _has_col(df: DataFrame, name: str) -> bool:
    return name in df.columns


class SpatialTemporalAnalyzer:
    """时空特征分析器"""

    def __init__(self, spark_session: SparkSession):
        self.spark = spark_session

    # ------------------------------------------------------------------ #
    # 空间分析
    # ------------------------------------------------------------------ #

    def analyze_spatial_distribution(self, df: DataFrame) -> Dict[str, Any]:
        """分析景点空间分布（城市中心点、密度网格、热点区域）"""
        logger.info("分析空间分布...")

        spatial_df = df.filter(
            col("latitude").isNotNull() & col("longitude").isNotNull() &
            (col("latitude") != 0) & (col("longitude") != 0)
        )

        total_with_coords = spatial_df.count()
        total = df.count()
        logger.info(f"有坐标数据的景点: {total_with_coords}/{total}")

        if total_with_coords == 0:
            return {"error": "没有有效的坐标数据"}

        # 1. 城市坐标中心点
        city_centers = spatial_df.groupBy("city", "province").agg(
            count("*").alias("spot_count"),
            avg("latitude").alias("avg_latitude"),
            avg("longitude").alias("avg_longitude"),
            avg("rating").alias("avg_rating"),
            avg("price").alias("avg_price"),
        ).orderBy(desc("spot_count"))

        city_list = [
            {
                "city": r["city"],
                "province": r["province"],
                "spot_count": r["spot_count"],
                "latitude": float(r["avg_latitude"] or 0),
                "longitude": float(r["avg_longitude"] or 0),
                "avg_rating": float(r["avg_rating"] or 0),
                "avg_price": float(r["avg_price"] or 0),
            }
            for r in _safe_collect(city_centers)
        ]

        # 2. 坐标边界
        bounds_row = spatial_df.agg(
            F.min("latitude").alias("min_lat"),
            F.max("latitude").alias("max_lat"),
            F.min("longitude").alias("min_lng"),
            F.max("longitude").alias("max_lng"),
        ).collect()[0]

        # 3. 密度网格（0.5° × 0.5°）
        grid_size = 0.5
        gridded = spatial_df.withColumn(
            "lat_grid", F.floor(col("latitude") / grid_size) * grid_size
        ).withColumn(
            "lng_grid", F.floor(col("longitude") / grid_size) * grid_size
        )

        density_grid = gridded.groupBy("lat_grid", "lng_grid").agg(
            count("*").alias("spot_count"),
            avg("rating").alias("avg_rating"),
            avg("price").alias("avg_price"),
        ).orderBy(desc("spot_count"))

        grid_list = [
            {
                "latitude": float(r["lat_grid"] or 0),
                "longitude": float(r["lng_grid"] or 0),
                "spot_count": r["spot_count"],
                "avg_rating": float(r["avg_rating"] or 0),
                "avg_price": float(r["avg_price"] or 0),
            }
            for r in _safe_collect(density_grid, 50)
        ]

        # 4. 热点区域（≥5个景点的网格）
        hotspots = gridded.groupBy("lat_grid", "lng_grid").agg(
            count("*").alias("spot_count")
        ).filter(col("spot_count") >= 5).orderBy(desc("spot_count"))

        hotspot_list = [
            {
                "latitude": float(r["lat_grid"] or 0),
                "longitude": float(r["lng_grid"] or 0),
                "spot_count": r["spot_count"],
            }
            for r in _safe_collect(hotspots)
        ]

        logger.info(f"空间分析完成: {len(city_list)} 个城市, {len(hotspot_list)} 个热点")
        return {
            "city_centers": city_list,
            "bounds": {
                "min_latitude": float(bounds_row["min_lat"] or 0),
                "max_latitude": float(bounds_row["max_lat"] or 0),
                "min_longitude": float(bounds_row["min_lng"] or 0),
                "max_longitude": float(bounds_row["max_lng"] or 0),
            },
            "density_grid": grid_list,
            "hotspots": hotspot_list,
            "total_with_coordinates": total_with_coords,
            "coverage_percentage": round(total_with_coords / total * 100, 2),
        }

    def analyze_spatial_patterns(self, df: DataFrame) -> Dict[str, Any]:
        """分析省份评分/价格、景点等级、城市价格水平、经纬度相关性"""
        logger.info("分析空间模式...")

        spatial_df = df.filter(
            col("latitude").isNotNull() & col("longitude").isNotNull()
        )

        if spatial_df.count() == 0:
            return {"error": "没有有效的坐标数据"}

        # 省份评分
        province_stats = [
            {
                "province": r["province"],
                "spot_count": r["spot_count"],
                "avg_rating": float(r["avg_rating"] or 0),
                "avg_price": float(r["avg_price"] or 0),
                "avg_reviews": float(r["avg_reviews"] or 0),
            }
            for r in _safe_collect(
                spatial_df.groupBy("province").agg(
                    count("*").alias("spot_count"),
                    avg("rating").alias("avg_rating"),
                    avg("price").alias("avg_price"),
                    avg("review_count").alias("avg_reviews"),
                ).orderBy(desc("avg_rating"))
            )
        ]

        # 景点等级分析
        level_stats = []
        if "level" in df.columns:
            level_stats = [
                {
                    "level": r["level"],
                    "spot_count": r["spot_count"],
                    "avg_rating": float(r["avg_rating"] or 0),
                    "avg_price": float(r["avg_price"] or 0),
                }
                for r in _safe_collect(
                    spatial_df.filter(col("level").isNotNull())
                    .groupBy("level").agg(
                        count("*").alias("spot_count"),
                        avg("rating").alias("avg_rating"),
                        avg("price").alias("avg_price"),
                    ).orderBy("level")
                )
            ]

        # 城市价格水平（Top 20）
        city_price_stats = [
            {
                "city": r["city"],
                "province": r["province"],
                "spot_count": r["spot_count"],
                "avg_price": float(r["avg_price"] or 0),
            }
            for r in _safe_collect(
                spatial_df.groupBy("city", "province").agg(
                    count("*").alias("spot_count"),
                    avg("price").alias("avg_price"),
                ).filter(col("avg_price") > 0).orderBy(desc("avg_price")),
                20,
            )
        ]

        # 网格评分（1° × 1°）
        grid_size = 1.0
        grid_df = spatial_df.withColumn(
            "lat_grid", F.floor(col("latitude") / grid_size) * grid_size
        ).withColumn(
            "lng_grid", F.floor(col("longitude") / grid_size) * grid_size
        )

        grid_rating_stats = [
            {
                "latitude": float(r["lat_grid"] or 0),
                "longitude": float(r["lng_grid"] or 0),
                "spot_count": r["spot_count"],
                "avg_rating": float(r["avg_rating"] or 0),
                "avg_price": float(r["avg_price"] or 0),
            }
            for r in _safe_collect(
                grid_df.groupBy("lat_grid", "lng_grid").agg(
                    count("*").alias("spot_count"),
                    avg("rating").alias("avg_rating"),
                    avg("price").alias("avg_price"),
                ).filter(col("spot_count") >= 3)
            )
        ]

        return {
            "province_rating_analysis": province_stats,
            "level_analysis": level_stats,
            "city_price_analysis": city_price_stats,
            "grid_rating_analysis": grid_rating_stats,
            "spatial_correlation": self._analyze_spatial_correlation(spatial_df),
        }

    def _analyze_spatial_correlation(self, df: DataFrame) -> Dict[str, float]:
        """计算经纬度与评分/价格的简单相关系数"""
        try:
            return {
                "latitude_rating_correlation": float(df.stat.corr("latitude", "rating") or 0),
                "longitude_rating_correlation": float(df.stat.corr("longitude", "rating") or 0),
                "latitude_price_correlation": float(df.stat.corr("latitude", "price") or 0),
                "longitude_price_correlation": float(df.stat.corr("longitude", "price") or 0),
            }
        except Exception as e:
            logger.warning(f"空间相关性分析失败: {e}")
            return {
                "latitude_rating_correlation": 0.0,
                "longitude_rating_correlation": 0.0,
                "latitude_price_correlation": 0.0,
                "longitude_price_correlation": 0.0,
            }

    # ------------------------------------------------------------------ #
    # 时间分析
    # ------------------------------------------------------------------ #

    def analyze_temporal_features(self, comments_df: DataFrame) -> Dict[str, Any]:
        """
        分析评论时间特征（按年/月/时/星期统计）。

        comments_df 可以有也可以没有 sentiment_score 列——
        如果没有，时间分析中的情感相关字段会以 None 填充。
        """
        logger.info("分析时间特征...")

        temporal_df = comments_df.filter(
            col("publish_time").isNotNull() & (col("publish_time") != "")
        )

        if temporal_df.count() == 0:
            return {"error": "没有有效的评论时间数据"}

        # ★ 核心修复：只有存在 sentiment_score 列才做情感统计
        has_sentiment = _has_col(temporal_df, "sentiment_score")
        if not has_sentiment:
            logger.info("comments_df 中无 sentiment_score 列，跳过情感时间分析")

        # 解析时间字段
        # 数据格式为 "yyyy-MM-dd HH:mm:ss"，先转 timestamp 再提取各分量
        # Spark 3 新解析器对 to_date 传完整datetime字符串会报错，必须用 to_timestamp
        temporal_df = (
            temporal_df
            .withColumn("publish_ts", F.to_timestamp(col("publish_time"), "yyyy-MM-dd HH:mm:ss"))
            .withColumn("publish_year", F.year(col("publish_ts")))
            .withColumn("publish_month", F.month(col("publish_ts")))
            .withColumn("publish_hour", F.hour(col("publish_ts")))
            .withColumn("publish_dayofweek", F.dayofweek(col("publish_ts")))
        )

        # 1. 按年统计
        yearly_agg = [count("*").alias("comment_count"), avg("user_rating").alias("avg_rating")]
        if has_sentiment:
            yearly_agg.append(avg("sentiment_score").alias("avg_sentiment"))

        yearly_list = []
        for r in _safe_collect(
            temporal_df.groupBy("publish_year").agg(*yearly_agg).orderBy("publish_year")
        ):
            yearly_list.append({
                "year": r["publish_year"],
                "comment_count": r["comment_count"],
                "avg_rating": float(r["avg_rating"] or 0),
                "avg_sentiment": float(r["avg_sentiment"] or 0) if has_sentiment else None,
            })

        # 2. 按月统计
        month_names = ["一月","二月","三月","四月","五月","六月",
                       "七月","八月","九月","十月","十一月","十二月"]
        monthly_list = []
        for r in _safe_collect(
            temporal_df.groupBy("publish_month").agg(
                count("*").alias("comment_count"),
                avg("user_rating").alias("avg_rating"),
            ).orderBy("publish_month")
        ):
            m = r["publish_month"]
            monthly_list.append({
                "month": m,
                "month_name": month_names[m - 1] if 1 <= m <= 12 else f"月份{m}",
                "comment_count": r["comment_count"],
                "avg_rating": float(r["avg_rating"] or 0),
            })

        # 3. 按小时统计
        hourly_agg = [
            count("*").alias("comment_count"),
            avg("user_rating").alias("avg_rating"),
        ]
        if has_sentiment:
            hourly_agg.append(avg("sentiment_score").alias("avg_sentiment"))

        hourly_list = []
        for r in _safe_collect(
            temporal_df.groupBy("publish_hour").agg(*hourly_agg).orderBy("publish_hour")
        ):
            h = r["publish_hour"]
            time_period = (
                "凌晨" if h < 6 else
                "上午" if h < 12 else
                "下午" if h < 18 else "晚上"
            )
            hourly_list.append({
                "hour": h,
                "time_period": time_period,
                "comment_count": r["comment_count"],
                "avg_rating": float(r["avg_rating"] or 0),
                "avg_sentiment": float(r["avg_sentiment"] or 0) if has_sentiment else None,
            })

        # 4. 按星期统计
        day_names = ["周日","周一","周二","周三","周四","周五","周六"]
        weekday_list = []
        for r in _safe_collect(
            temporal_df.groupBy("publish_dayofweek").agg(
                count("*").alias("comment_count"),
                avg("user_rating").alias("avg_rating"),
            ).orderBy("publish_dayofweek")
        ):
            idx = r["publish_dayofweek"] - 1
            weekday_list.append({
                "day_of_week": r["publish_dayofweek"],
                "day_name": day_names[idx] if 0 <= idx < 7 else f"星期{r['publish_dayofweek']}",
                "comment_count": r["comment_count"],
                "avg_rating": float(r["avg_rating"] or 0),
            })

        # 5. 近3年月度趋势
        all_years = sorted(
            {r["year"] for r in yearly_list if r["year"]},
            reverse=True,
        )[:3]
        recent_trends = []
        for yr in all_years:
            month_counts = {
                r["publish_month"]: r["comment_count"]
                for r in temporal_df.filter(col("publish_year") == yr)
                .groupBy("publish_month").agg(count("*").alias("comment_count"))
                .collect()
            }
            recent_trends.append({"year": yr, "monthly_counts": month_counts})

        return {
            "yearly_distribution": yearly_list,
            "monthly_distribution": monthly_list,
            "hourly_distribution": hourly_list,
            "weekday_distribution": weekday_list,
            "recent_trends": recent_trends,
            "time_patterns": self._analyze_time_patterns(temporal_df, has_sentiment),
        }

    def _analyze_time_patterns(self, df: DataFrame, has_sentiment: bool = False) -> Dict[str, Any]:
        """
        分析时间模式（按小时的情感、工作日 vs 周末）。

        参数 has_sentiment 控制是否尝试读取 sentiment_score 列，
        避免列不存在时 Spark 抛出 AnalysisException。
        """
        # 小时 × 情感
        hour_sentiment_list = []
        if has_sentiment:
            for r in _safe_collect(
                df.groupBy("publish_hour").agg(
                    avg("sentiment_score").alias("avg_sentiment"),
                    count("*").alias("comment_count"),
                ).orderBy("publish_hour")
            ):
                hour_sentiment_list.append({
                    "hour": r["publish_hour"],
                    "avg_sentiment": float(r["avg_sentiment"] or 0),
                    "comment_count": r["comment_count"],
                })

        # 工作日 vs 周末
        df_weekend = df.withColumn(
            "is_weekend",
            when(
                (col("publish_dayofweek") == 1) | (col("publish_dayofweek") == 7),
                "周末",
            ).otherwise("工作日"),
        )

        weekend_agg = [
            count("*").alias("comment_count"),
            avg("user_rating").alias("avg_rating"),
        ]
        if has_sentiment:
            weekend_agg.append(avg("sentiment_score").alias("avg_sentiment"))

        weekend_analysis = {}
        for r in df_weekend.groupBy("is_weekend").agg(*weekend_agg).collect():
            weekend_analysis[r["is_weekend"]] = {
                "comment_count": r["comment_count"],
                "avg_rating": float(r["avg_rating"] or 0),
                "avg_sentiment": float(r["avg_sentiment"] or 0) if has_sentiment else None,
            }

        return {
            "hour_sentiment_analysis": hour_sentiment_list,
            "weekend_analysis": weekend_analysis,
        }

    # ------------------------------------------------------------------ #
    # 公开入口
    # ------------------------------------------------------------------ #

    def run_spatial_analysis(self, df: DataFrame) -> Dict[str, Any]:
        """运行完整空间分析"""
        logger.info("开始运行空间分析...")
        try:
            results = {
                "spatial_distribution": self.analyze_spatial_distribution(df),
                "spatial_patterns": self.analyze_spatial_patterns(df),
                "timestamp": datetime.now().isoformat(),  # 修复：不再用Column对象
            }
            self._save_json(results, SPATIAL_ANALYSIS_OUTPUT)
            logger.info("空间分析完成")
            return results
        except Exception as e:
            logger.error(f"空间分析失败: {e}")
            raise

    def run_temporal_analysis(self, comments_df: DataFrame) -> Dict[str, Any]:
        """
        运行完整时间分析。

        comments_df 可以是原始评论DF，也可以是已附加 sentiment_score 的DF，
        内部会自动检测列是否存在。
        """
        logger.info("开始运行时间分析...")
        try:
            results = {
                "temporal_features": self.analyze_temporal_features(comments_df),
                "timestamp": datetime.now().isoformat(),
            }
            self._save_json(results, TEMPORAL_ANALYSIS_OUTPUT)
            logger.info("时间分析完成")
            return results
        except Exception as e:
            logger.error(f"时间分析失败: {e}")
            raise

    # ------------------------------------------------------------------ #
    # 工具方法
    # ------------------------------------------------------------------ #

    @staticmethod
    def _save_json(data: Dict, path) -> None:
        """将结果序列化为 JSON 文件（跳过不可序列化的字段）"""
        try:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2, default=str)
            logger.info(f"结果已保存: {path}")
        except Exception as e:
            logger.error(f"保存失败 {path}: {e}")

    # 兼容旧调用签名
    def save_spatial_results(self, results: Dict) -> None:
        self._save_json(results, SPATIAL_ANALYSIS_OUTPUT)

    def save_temporal_results(self, results: Dict) -> None:
        self._save_json(results, TEMPORAL_ANALYSIS_OUTPUT)