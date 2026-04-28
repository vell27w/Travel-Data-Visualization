#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
数据加载模块

负责从CSV文件加载数据到Spark DataFrame，并进行基础数据清洗
"""

import os
import sys

# 设置 Python 路径环境变量，避免 Windows 连接问题
os.environ["PYSPARK_PYTHON"] = sys.executable
os.environ["PYSPARK_DRIVER_PYTHON"] = sys.executable

# 设置控制台输出编码为UTF-8
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

import json
import logging
from typing import Dict, List, Optional
from pyspark.sql import SparkSession, DataFrame
from pyspark.sql.functions import col, when, explode, from_json
from pyspark.sql.types import (
    StructType, StructField, StringType, DoubleType,
    IntegerType, BooleanType, ArrayType, MapType
)

from .config import CSV_DATA_PATH, SPARK_CONFIG, OUTPUT_DIR

logger = logging.getLogger(__name__)


class DataLoader:
    """数据加载器类"""

    def __init__(self, spark_session: SparkSession = None):
        """
        初始化数据加载器

        Args:
            spark_session: Spark会话，如果为None则创建新会话
        """
        self.spark = spark_session or self._create_spark_session()
        self.df = None

    def _create_spark_session(self) -> SparkSession:
        """创建Spark会话"""
        logger.info("创建Spark会话...")

        spark_builder = SparkSession.builder \
            .appName(SPARK_CONFIG["app_name"]) \
            .master(SPARK_CONFIG["master"]) \
            .config("spark.python.worker.reuse", "true") \
            .config("spark.driver.host", "127.0.0.1")

        # 添加配置
        for key, value in SPARK_CONFIG["configs"].items():
            spark_builder = spark_builder.config(key, value)

        spark = spark_builder.getOrCreate()
        logger.info(f"Spark会话创建成功: {spark.sparkContext.applicationId}")
        return spark

    def define_schema(self) -> StructType:
        """
        定义数据schema

        Returns:
            Spark DataFrame schema
        """
        # 基础schema
        schema = StructType([
            StructField("name", StringType(), True),
            StructField("city", StringType(), True),
            StructField("province", StringType(), True),
            StructField("introduction", StringType(), True),
            StructField("opening_hours", StringType(), True),
            StructField("traffic_info", StringType(), True),
            StructField("tips", StringType(), True),
            StructField("contact_info", StringType(), True),
            StructField("comments_json", StringType(), True),  # JSON字符串
            StructField("comments_count", IntegerType(), True),
            StructField("detail_crawl_time", StringType(), True),
            StructField("rating", DoubleType(), True),
            StructField("review_count", IntegerType(), True),
            StructField("price", DoubleType(), True),
            StructField("market_price", DoubleType(), True),
            StructField("price_type", StringType(), True),
            StructField("price_type_desc", StringType(), True),
            StructField("is_free", StringType(), True),
            StructField("area", StringType(), True),
            StructField("level", StringType(), True),
            StructField("detail_url", StringType(), True),
            StructField("poi_id", IntegerType(), True),
            StructField("district_id", IntegerType(), True),
            StructField("latitude", DoubleType(), True),
            StructField("longitude", DoubleType(), True),
            StructField("cover_image", StringType(), True),
            StructField("short_features", StringType(), True),
            StructField("tags", StringType(), True),
            StructField("crawl_time", StringType(), True),
        ])

        return schema

    def load_data(self) -> DataFrame:
        """
        加载CSV数据

        Returns:
            Spark DataFrame
        """
        print(f"\n[数据加载] 正在加载CSV文件: {CSV_DATA_PATH}")

        try:
            # 读取CSV文件，指定编码为utf-8
            print("[数据加载] 读取CSV文件...")
            self.df = self.spark.read \
                .option("header", "true") \
                .option("encoding", "utf-8") \
                .option("quote", "\"") \
                .option("escape", "\"") \
                .option("multiLine", "true") \
                .schema(self.define_schema()) \
                .csv(str(CSV_DATA_PATH))

            print("[数据加载] 数据读取完成，开始清洗...")
            # 数据清洗和转换
            self.df = self._clean_data(self.df)

            count = self.df.count()
            print(f"[数据加载] 加载完成，共 {count} 条记录")
            logger.info(f"数据加载成功，共 {count} 条记录")

            # 显示数据概览
            self.df.printSchema()
            self.df.show(5, truncate=False)

            print("[数据加载] 正在保存清洗后的景点数据...")
            # 保存清洗后的景点数据，供数据库导入使用
            self._save_cleaned_spots(self.df)
            print("[数据加载] 景点数据保存完成")

            return self.df

        except Exception as e:
            logger.error(f"加载数据失败: {e}")
            raise

    def _save_cleaned_spots(self, df: DataFrame):
        """
        把清洗后的景点数据保存为 JSON 文件。
        输出到 analysis_results/cleaned_spots.json，
        供 import_data.py 导入 MySQL 的 scenic_spots 表使用。
        """
        try:
            rows = df.select(
                "poi_id", "name", "city", "province",
                "rating", "review_count", "price", "is_free",
                "level", "area", "latitude", "longitude",
                "introduction", "opening_hours", "tips", "tags",
                "price_category", "rating_level"
            ).collect()

            spots = [row.asDict() for row in rows]

            output_path = OUTPUT_DIR / "cleaned_spots.json"
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(spots, f, ensure_ascii=False, indent=2, default=str)

            logger.info(f"清洗后景点数据已保存: {output_path}，共 {len(spots)} 条")
        except Exception as e:
            logger.warning(f"保存 cleaned_spots.json 失败（不影响分析流程）: {e}")

    def _clean_data(self, df: DataFrame) -> DataFrame:
        """
        数据清洗

        Args:
            df: 原始DataFrame

        Returns:
            清洗后的DataFrame
        """
        logger.info("开始数据清洗...")
        print("[数据清洗] 开始清洗数据...")

        # 1. 过滤无效数据（名称或城市为空）
        print("[数据清洗] 过滤无效数据...")
        df = df.filter(col("name").isNotNull() & col("city").isNotNull())

        # 2. 处理缺失值
        # 评分缺失时设为0
        print("[数据清洗] 处理评分缺失值...")
        df = df.withColumn("rating",
                          when(col("rating").isNull(), 0.0).otherwise(col("rating")))

        # 评论数量缺失时设为0
        df = df.withColumn("review_count",
                          when(col("review_count").isNull(), 0).otherwise(col("review_count")))

        # 3. 标准化省份和城市名称
        # 移除空格和特殊字符
        print("[数据清洗] 标准化省份城市...")
        df = df.withColumn("province",
                          when(col("province").isNull(), col("city")).otherwise(col("province")))

        # 4. 处理坐标数据
        # 确保经纬度在合理范围内（中国范围）
        print("[数据清洗] 验证坐标数据...")
        df = df.withColumn("latitude",
                          when((col("latitude") >= 15) & (col("latitude") <= 55), col("latitude"))
                          .otherwise(None))

        df = df.withColumn("longitude",
                          when((col("longitude") >= 70) & (col("longitude") <= 140), col("longitude"))
                          .otherwise(None))

        # 5. 解析评论JSON（可选，按需解析）
        # 这里先保留JSON字符串，在情感分析模块中解析

        # 6. 添加衍生字段
        # 价格类型分类
        print("[数据清洗] 添加价格分类...")
        df = df.withColumn("price_category",
                          when(col("is_free") == "True", "免费")
                          .when(col("price") <= 0, "免费")
                          .when(col("price") <= 50, "低价(≤50元)")
                          .when(col("price") <= 100, "中低价(51-100元)")
                          .when(col("price") <= 200, "中等价(101-200元)")
                          .when(col("price") <= 500, "中高价(201-500元)")
                          .otherwise("高价(>500元)"))

        # 评分等级分类
        print("[数据清洗] 添加评分等级...")
        df = df.withColumn("rating_level",
                          when(col("rating") >= 4.5, "优秀(≥4.5)")
                          .when(col("rating") >= 4.0, "良好(4.0-4.4)")
                          .when(col("rating") >= 3.5, "一般(3.5-3.9)")
                          .when(col("rating") >= 3.0, "较差(3.0-3.4)")
                          .otherwise("差(<3.0)"))

        print("[数据清洗] 清洗完成")
        logger.info(f"数据清洗完成，剩余 {df.count()} 条记录")
        return df

    def parse_comments_json(self, df: DataFrame) -> DataFrame:
        """
        解析评论JSON字段

        Args:
            df: 包含comments_json字段的DataFrame

        Returns:
            解析评论后的DataFrame
        """
        print("\n[数据加载] 解析评论JSON数据...")
        logger.info("解析评论JSON数据...")

        # 定义评论schema
        comment_schema = ArrayType(StructType([
            StructField("user_name", StringType(), True),
            StructField("user_avatar", StringType(), True),
            StructField("rating", DoubleType(), True),
            StructField("content", StringType(), True),
            StructField("publish_time", StringType(), True),
            StructField("publish_time_raw", StringType(), True),
            StructField("like_count", IntegerType(), True),
            StructField("comment_id", StringType(), True),
            StructField("useful_count", IntegerType(), True),
            StructField("reply_count", IntegerType(), True),
        ]))

        print("[数据加载] 正在解析JSON...")
        # 解析JSON
        df = df.withColumn("comments_parsed",
                          from_json(col("comments_json"), comment_schema))

        print("[数据加载] 正在展开评论...")
        # 展开评论（每个评论一行）
        comments_df = df.select(
            "poi_id", "name", "city",
            explode(col("comments_parsed")).alias("comment")
        ).select(
            "poi_id", "name", "city",
            col("comment.user_name").alias("user_name"),
            col("comment.rating").alias("user_rating"),
            col("comment.content").alias("comment_content"),
            col("comment.publish_time").alias("publish_time"),
            col("comment.like_count").alias("like_count"),
            col("comment.useful_count").alias("useful_count"),
        )

        count = comments_df.count()
        print(f"[数据加载] 评论解析完成，共 {count} 条评论")
        logger.info(f"解析完成，共 {count} 条评论")
        return comments_df

    def get_summary_statistics(self, df: DataFrame) -> Dict:
        """
        获取数据摘要统计

        Args:
            df: DataFrame

        Returns:
            摘要统计字典
        """
        logger.info("计算数据摘要统计...")

        summary = {
            "total_records": df.count(),
            "total_cities": df.select("city").distinct().count(),
            "total_provinces": df.select("province").distinct().count(),
            "avg_rating": df.agg({"rating": "avg"}).collect()[0][0],
            "avg_review_count": df.agg({"review_count": "avg"}).collect()[0][0],
            "total_comments": df.agg({"comments_count": "sum"}).collect()[0][0],
            "price_stats": {
                "avg_price": df.agg({"price": "avg"}).collect()[0][0],
                "min_price": df.agg({"price": "min"}).collect()[0][0],
                "max_price": df.agg({"price": "max"}).collect()[0][0],
            }
        }

        logger.info(f"摘要统计: {summary}")
        return summary

    def stop_spark(self):
        """停止Spark会话"""
        if self.spark:
            logger.info("停止Spark会话...")
            self.spark.stop()
            logger.info("Spark会话已停止")


if __name__ == "__main__":
    import logging
    logging.basicConfig(level=logging.INFO)

    # 测试数据加载
    loader = DataLoader()
    try:
        df = loader.load_data()
        summary = loader.get_summary_statistics(df)

        print("\n" + "="*60)
        print("数据加载测试完成")
        print("="*60)
        print(f"总记录数: {summary['total_records']}")
        print(f"城市数量: {summary['total_cities']}")
        print(f"平均评分: {summary['avg_rating']:.2f}")
        print(f"平均评论数: {summary['avg_review_count']:.1f}")

        # 测试评论解析
        comments_df = loader.parse_comments_json(df)
        comments_df.show(5, truncate=False)

    finally:
        loader.stop_spark()