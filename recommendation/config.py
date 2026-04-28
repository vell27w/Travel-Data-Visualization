#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
推荐系统配置模块
"""

import os
from pathlib import Path
from pymysql import cursors

# 项目根目录
PROJECT_ROOT = Path(__file__).parent.parent

# 输出目录
OUTPUT_DIR = PROJECT_ROOT / "recommendation_results"
OUTPUT_DIR.mkdir(exist_ok=True)

# MySQL数据库配置
MYSQL_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "root",
    "database": "tourism_db",
    "charset": "utf8mb4",
    "cursorclass": cursors.DictCursor,
}

# PySpark配置
SPARK_CONFIG = {
    "app_name": "TouristRecommendation",
    "master": "local[*]",
    "configs": {
        "spark.sql.adaptive.enabled": "true",
        "spark.driver.memory": "2g",
        "spark.executor.memory": "2g",
    }
}

# ALS模型配置
ALS_CONFIG = {
    "rank": 10,  # 隐因子数
    "iterations": 10,  # 迭代次数
    "lambda_": 0.01,  # 正则化参数
    "nonnegative": True,  # 是否非负
}

# 推荐配置
RECOMMEND_CONFIG = {
    "top_n": 10,  # 推荐数量
    "min_rating": 1.0,  # 最小评分阈值
}

# 用户行为评分
BEHAVIOR_SCORES = {
    "favorite": 5.0,  # 收藏
    "view": 1.0,  # 浏览
}

print(f"推荐系统配置加载完成")
print(f"输出目录: {OUTPUT_DIR}")