#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
单景点大模型情感分析测试
直接对景点评论进行分析，不走 Spark 流程
"""

import os
import sys
import json
import argparse
from pathlib import Path

# 添加项目根目录
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from analysis.config import CSV_DATA_PATH, OUTPUT_DIR
from analysis.llm_analyzer import get_analyzer, DeepSeekAnalyzer

# 读取景点评论
def load_spot_comments(csv_file: str, poi_id: int = None, limit: int = 50):
    """从 CSV 加载景点评论"""
    import csv

    comments = []
    target_poi_id = str(poi_id) if poi_id else None

    print(f"正在读取 {csv_file}...")

    with open(csv_file, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            # 如果指定了 poi_id，过滤
            if target_poi_id and row.get('poi_id') != target_poi_id:
                continue

            # 提取评论
            comments_json = row.get('comments_json', '[]')
            if comments_json:
                try:
                    comment_list = json.loads(comments_json)
                    for comment in comment_list:
                        content = comment.get('content', '')
                        if content and len(content.strip()) >= 10:
                            comments.append({
                                'content': content,
                                'poi_id': row.get('poi_id'),
                                'poi_name': row.get('name', '')
                            })
                except json.JSONDecodeError:
                    continue

            if limit and len(comments) >= limit:
                break

    print(f"加载了 {len(comments)} 条评论")
    return comments


def analyze_spot(analyzer: DeepSeekAnalyzer, comments: list) -> dict:
    """分析单个景点的所有评论"""

    # 提取评论文本
    texts = [c['content'] for c in comments]

    print(f"开始分析 {len(texts)} 条评论...")
    print("(使用 DeepSeek API，按 Ctrl+C 停止)")

    # 批量分析
    results = analyzer.analyze_batch(texts)

    # 统计分析
    total = len(results)
    positive = sum(1 for r in results if r.get('category') == 'positive')
    negative = sum(1 for r in results if r.get('category') == 'negative')
    neutral = sum(1 for r in results if r.get('category') == 'neutral')

    # 聚合关键词
    pos_keywords = {}
    neg_keywords = {}

    for r in results:
        for kw in r.get('positive_keywords', []):
            pos_keywords[kw] = pos_keywords.get(kw, 0) + 1
        for kw in r.get('negative_keywords', []):
            neg_keywords[kw] = neg_keywords.get(kw, 0) + 1

    # 排序取前20
    pos_keywords = sorted(pos_keywords.items(), key=lambda x: -x[1])[:20]
    neg_keywords = sorted(neg_keywords.items(), key=lambda x: -x[1])[:20]

    # 聚合 aspect_scores
    aspect_sums = {}
    aspect_counts = {}

    for r in results:
        for aspect, score in r.get('aspect_scores', {}).items():
            aspect_sums[aspect] = aspect_sums.get(aspect, 0) + score
            aspect_counts[aspect] = aspect_counts.get(aspect, 0) + 1

    aspect_avg = {}
    for aspect in aspect_sums:
        if aspect_counts[aspect] > 0:
            aspect_avg[aspect] = round(aspect_sums[aspect] / aspect_counts[aspect], 1)

    # 聚合 user_persona
    personas = {}
    for r in results:
        persona = r.get('user_persona', '')
        if persona:
            personas[persona] = personas.get(persona, 0) + 1

    personas = sorted(personas.items(), key=lambda x: -x[1])

    # 收集 core_complaint 和 highlight_quote
    complaints = []
    quotes = []
    for r in results:
        if r.get('core_complaint'):
            complaints.append(r['core_complaint'])
        if r.get('highlight_quote'):
            quotes.append(r['highlight_quote'])

    # 计算平均情感得分
    sentiment_scores = [r.get('sentiment_score', 0.5) for r in results]
    avg_sentiment = sum(sentiment_scores) / len(sentiment_scores) if sentiment_scores else 0.5

    return {
        "total_comments": total,
        "avg_sentiment": round(avg_sentiment, 3),
        "positive_ratio": round(positive / total * 100, 1) if total > 0 else 0,
        "negative_ratio": round(negative / total * 100, 1) if total > 0 else 0,
        "neutral_ratio": round(neutral / total * 100, 1) if total > 0 else 0,
        "positive_keywords": [kw[0] for kw in pos_keywords],
        "negative_keywords": [kw[0] for kw in neg_keywords],
        "aspect_scores": aspect_avg,
        "user_personas": personas[:5],
        "sample_complaints": complaints[:5],
        "sample_quotes": quotes[:3]
    }


def main():
    parser = argparse.ArgumentParser(description="单景点大模型分析")
    parser.add_argument("--poi-id", type=str, help="景点POI ID")
    parser.add_argument("--limit", type=int, default=30, help="评论数量限制")
    parser.add_argument("--api-key", type=str, help="DeepSeek API Key")
    args = parser.parse_args()

    # 优先使用命令行参数，否则从 config 读取
    if args.api_key:
        os.environ["DEEPSEEK_API_KEY"] = args.api_key
    else:
        # 从 config 读取
        try:
            from analysis.config import DEEPSEEK_CONFIG
            if DEEPSEEK_CONFIG.get("api_key"):
                os.environ["DEEPSEEK_API_KEY"] = DEEPSEEK_CONFIG["api_key"]
        except:
            pass

    # 检查 API Key
    api_key = os.getenv("DEEPSEEK_API_KEY")
    if not api_key:
        print("错误：请设置环境变量 DEEPSEEK_API_KEY")
        print("或者使用 --api-key 参数")
        sys.exit(1)

    # 加载评论
    comments = load_spot_comments(str(CSV_DATA_PATH), args.poi_id, args.limit)

    if not comments:
        print("未找到评论数据")
        sys.exit(1)

    print(f"\n景点: {comments[0].get('poi_name', '未知')}")
    print(f"POI ID: {comments[0].get('poi_id', '未知')}")
    print(f"评论数: {len(comments)}")

    # 初始化分析器
    analyzer = get_analyzer()

    # 分析
    result = analyze_spot(analyzer, comments)

    # 输出结果
    print("\n" + "=" * 60)
    print("分析结果")
    print("=" * 60)

    print(f"\n基本统计:")
    print(f"   评论总数: {result['total_comments']}")
    print(f"   平均情感: {result['avg_sentiment']:.3f}")
    print(f"   正面: {result['positive_ratio']}%")
    print(f"   负面: {result['negative_ratio']}%")
    print(f"   中性: {result['neutral_ratio']}%")

    print(f"\n正面关键词:")
    print(f"   {result['positive_keywords'][:10]}")

    print(f"\n负面关键词:")
    print(f"   {result['negative_keywords'][:10]}")

    if result['aspect_scores']:
        print(f"\n维度评分:")
        for aspect, score in result['aspect_scores'].items():
            print(f"   {aspect}: {score}/5")

    if result['user_personas']:
        print(f"\n用户画像:")
        for persona, count in result['user_personas']:
            print(f"   {persona}: {count}")

    # 保存结果
    output_file = OUTPUT_DIR / f"spot_llm_analysis_{args.poi_id or 'test'}.json"
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(result, f, ensure_ascii=False, indent=2)

    print(f"\n结果已保存到: {output_file}")


if __name__ == "__main__":
    main()