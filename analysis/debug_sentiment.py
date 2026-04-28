#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
情感分析调试脚本
用于排查情感得分全部为0.5的问题
"""

import sys
from pathlib import Path

# 添加项目根目录到路径
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from analysis.data_loader import DataLoader
from analysis.sentiment_analysis import SentimentAnalyzer
from analysis.config import SENTIMENT_CONFIG
import json
import pyspark.sql.functions as F

def debug_data_validation():
    """调试步骤1：数据验证"""
    print("=" * 80)
    print("步骤1：数据验证")
    print("=" * 80)

    loader = DataLoader()
    try:
        # 加载数据
        print("\n[调试] 加载数据...")
        df = loader.load_data()
        comments_df = loader.parse_comments_json(df)

        # 打印schema
        print("\n[调试] 评论数据schema:")
        comments_df.printSchema()

        # 显示前5条数据
        print("\n[调试] 前5条评论内容:")
        sample = comments_df.limit(5).collect()
        for i, row in enumerate(sample):
            content = row.comment_content if row.comment_content else ""
            print(f"  行{i+1}: 长度={len(content)}")
            print(f"      内容: {content[:50]}..." if len(content) > 50 else f"      内容: {content}")
            print(f"      poi_id: {row.poi_id}")
            print(f"      城市: {row.city}")

        # 统计评论长度
        print("\n[调试] 评论长度分布:")
        total = comments_df.count()
        print(f"  总评论数: {total}")

        # 过滤有效评论（按照当前配置）
        valid_df = comments_df.filter(
            (comments_df.comment_content.isNotNull()) &
            (comments_df.comment_content != "") &
            (F.length(comments_df.comment_content) >= SENTIMENT_CONFIG["min_comment_length"]) &
            (F.length(comments_df.comment_content) <= SENTIMENT_CONFIG["max_comment_length"])
        )
        valid_count = valid_df.count()
        print(f"  有效评论数 (长度 {SENTIMENT_CONFIG['min_comment_length']}-{SENTIMENT_CONFIG['max_comment_length']}): {valid_count} ({valid_count/total*100:.1f}%)")

        # 检查短评论
        short_df = comments_df.filter(
            (comments_df.comment_content.isNotNull()) &
            (comments_df.comment_content != "") &
            (F.length(comments_df.comment_content) < SENTIMENT_CONFIG["min_comment_length"])
        )
        short_count = short_df.count()
        print(f"  过短评论数 (<{SENTIMENT_CONFIG['min_comment_length']}): {short_count} ({short_count/total*100:.1f}%)")

        if short_count > 0:
            print("  [注意] 以下是一些过短评论:")
            short_samples = short_df.limit(3).collect()
            for i, row in enumerate(short_samples):
                content = row.comment_content if row.comment_content else ""
                print(f"    样本{i+1}: '{content}' (长度: {len(content)})")

        return comments_df

    except Exception as e:
        print(f"\n[调试] 数据验证错误: {e}")
        import traceback
        traceback.print_exc()
        return None
    finally:
        loader.stop_spark()

def debug_api_call():
    """调试步骤2：API调用测试"""
    print("\n" + "=" * 80)
    print("步骤2：API调用测试")
    print("=" * 80)

    # 修改 _call_llm_with_retry 函数的调试信息
    print("[调试] 修改 _call_llm_with_retry 函数以增强调试输出...")

    # 这里不会实际修改文件，只是告知用户需要修改
    print("""
请手动修改 sentiment_analysis.py 中的 _call_llm_with_retry 函数，
在第1个 except 块中添加以下调试代码：

