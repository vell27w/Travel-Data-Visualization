#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
推荐系统数据加载模块

从MySQL加载用户行为数据，构建评分矩阵
"""

import os
import sys
import logging

# 设置环境变量
os.environ["PYSPARK_PYTHON"] = sys.executable
os.environ["PYSPARK_DRIVER_PYTHON"] = sys.executable

import pymysql
from pyspark.sql import SparkSession, DataFrame
from pyspark.ml.recommendation import ALS
from pyspark.ml.feature import StringIndexer
from pyspark.ml import Pipeline
from pyspark.sql.types import StructType, StructField, IntegerType, DoubleType
from pyspark.sql.functions import col, explode, lit, when, udf, array
from pyspark.ml.linalg import Vectors, VectorUDT

from .config import MYSQL_CONFIG, SPARK_CONFIG, ALS_CONFIG, BEHAVIOR_SCORES

logger = logging.getLogger(__name__)


class RecommendationDataLoader:
    """推荐数据加载器"""

    def __init__(self, spark_session: SparkSession = None):
        self.spark = spark_session or self._create_spark_session()

    def _create_spark_session(self) -> SparkSession:
        """创建Spark会话"""
        logger.info("创建Spark会话...")
        spark_builder = SparkSession.builder \
            .appName(SPARK_CONFIG["app_name"]) \
            .master(SPARK_CONFIG["master"])

        for key, value in SPARK_CONFIG["configs"].items():
            spark_builder = spark_builder.config(key, value)

        spark = spark_builder.getOrCreate()
        logger.info(f"Spark会话创建成功: {spark.sparkContext.applicationId}")
        return spark

    def load_user_behavior(self) -> DataFrame:
        """
        从MySQL加载用户行为数据

        Returns:
            DataFrame: (userId, poiId, rating)
        """
        logger.info("从MySQL加载用户行为数据...")

        # 1. 加载收藏数据
        favorites_df = self._load_favorites()

        # 2. 加载浏览历史
        history_df = self._load_history()

        # 3. 合并数据
        if history_df is not None and favorites_df is not None:
            behavior_df = favorites_df.union(history_df)
        elif history_df is not None:
            behavior_df = history_df
        elif favorites_df is not None:
            behavior_df = favorites_df
        else:
            logger.warning("没有找到任何用户行为数据")
            return None

        # 4. 按用户和景点聚合，计算综合评分
        from pyspark.sql import functions as F
        behavior_df = behavior_df.groupBy("userId", "poiId").agg(
            F.sum("rating").alias("rating")
        )

        # 5. 归一化评分到0-5范围
        behavior_df = behavior_df.withColumn(
            "rating",
            when(col("rating") > 5, 5.0).otherwise(col("rating"))
        )

        logger.info(f"用户行为数据加载完成，共 {behavior_df.count()} 条记录")
        return behavior_df

    def _load_favorites(self) -> DataFrame:
        """加载收藏数据"""
        logger.info("加载收藏数据...")

        try:
            conn = pymysql.connect(**MYSQL_CONFIG)
            with conn.cursor() as cursor:
                cursor.execute("""
                    SELECT user_id, poi_id
                    FROM favorites
                """)
                results = cursor.fetchall()

            if not results:
                logger.info("收藏表为空")
                return None

            # 转换为RDD
            rdd = self.spark.sparkContext.parallelize([
                (row["user_id"], row["poi_id"], BEHAVIOR_SCORES["favorite"])
                for row in results
            ])

            df = rdd.toDF(["userId", "poiId", "rating"])
            logger.info(f"收藏数据加载完成，共 {df.count()} 条")
            return df

        except Exception as e:
            logger.error(f"加载收藏数据失败: {e}")
            return None

    def _load_history(self) -> DataFrame:
        """加载浏览历史数据"""
        logger.info("加载浏览历史数据...")

        try:
            conn = pymysql.connect(**MYSQL_CONFIG)
            with conn.cursor() as cursor:
                cursor.execute("""
                    SELECT user_id, poi_id, action_type
                    FROM history
                    WHERE action_type = 'view'
                """)
                results = cursor.fetchall()

            if not results:
                logger.info("历史记录表为空")
                return None

            # 转换为RDD
            rdd = self.spark.sparkContext.parallelize([
                (row["user_id"], row["poi_id"], BEHAVIOR_SCORES.get(
                    row["action_type"], BEHAVIOR_SCORES["view"]))
                for row in results
            ])

            df = rdd.toDF(["userId", "poiId", "rating"])
            logger.info(f"历史数据加载完成，共 {df.count()} 条")
            return df

        except Exception as e:
            logger.error(f"加载历史数据失败: {e}")
            return None

    def load_poi_data(self) -> DataFrame:
        """加载景点数据"""
        logger.info("加载景点数据...")

        try:
            conn = pymysql.connect(**MYSQL_CONFIG)
            with conn.cursor() as cursor:
                cursor.execute("""
                    SELECT poi_id, name, city, rating, review_count
                    FROM scenic_spots
                """)
                results = cursor.fetchall()

            rdd = self.spark.sparkContext.parallelize([
                (row["poi_id"], row["name"], row["city"],
                 row["rating"], row["review_count"])
                for row in results
            ])

            df = rdd.toDF(["poiId", "name", "city", "rating", "reviewCount"])
            logger.info(f"景点数据加载完成，共 {df.count()} 条")
            return df

        except Exception as e:
            logger.error(f"加载景点数据失败: {e}")
            return None

    def load_users(self) -> DataFrame:
        """加载用户列表"""
        logger.info("加载用户列表...")

        try:
            conn = pymysql.connect(**MYSQL_CONFIG)
            with conn.cursor() as cursor:
                cursor.execute("SELECT id FROM users")
                results = cursor.fetchall()

            # pymysql 返回字典列表
            rdd = self.spark.sparkContext.parallelize([
                {"userId": row["id"]} for row in results
            ])

            df = rdd.toDF(["userId"])
            logger.info(f"用户数据加载完成，共 {df.count()} 条")
            return df

        except Exception as e:
            logger.error(f"加载用户数据失败: {e}")
            return None

    def stop(self):
        """停止Spark会话"""
        if self.spark:
            self.spark.stop()
            logger.info("Spark会话已停止")


if __name__ == "__main__":
    import logging
    logging.basicConfig(level=logging.INFO)

    # 测试数据加载
    loader = RecommendationDataLoader()
    try:
        df = loader.load_user_behavior()
        if df:
            df.show(10, truncate=False)
        else:
            print("没有用户行为数据")

    finally:
        loader.stop()