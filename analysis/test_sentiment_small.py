#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
情感分析模块测试脚本（小规模数据测试）
用于验证防御性编程改进后的情感分析功能
"""

import sys
from pathlib import Path

# 添加项目根目录到路径
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from analysis.data_loader import DataLoader
from analysis.sentiment_analysis import SentimentAnalyzer


def test_sentiment_analysis_small():
    """小规模测试情感分析模块（20条数据）"""
    print("=" * 60)
    print("开始小规模情感分析测试（20条数据）")
    print("=" * 60)

    loader = DataLoader()
    try:
        # 加载数据
        print("\n[测试] 加载数据...")
        df = loader.load_data()
        comments_df = loader.parse_comments_json(df)

        # 创建分析器
        analyzer = SentimentAnalyzer(loader.spark)

        # 运行情感分析（测试模式：limit=20）
        print("\n[测试] 开始情感分析（limit=20）...")
        results = analyzer.analyze_comments_sentiment(comments_df, limit=20)

        # 统计结果
        print("\n[测试] 统计结果...")
        total = results.count()
        print(f"[测试] 总评论数: {total}")

        if total > 0:
            # 打印前5条结果
            print("\n[测试] 前5条结果预览:")
            for i, row in enumerate(results.limit(5).collect()):
                print(f"  {i+1}. score={row['sentiment_score']:.2f}, "
                      f"label={row['sentiment_label']}, "
                      f"content={row['comment_content'][:30]}...")

            # 统计情感分布
            pos_count = results.filter(results.sentiment_label == "正面").count()
            neg_count = results.filter(results.sentiment_label == "负面").count()
            neu_count = results.filter(results.sentiment_label == "中性").count()

            print(f"\n[测试] 情感分布:")
            print(f"  正面: {pos_count} ({pos_count/total*100:.1f}%)")
            print(f"  负面: {neg_count} ({neg_count/total*100:.1f}%)")
            print(f"  中性: {neu_count} ({neu_count/total*100:.1f}%)")

        print("\n" + "=" * 60)
        print("测试完成！")
        print("=" * 60)

    except Exception as e:
        print(f"\n[测试] 错误: {e}")
        import traceback
        traceback.print_exc()
    finally:
        loader.stop_spark()


if __name__ == "__main__":
    test_sentiment_analysis_small()