```python
except Exception as e:
    print(f"\\n{'!'*60}")
    print(f"!!! API调用失败 (尝试 {attempt+1}/{max_retries}) !!!")
    print(f"!!! 错误类型: {type(e).__name__}")
    print(f"!!! 错误详情: {str(e)}")
    print(f"!!! 样本文本: {texts[0][:100] if texts else '无文本'}")
    print('!'*60 + '\\n')

    err_msg = str(e).lower()
    if "429" in err_msg or "rate limit" in err_msg or "too many requests" in err_msg:
        sleep_time = base_sleep * (2 ** attempt)
        print(f"[限流拦截] 触发限流，等待 {sleep_time} 秒后进行第 {attempt+1} 次重试...")
        time.sleep(sleep_time)
    elif "500" in err_msg or "502" in err_msg or "503" in err_msg:
        # 服务器端错误，稍微等一下重试
        print(f"[服务端错误] 等待 5 秒后重试: {e}")
        time.sleep(5)
    else:
        # 其他代码错误（如格式不规范），不再重试
        print(f"[严重错误] API 调用失败: {e}")
        break
```

然后运行小规模测试。
""")

def debug_small_test():
    """调试步骤3：小规模测试"""
    print("\n" + "=" * 80)
    print("步骤3：小规模测试（10条数据）")
    print("=" * 80)

    loader = DataLoader()
    try:
        # 加载数据
        print("\n[调试] 加载数据...")
        df = loader.load_data()
        comments_df = loader.parse_comments_json(df)

        # 创建分析器
        analyzer = SentimentAnalyzer(loader.spark)

        # 只测试10条数据
        test_limit = 10
        print(f"\n[调试] 运行情感分析测试（限制 {test_limit} 条）...")

        # 运行情感分析
        results = analyzer.analyze_comments_sentiment(comments_df, limit=test_limit)

        # 统计结果
        total = results.count()
        print(f"\n[调试] 结果统计:")
        print(f"  分析完成数据量: {total}")

        if total > 0:
            # 打印前5条详细结果
            print("\n[调试] 前5条详细结果:")
            for i, row in enumerate(results.limit(5).collect()):
                content = row.comment_content if row.comment_content else ""
                score = row.sentiment_score if hasattr(row, 'sentiment_score') else 0.5
                label = row.sentiment_label if hasattr(row, 'sentiment_label') else "未知"
                category = row.category if hasattr(row, 'category') else "unknown"

                print(f"  行{i+1}:")
                print(f"    内容: {content[:50]}..." if len(content) > 50 else f"    内容: {content}")
                print(f"    情感得分: {score}")
                print(f"    情感标签: {label}")
                print(f"    类别: {category}")
                pos_keywords = getattr(row, 'positive_keywords', '[]')
                print(f"    正面关键词: {pos_keywords[:50]}..." if pos_keywords and pos_keywords != '[]' else "    正面关键词: []")
                neg_keywords = getattr(row, 'negative_keywords', '[]')
                print(f"    负面关键词: {neg_keywords[:50]}..." if neg_keywords and neg_keywords != '[]' else "    负面关键词: []")

            # 统计情感得分分布
            print("\n[调试] 情感得分分布:")
            scores = [row["sentiment_score"] for row in results.collect()]
            default_count = sum(1 for s in scores if s == 0.5)
            positive_count = sum(1 for s in scores if s > 0.5)
            negative_count = sum(1 for s in scores if s < 0.5)

            print(f"  总分: {len(scores)}")
            print(f"  默认值(0.5): {default_count} ({default_count/len(scores)*100:.1f}%)")
            print(f"  正面(>0.5): {positive_count} ({positive_count/len(scores)*100:.1f}%)")
            print(f"  负面(<0.5): {negative_count} ({negative_count/len(scores)*100:.1f}%)")

            if default_count == len(scores):
                print("\n  [⚠️ 警告] 所有情感得分都是默认值0.5！")
                print("    可能原因:")
                print("    1. API调用完全失败")
                print("    2. 评论长度过滤")
                print("    3. 数据列不匹配")
                print("    请检查前面的调试步骤和日志。")

        # 检查临时文件
        temp_path = Path("analysis_results/temp_scored_unique.parquet")
        if temp_path.exists():
            print(f"\n[调试] 临时文件存在: {temp_path}")
            try:
                # 尝试读取临时文件
                temp_df = loader.spark.read.parquet(str(temp_path))
                temp_count = temp_df.count()
                print(f"  临时文件数据量: {temp_count}")

                if temp_count > 0:
                    print("  临时文件前3条数据:")
                    for i, row in enumerate(temp_df.limit(3).collect()):
                        score = row.sentiment_score if hasattr(row, 'sentiment_score') else 0.5
                        content = row.comment_content if row.comment_content else ""
                        print(f"    行{i+1}: score={score}, content={content[:50]}...")
            except Exception as e:
                print(f"  读取临时文件失败: {e}")

        print("\n[调试] 测试完成！")

    except Exception as e:
        print(f"\n[调试] 测试错误: {e}")
        import traceback
        traceback.print_exc()
    finally:
        loader.stop_spark()

def debug_llm_analyzer():
    """调试步骤4：直接测试LLM分析器"""
    print("\n" + "=" * 80)
    print("步骤4：直接测试LLM分析器")
    print("=" * 80)

    try:
        # 直接导入LLM分析器测试
        from analysis.llm_analyzer import get_analyzer

        print("\n[调试] 初始化LLM分析器...")
        analyzer = get_analyzer()

        # 测试几个示例评论
        test_comments = [
            "风景超级美，水很清澈，拍照特别出片！但是摆渡车排队太久，票价有点贵",
            "服务态度很差，工作人员爱答不理的不会再来了",
            "性价比高，适合情侣约会，就是交通不太方便",
            "一般般，没什么特别的感觉",
            "强烈推荐！夜景特别漂亮，值得一去！"
        ]

        print(f"\n[调试] 测试 {len(test_comments)} 条示例评论...")

        results = analyzer.analyze_batch(test_comments)

        print("\n[调试] API返回结果:")
        for i, (comment, result) in enumerate(zip(test_comments, results)):
            score = result.get("sentiment_score", 0.5)
            category = result.get("category", "unknown")
            pos_keywords = result.get("positive_keywords", [])
            neg_keywords = result.get("negative_keywords", [])

            print(f"\n  评论{i+1}: {comment[:50]}...")
            print(f"    情感得分: {score}")
            print(f"    类别: {category}")
            print(f"    正面关键词: {pos_keywords[:3] if pos_keywords else '[]'}")
            print(f"    负面关键词: {neg_keywords[:3] if neg_keywords else '[]'}")

            if score == 0.5 and category == "neutral":
                print(f"    [⚠️ 警告] 返回默认中性结果！")

        # 检查所有结果是否都是默认值
        all_default = all(r.get("sentiment_score", 0.5) == 0.5 and r.get("category") == "neutral" for r in results)
        if all_default:
            print("\n  [⚠️ 严重警告] 所有API测试都返回默认中性结果！")
            print("    可能原因:")
            print("    1. API Key无效或欠费")
            print("    2. API端点配置错误")
            print("    3. 网络连接问题")
            print("    请检查 config.py 中的 DEEPSEEK_CONFIG 配置。")

    except Exception as e:
        print(f"\n[调试] LLM分析器测试错误: {e}")
        import traceback
        traceback.print_exc()

def main():
    """主函数"""
    print("\n" + "=" * 80)
    print("情感分析问题调试工具")
    print("=" * 80)

    # 显示当前配置
    print(f"\n当前配置:")
    print(f"  最小评论长度: {SENTIMENT_CONFIG['min_comment_length']}")
    print(f"  最大评论长度: {SENTIMENT_CONFIG['max_comment_length']}")
    print(f"  批量大小: {SENTIMENT_CONFIG['batch_size']}")

    # 执行调试步骤
    comments_df = debug_data_validation()

    if comments_df:
        debug_api_call()

        # 询问用户是否继续
        print("\n" + "=" * 80)
        response = input("是否继续执行小规模测试？(y/n): ")
        if response.lower() == 'y':
            debug_small_test()

        print("\n" + "=" * 80)
        response = input("是否继续执行LLM分析器直接测试？(y/n): ")
        if response.lower() == 'y':
            debug_llm_analyzer()

    print("\n" + "=" * 80)
    print("调试完成！")
    print("请根据以上输出分析问题原因。")
    print("=" * 80)

if __name__ == "__main__":
    main()