#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
数据分析配置模块
"""

import os
from pathlib import Path

# 项目根目录
PROJECT_ROOT = Path(__file__).parent.parent

# 数据文件路径
DATA_DIR = PROJECT_ROOT
CSV_DATA_PATH = DATA_DIR / "ctrip_scenic_all.csv"

# 输出目录
OUTPUT_DIR = PROJECT_ROOT / "analysis_results"
OUTPUT_DIR.mkdir(exist_ok=True)

# 分析结果文件路径
BASIC_STATS_OUTPUT = OUTPUT_DIR / "basic_stats.json"
SENTIMENT_ANALYSIS_OUTPUT = OUTPUT_DIR / "sentiment_analysis.json"
SPATIAL_ANALYSIS_OUTPUT = OUTPUT_DIR / "spatial_analysis.json"
TEMPORAL_ANALYSIS_OUTPUT = OUTPUT_DIR / "temporal_analysis.json"

# PySpark配置
SPARK_CONFIG = {
    "app_name": "TouristSpotAnalysis",
    "master": "local[*]",  # 使用本地模式，所有核心
    "configs": {
        "spark.sql.adaptive.enabled": "true",
        "spark.sql.adaptive.coalescePartitions.enabled": "true",
        "spark.sql.adaptive.skewJoin.enabled": "true",
        "spark.driver.memory": "4g",  # 增加内存
        "spark.executor.memory": "4g",
        "spark.sql.shuffle.partitions": "200",  # 增加shuffle分区
        # Spark 3+ 新时间解析器对 "yyyy-MM-dd HH:mm:ss" 格式严格校验，设为 CORRECTED 容错
        "spark.sql.legacy.timeParserPolicy": "CORRECTED",
    }
}

# 情感分析配置
SENTIMENT_CONFIG = {
    "min_comment_length": 5,  # 最小评论长度（降低到5以测试更多数据）
    "max_comment_length": 500,  # 最大评论长度
    "batch_size": 30,  # 批量处理大小，与API保持一致
}

# Qwen API 配置（通义千问）
QWEN_CONFIG = {
    "api_key": os.environ.get("QWEN_API_KEY", "sk-19a8bab02d3f4701b2999791e2412496"),
    "api_base": "https://dashscope.aliyuncs.com/compatible-mode/v1",
    "model": "qwen-plus",
    "batch_size": 15,
    "max_concurrency": 3,
}

# 基础统计配置
STATS_CONFIG = {
    "rating_bins": [0, 1, 2, 3, 4, 5],  # 评分分箱
    "price_bins": [0, 50, 100, 200, 500, 1000, 5000],  # 价格分箱（元）
    "top_n_cities": 10,  # 显示前N个城市
    "top_n_categories": 10,  # 显示前N个类别
}

# 时空分析配置
SPATIAL_TEMPORAL_CONFIG = {
    "city_clustering": True,  # 是否进行城市聚类
    "time_periods": ["morning", "afternoon", "evening", "night"],  # 时间分段
    "seasonal_analysis": True,  # 是否进行季节性分析
}

# 日志配置
LOG_CONFIG = {
    "level": "INFO",
    "format": "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    "file": OUTPUT_DIR / "analysis.log"
}

# 检查数据文件是否存在
if not CSV_DATA_PATH.exists():
    raise FileNotFoundError(f"数据文件不存在: {CSV_DATA_PATH}")

print(f"配置文件加载完成")
print(f"数据文件: {CSV_DATA_PATH}")
print(f"输出目录: {OUTPUT_DIR}")