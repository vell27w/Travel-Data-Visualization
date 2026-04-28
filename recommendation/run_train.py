#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ALS模型训练入口脚本
"""

import os
import sys

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import logging
import pymysql
from pyspark.sql import SparkSession
from pyspark.ml.recommendation import ALS
from pyspark.sql.functions import col

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# 配置
MYSQL_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "root",
    "database": "tourism_db",
}

ALS_CONFIG = {
    "rank": 10,
    "iterations": 10,
    "lambda_": 0.01,
}

SPARK_CONFIG = {
    "app_name": "TouristRecommendation",
    "master": "local[*]",
}


def create_spark():
    """创建Spark会话"""
    spark_builder = SparkSession.builder \
        .appName(SPARK_CONFIG["app_name"]) \
        .master(SPARK_CONFIG["master"])

    for key, value in {"spark.driver.memory": "2g"}.items():
        spark_builder = spark_builder.config(key, value)

    return spark_builder.getOrCreate()


def load_user_behavior(spark):
    """加载用户行为数据"""
    logger.info("加载用户行为数据...")

    conn = pymysql.connect(**MYSQL_CONFIG)
    cur = conn.cursor()

    # 加载收藏 (5分)
    cur.execute("SELECT user_id, poi_id, 5.0 as rating FROM favorites")
    favorites = [(row[0], row[1], row[2]) for row in cur.fetchall()]

    # 加载浏览历史 (1分)
    cur.execute("SELECT user_id, poi_id, 1.0 as rating FROM history WHERE action_type = 'view'")
    history = [(row[0], row[1], row[2]) for row in cur.fetchall()]

    conn.close()

    all_data = favorites + history

    if not all_data:
        logger.warning("没有用户行为数据")
        return None

    df = spark.sparkContext.parallelize(all_data).toDF(["userId", "poiId", "rating"])
    df = df.groupBy("userId", "poiId").agg({"rating": "sum"}).withColumnRenamed("sum(rating)", "rating")
    df = df.withColumn("rating", col("rating").cast("float"))

    logger.info(f"加载完成，共 {df.count()} 条评分记录")
    return df


def train_als(ratings_df):
    """训练ALS模型"""
    logger.info("训练ALS模型...")

    als = ALS(
        maxIter=ALS_CONFIG["iterations"],
        regParam=ALS_CONFIG["lambda_"],
        rank=ALS_CONFIG["rank"],
        nonnegative=True,
        userCol="userId",
        itemCol="poiId",
        ratingCol="rating",
        coldStartStrategy="nan"
    )

    model = als.fit(ratings_df)
    logger.info("模型训练完成")

    return model


def generate_recommendations(model, spark):
    """生成推荐"""
    logger.info("生成推荐...")

    # 获取所有用户
    conn = pymysql.connect(**MYSQL_CONFIG)
    cur = conn.cursor()
    cur.execute("SELECT DISTINCT user_id FROM favorites UNION SELECT DISTINCT user_id FROM history")
    users = [row[0] for row in cur.fetchall()]
    conn.close()

    # 生成每个用户的推荐
    all_recs = []
    for user_id in users:
        user_df = spark.sparkContext.parallelize([(user_id,)]).toDF(["userId"])

        recs = model.recommendForUserSubset(user_df, 10)
        recs_list = recs.collect()

        if recs_list and recs_list[0]:
            for rec in recs_list[0]["recommendations"]:
                all_recs.append((
                    user_id,
                    rec["poiId"],
                    rec["rating"],
                    0
                ))

    conn = pymysql.connect(**MYSQL_CONFIG)
    cur = conn.cursor()

    # 清空并插入新推荐
    cur.execute("TRUNCATE TABLE user_recommendations")

    for user_id, poi_id, score, rank in all_recs:
        cur.execute("""
            INSERT INTO user_recommendations (user_id, poi_id, score, rank_order)
            VALUES (%s, %s, %s, %s)
        """, (user_id, poi_id, float(score), rank))

    conn.commit()
    conn.close()

    logger.info(f"推荐生成完成，共 {len(all_recs)} 条")
    return len(all_recs)


def main():
    logger.info("=" * 50)
    logger.info("开始ALS模型训练")
    logger.info("=" * 50)

    spark = create_spark()

    try:
        # 1. 加载数据
        ratings_df = load_user_behavior(spark)
        if ratings_df is None:
            logger.error("没有数据，训练终止")
            return

        # 2. 训练模型
        model = train_als(ratings_df)

        # 3. 生成推荐
        count = generate_recommendations(model, spark)

        logger.info("=" * 50)
        logger.info(f"完成! 共生成 {count} 条推荐")
        logger.info("=" * 50)

    finally:
        spark.stop()


if __name__ == "__main__":
    main()