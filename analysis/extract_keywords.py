#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从评论中提取关键词生成词云数据"""

import csv
import json
import jieba
from collections import Counter
import re

# 停用词列表（常见无意义词汇）
STOPWORDS = {
    '的', '了', '是', '在', '我', '有', '和', '就', '不', '人', '都', '一', '一个',
    '上', '也', '很', '到', '说', '要', '去', '你', '会', '着', '没有', '看', '好',
    '自己', '这', '那', '他', '她', '它', '们', '这个', '那个', '什么', '怎么',
    '可以', '因为', '所以', '但是', '如果', '还是', '或者', '而且', '然后', '还是',
    '真的', '其实', '感觉', '觉得', '已经', '可能', '应该', '还有', '这样', '那样',
    '一下', '一点', '一些', '我们', '你们', '他们', '它们', '非常', '特别', '比较',
    '最', '更', '太', '真', '挺', '蛮', '非常', '真的', '确实', '当然', '只是',
    '来', '去', '进', '出', '把', '被', '让', '给', '跟', '向', '从', '对', '等',
    '做', '又', '再', '还是', '没', '能', '想', '知道', '时间', '东西', '地方',
    '需要', '之后', '之前', '时候', '一定', '一起', '之后', '就是', '还有', '不过',
    '看到', '不是', '不会', '不能', '只能', '每次', '一直', '这么', '那么',
    '一个', '两个', '三次', '四次', '五次', '六次', '七次', '八次', '九次', '十次',
    '第', '次', '第', '第', '第',
    '吧', '啊', '呢', '吗', '呀', '哦', '嗯', '哈', '嘿', '哇', '哟', '诶',
    '虽然', '然而', '因此', '于是', '由于', '关于', '对于', '通过', '经过',
    '年', '月', '日', '号', '点', '分', '秒', '时', '星期', '周', '天',
    '我们', '你们', '他们', '她们', '它们', '自己', '别人', '大家', '所有人',
    '这里', '那里', '哪里', '这么', '那么', '怎样', '怎么样', '为什么',
    '多', '少', '几', '每', '各', '某', '别的', '其他', '其他', '所有',
    '吧', '呢', '啊', '吗', '的', '地', '得', '着', '过', '了', '吗', '呀',
    '今天', '明天', '昨天', '前天', '后天', '早上', '上午', '中午', '下午', '晚上',
    '这次', '那次', '每次', '有些', '有的', '有的', '这些', '那些',
}

# 词云颜色
COLORS = ['#409eff', '#67c23a', '#e6a23c', '#f56c6c', '#909399', '#36a3f7', '#b6a2de', '#c0ebd7']

def extract_keywords_from_csv(csv_file, output_file):
    """从CSV文件中提取评论关键词"""

    print(f"正在读取 {csv_file}...")

    all_text = []

    # 读取CSV
    with open(csv_file, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            # 获取评论JSON
            comments_json = row.get('comments_json', '[]')
            if comments_json:
                try:
                    comments = json.loads(comments_json)
                    for comment in comments:
                        content = comment.get('content', '')
                        if content:
                            # 清洗文本
                            content = re.sub(r'\[.*?\]', '', content)  # 移除表情等
                            content = re.sub(r'http\S+', '', content)  # 移除链接
                            content = re.sub(r'\s+', ' ', content)    # 合并空格
                            all_text.append(content)
                except json.JSONDecodeError:
                    continue

    print(f"共提取 {len(all_text)} 条评论")

    # 分词
    print("正在进行分词处理...")
    words = []
    for text in all_text:
        # jieba分词
        segs = jieba.cut(text)
        for seg in segs:
            seg = seg.strip()
            # 过滤：长度>=2，非停用词，非纯数字/字母
            if len(seg) >= 2 and seg not in STOPWORDS:
                if not re.match(r'^[0-9a-zA-Z]+$', seg):
                    words.append(seg)

    # 统计词频
    print("统计词频...")
    word_counts = Counter(words)

    # 取前50个高频词
    top_words = word_counts.most_common(50)
    print(f"提取了 {len(top_words)} 个关键词")

    # 生成词云数据
    word_cloud_data = []
    max_count = top_words[0][1] if top_words else 1
    min_count = top_words[-1][1] if top_words else 1
    count_range = max_count - min_count if max_count != min_count else 1

    for i, (word, count) in enumerate(top_words):
        # 计算大小 (16-36px)
        size = int(16 + (count - min_count) / count_range * 20)
        # 轮换颜色
        color = COLORS[i % len(COLORS)]

        word_cloud_data.append({
            'text': word,
            'size': size,
            'color': color
        })

    # 保存到JSON
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(word_cloud_data, f, ensure_ascii=False, indent=2)

    print(f"词云数据已保存到 {output_file}")

    # 打印前20个关键词
    print("\n前20个高频词：")
    for i, (word, count) in enumerate(top_words[:20], 1):
        print(f"  {i}. {word}: {count}")

    return word_cloud_data


if __name__ == '__main__':
    # 从携程数据提取关键词
    keywords = extract_keywords_from_csv(
        'ctrip_scenic_all.csv',
        'analysis_results/keywords.json'
    )