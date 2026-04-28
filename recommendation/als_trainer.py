#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ALS协同过滤推荐模块

使用PySpark MLlib实现矩阵分解推荐算法
"""

import os
import sys
import logging

# 设置环境变量
os.environ["PYSPARK_PYTHON"] = sys.executable
os.environ["PYSPARK_DRIVER_PYTHON"] = sys.executable

from pyspark.ml.recommendation import ALS
from pyspark.ml import PipelineModel
from pyspark.sql import DataFrame
from pyspark.sql.functions import col, when, udf, explode
from pyspark.sql import Window
from pyspark.sql.types import IntegerType

from recommendation.config import ALS_CONFIG, RECOMMEND_CONFIG
from recommendation.data_loader import RecommendationDataLoader

logger = logging.getLogger(__name__)


class ALSTrainer:
    """ALS模型训练器"""

    def __init__(self, spark_session=None):
        self.loader = RecommendationDataLoader(spark_session)
        self.spark = self.loader.spark
        self.model = None

    def train(self, ratings_df: DataFrame) -> PipelineModel:
        """
        训练ALS模型

        Args:
            ratings_df: 评分数据 (userId, poiId, rating)

        Returns:
            训练好的模型
        """
        logger.info("开始训练ALS模型...")

        # 确保userId和poiId是整数类型
        ratings_df = ratings_df.withColumn("userId", col("userId").cast(IntegerType()))
        ratings_df = ratings_df.withColumn("poiId", col("poiId").cast(IntegerType()))

        # 创建ALS模型
        als = ALS(
            maxIter=ALS_CONFIG["iterations"],
            regParam=ALS_CONFIG["lambda_"],
            rank=ALS_CONFIG["rank"],
            nonnegative=ALS_CONFIG["nonnegative"],
            userCol="userId",
            itemCol="poiId",
            ratingCol="rating",
            coldStartStrategy="nan"
        )

        # 训练模型
        self.model = als.fit(ratings_df)
        logger.info("ALS模型训练完成")

        return self.model

    def generate_recommendations(self, model: PipelineModel,
                           users_df: DataFrame = None,
                           poi_df: DataFrame = None,
                           top_n: int = None) -> DataFrame:
        """
        为用户生成推荐

        Args:
            model: 训练好的ALS模型
            users_df: 用户数据，如果为None则使用所有有行为的用户
            poi_df: 景点数据，如果为None则使用所有景点
            top_n: 推荐数量

        Returns:
            推荐结果DataFrame
        """
        if top_n is None:
            top_n = RECOMMEND_CONFIG["top_n"]

        logger.info(f"为用户生成Top {top_n}推荐...")

        # 获取用户和景点列表
        if users_df is None:
            users_df = self.loader.load_users()
        if poi_df is None:
            poi_df = self.loader.load_poi_data()

        # 使用ALS的recommendForUsers方法
        recommendations = model.recommendForUserSubset(
            users_df.select("userId").distinct(),
            top_n
        )

        # 展开推荐结果
        recommendations = recommendations.select(
            "userId",
            explode("recommendations").alias("rec")
        ).select(
            "userId",
            col("rec.poiId").alias("poiId"),
            col("rec.rating").alias("score")
        )

        # 添加排名
        recommendations = recommendations.withColumn(
            "rank_order",
            when(col("poiId").isNotNull(), 1).otherwise(0)
        )

        # 为每个用户添加排名序号
        from pyspark.sql.functions import row_number
        window = Window.partitionBy("userId").orderBy(col("score").desc())
        recommendations = recommendations.withColumn(
            "rank_order",
            row_number().over(window)
        )

        logger.info(f"推荐生成完成，共 {recommendations.count()} 条")
        return recommendations

    def save_model(self, model: PipelineModel, path: str):
        """保存模型"""
        logger.info(f"保存模型到 {path}...")
        model.save(path)
        logger.info("模型保存完成")

    def load_model(self, path: str) -> PipelineModel:
        """加载模型"""
        logger.info(f"从 {path} 加载模型...")
        model = PipelineModel.load(path)
        logger.info("模型加载完成")
        return model

    def stop(self):
        """停止Spark会话"""
        self.loader.stop()


def train_and_save():
    """训练并保存模型的入口函数"""
    import logging
    logging.basicConfig(level=logging.INFO)

    trainer = ALSTrainer()
    try:
        # 1. 加载数据
        ratings_df = trainer.loader.load_user_behavior()
        if ratings_df is None:
            print("没有足够的用户行为数据，无法训练模型")
            return

        # 2. 训练模型
        model = trainer.train(ratings_df)

        # 3. 生成推荐
        recommendations = trainer.generate_recommendations(model)
        recommendations.show(20, truncate=False)

        # 4. 保存推荐结果到MySQL
        print("\n保存推荐结果到MySQL...")
        save_recommendations_to_db(recommendations)

        print("\n推荐生成完成!")
        trainer.stop()

        # 更新模型状态为成功
        update_model_status_success(8, 80)

    except Exception as e:
        logger.error(f"训练失败: {e}")
        update_model_status_failed()
        raise


def save_recommendations_to_db(recommendations_df: DataFrame):
    """保存推荐结果到MySQL"""
    import pymysql
    from .config import MYSQL_CONFIG

    # 收集推荐数据
    recs = recommendations_df.collect()

    if not recs:
        print("没有推荐结果需要保存")
        return

    conn = pymysql.connect(**MYSQL_CONFIG)
    try:
        with conn.cursor() as cursor:
            # 批量插入
            for rec in recs:
                cursor.execute("""
                    INSERT INTO user_recommendations (user_id, poi_id, score, rank_order)
                    VALUES (%s, %s, %s, %s)
                    ON DUPLICATE KEY UPDATE
                    score = VALUES(score),
                    rank_order = VALUES(rank_order),
                    updated_at = NOW()
                """, (rec["userId"], rec["poiId"], rec["score"], rec["rank_order"]))

            conn.commit()
            print(f"推荐结果已保存，共 {len(recs)} 条")

    except Exception as e:
        logger.error(f"保存推荐结果失败: {e}")
        conn.rollback()
        raise

    finally:
        conn.close()


def update_model_status_success(user_coverage, matrix_size):
    """更新模型状态为成功"""
    import pymysql
    from .config import MYSQL_CONFIG

    conn = pymysql.connect(**MYSQL_CONFIG)
    try:
        with conn.cursor() as cursor:
            cursor.execute("""
                UPDATE als_model_status
                SET status = 'success', user_coverage = %s, matrix_size = %s,
                    last_run_time = NOW(), updated_at = NOW()
                WHERE id = (SELECT id FROM (SELECT id FROM als_model_status ORDER BY id DESC LIMIT 1) AS t)
            """, (user_coverage, matrix_size))
            conn.commit()
        print("模型状态已更新为success")
    finally:
        conn.close()


def update_model_status_failed():
    """更新模型状态为失败"""
    import pymysql
    from .config import MYSQL_CONFIG

    conn = pymysql.connect(**MYSQL_CONFIG)
    try:
        with conn.cursor() as cursor:
            cursor.execute("""
                UPDATE als_model_status
                SET status = 'failed', updated_at = NOW()
                WHERE id = (SELECT id FROM (SELECT id FROM als_model_status ORDER BY id DESC LIMIT 1) AS t)
            """)
            conn.commit()
        print("模型状态已更新为failed")
    finally:
        conn.close()


if __name__ == "__main__":
    train_and_save()