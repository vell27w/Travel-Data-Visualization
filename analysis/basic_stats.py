#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
基础统计分析模块

提供景点数据的基础统计分析功能：
1. 景点数量按城市/省份分布
2. 评分分布统计
3. 价格区间分析
4. 热门景点排名
"""

import json
import logging
from datetime import datetime
from typing import Dict, Any

from pyspark.sql import DataFrame, SparkSession
from pyspark.sql.functions import col, count, avg, sum, desc, when
import pyspark.sql.functions as F

from .config import BASIC_STATS_OUTPUT, STATS_CONFIG

logger = logging.getLogger(__name__)


def _collect(df: DataFrame, limit: int = 200) -> list:
    """带 limit 的安全 collect，防止大数据量 OOM"""
    return df.limit(limit).collect()


def _row_to_float(row, key: str) -> float:
    v = row[key]
    return float(v) if v is not None else 0.0


class BasicStatistics:
    """基础统计分析类"""

    def __init__(self, spark_session: SparkSession):
        self.spark = spark_session

    # ------------------------------------------------------------------ #
    # 城市 / 省份分布
    # ------------------------------------------------------------------ #

    def analyze_city_distribution(self, df: DataFrame) -> Dict[str, Any]:
        """按城市和省份统计景点数量、评分、评论数"""
        logger.info("分析城市分布...")

        city_stats = df.groupBy("city", "province").agg(
            count("*").alias("spot_count"),
            avg("rating").alias("avg_rating"),
            avg("review_count").alias("avg_review_count"),
            sum("comments_count").alias("total_comments"),
        ).orderBy(desc("spot_count")).limit(STATS_CONFIG["top_n_cities"])

        city_list = [
            {
                "city": r["city"],
                "province": r["province"],
                "spot_count": r["spot_count"],
                "avg_rating": _row_to_float(r, "avg_rating"),
                "avg_review_count": _row_to_float(r, "avg_review_count"),
                "total_comments": r["total_comments"] or 0,
            }
            for r in city_stats.collect()
        ]

        province_stats = df.groupBy("province").agg(
            count("*").alias("spot_count"),
            avg("rating").alias("avg_rating"),
        ).orderBy(desc("spot_count"))

        province_list = [
            {
                "province": r["province"],
                "spot_count": r["spot_count"],
                "avg_rating": _row_to_float(r, "avg_rating"),
            }
            # 省份数量通常不多，100 条足够
            for r in _collect(province_stats, 100)
        ]

        result = {
            "top_cities": city_list,
            "province_distribution": province_list,
            "total_cities": df.select("city").distinct().count(),
            "total_provinces": df.select("province").distinct().count(),
        }
        logger.info(f"城市分析完成: {len(city_list)} 个主要城市")
        return result

    # ------------------------------------------------------------------ #
    # 评分分布
    # ------------------------------------------------------------------ #

    def analyze_rating_distribution(self, df: DataFrame) -> Dict[str, Any]:
        """评分分箱统计 + 高评分景点 Top10"""
        logger.info("分析评分分布...")

        summary_row = df.select(
            F.count("*").alias("total"),
            F.avg("rating").alias("avg_rating"),
            F.min("rating").alias("min_rating"),
            F.max("rating").alias("max_rating"),
            F.stddev("rating").alias("std_rating"),
        ).collect()[0]

        total = summary_row["total"]

        # PySpark 要求 when().when()...otherwise() 平铺，不能嵌套
        bin_col = (
            when((col("rating") >= 0) & (col("rating") < 1), "0-1分")
            .when((col("rating") >= 1) & (col("rating") < 2), "1-2分")
            .when((col("rating") >= 2) & (col("rating") < 3), "2-3分")
            .when((col("rating") >= 3) & (col("rating") < 4), "3-4分")
            .when((col("rating") >= 4) & (col("rating") < 5), "4-5分")
            .when(col("rating") == 5, "5分")
            .otherwise("未知")
        )

        bin_stats = (
            df.withColumn("rating_bin", bin_col)
            .groupBy("rating_bin").agg(
                count("*").alias("count"),
                avg("review_count").alias("avg_reviews"),
            ).orderBy("rating_bin")
        )

        bin_list = [
            {
                "rating_range": r["rating_bin"],
                "count": r["count"],
                "avg_reviews": _row_to_float(r, "avg_reviews"),
                "percentage": round(r["count"] / total * 100, 2) if total else 0,
            }
            for r in bin_stats.collect()
        ]

        high_rated_list = [
            {
                "name": r["name"],
                "city": r["city"],
                "rating": _row_to_float(r, "rating"),
                "review_count": r["review_count"],
            }
            for r in df.filter(col("rating") >= 4.5)
            .select("name", "city", "rating", "review_count")
            .orderBy(desc("rating"), desc("review_count"))
            .limit(10).collect()
        ]

        result = {
            "summary": {
                "total": total,
                "avg_rating": _row_to_float(summary_row, "avg_rating"),
                "min_rating": _row_to_float(summary_row, "min_rating"),
                "max_rating": _row_to_float(summary_row, "max_rating"),
                "std_rating": _row_to_float(summary_row, "std_rating"),
            },
            "rating_distribution": bin_list,
            "top_rated_spots": high_rated_list,
            "high_rated_count": len(high_rated_list),
        }
        logger.info(f"评分分析完成: 平均评分 {result['summary']['avg_rating']:.2f}")
        return result

    # ------------------------------------------------------------------ #
    # 价格分布
    # ------------------------------------------------------------------ #

    def analyze_price_distribution(self, df: DataFrame) -> Dict[str, Any]:
        """价格分箱统计 + 免费景点数 + 高价 Top10"""
        logger.info("分析价格分布...")

        price_df = df.filter(col("price").isNotNull() & (col("price") > 0))

        summary_row = price_df.select(
            F.count("*").alias("total_paid"),
            F.avg("price").alias("avg_price"),
            F.min("price").alias("min_price"),
            F.max("price").alias("max_price"),
            F.stddev("price").alias("std_price"),
        ).collect()[0]

        # PySpark 要求 when().when()...otherwise() 平铺，不能嵌套
        bin_col = (
            when((col("price") >= 0)    & (col("price") < 50),   "0-50元")
            .when((col("price") >= 50)  & (col("price") < 100),  "50-100元")
            .when((col("price") >= 100) & (col("price") < 200),  "100-200元")
            .when((col("price") >= 200) & (col("price") < 500),  "200-500元")
            .when((col("price") >= 500) & (col("price") < 1000), "500-1000元")
            .when(col("price") >= 1000, ">1000元")
            .otherwise("未知")
        )

        total_paid = summary_row["total_paid"]
        bin_stats = (
            price_df.withColumn("price_bin", bin_col)
            .groupBy("price_bin").agg(
                count("*").alias("count"),
                avg("rating").alias("avg_rating"),
                avg("review_count").alias("avg_reviews"),
            ).orderBy("price_bin")
        )

        bin_list = [
            {
                "price_range": r["price_bin"],
                "count": r["count"],
                "avg_rating": _row_to_float(r, "avg_rating"),
                "avg_reviews": _row_to_float(r, "avg_reviews"),
                "percentage": round(r["count"] / total_paid * 100, 2) if total_paid else 0,
            }
            for r in bin_stats.collect()
        ]

        free_count = df.filter(
            (col("is_free") == "True") | col("price").isNull() | (col("price") <= 0)
        ).count()

        expensive_list = [
            {
                "name": r["name"],
                "city": r["city"],
                "price": _row_to_float(r, "price"),
                "rating": _row_to_float(r, "rating"),
                "review_count": r["review_count"],
            }
            for r in price_df.filter(col("price") > 100)
            .select("name", "city", "price", "rating", "review_count")
            .orderBy(desc("price")).limit(10).collect()
        ]

        result = {
            "summary": {
                "total_spots": df.count(),
                "total_paid": total_paid,
                "free_count": free_count,
                "avg_price": _row_to_float(summary_row, "avg_price"),
                "min_price": _row_to_float(summary_row, "min_price"),
                "max_price": _row_to_float(summary_row, "max_price"),
            },
            "price_distribution": bin_list,
            "expensive_spots": expensive_list,
            "price_correlation": self._analyze_price_rating_correlation(price_df),
        }
        logger.info(f"价格分析完成: {free_count} 个免费, {total_paid} 个收费景点")
        return result

    def _analyze_price_rating_correlation(self, df: DataFrame) -> Dict[str, Any]:
        """价格与评分相关系数 + 每50元分组的平均评分"""
        try:
            correlation = df.stat.corr("price", "rating")
            group_data = [
                {
                    "price_group": r["price_group"],
                    "avg_rating": _row_to_float(r, "avg_rating"),
                    "count": r["count"],
                }
                for r in (
                    df.withColumn("price_group", F.floor(col("price") / 50) * 50)
                    .groupBy("price_group").agg(
                        avg("rating").alias("avg_rating"),
                        count("*").alias("count"),
                    ).filter(col("count") >= 5).orderBy("price_group")
                    .collect()
                )
            ]
            return {"correlation": float(correlation) if correlation else 0.0, "group_analysis": group_data}
        except Exception as e:
            logger.warning(f"价格评分相关性分析失败: {e}")
            return {"correlation": 0.0, "group_analysis": []}

    # ------------------------------------------------------------------ #
    # 热门景点
    # ------------------------------------------------------------------ #

    def analyze_popular_spots(self, df: DataFrame) -> Dict[str, Any]:
        """评论数最多的景点 + 高评分热门景点"""
        logger.info("分析热门景点...")

        popular_list = [
            {
                "name": r["name"],
                "city": r["city"],
                "rating": _row_to_float(r, "rating"),
                "review_count": r["review_count"],
                "comments_count": r["comments_count"] or 0,
            }
            for r in df.filter(col("review_count") > 0)
            .select("name", "city", "rating", "review_count", "comments_count")
            .orderBy(desc("review_count")).limit(15).collect()
        ]

        high_quality_list = [
            {
                "name": r["name"],
                "city": r["city"],
                "rating": _row_to_float(r, "rating"),
                "review_count": r["review_count"],
            }
            for r in df.filter((col("rating") >= 4.0) & (col("review_count") >= 100))
            .select("name", "city", "rating", "review_count")
            .orderBy(desc("rating"), desc("review_count")).limit(10).collect()
        ]

        result = {
            "most_reviewed_spots": popular_list,
            "high_quality_spots": high_quality_list,
            "total_popular_spots": len(popular_list),
        }
        logger.info(f"热门景点分析完成: {len(popular_list)} 个热门景点")
        return result

    # ------------------------------------------------------------------ #
    # 主入口
    # ------------------------------------------------------------------ #

    def run_all_analysis(self, df: DataFrame) -> Dict[str, Any]:
        """运行所有基础统计分析，保存结果到 JSON"""
        logger.info("开始运行所有基础统计分析...")
        try:
            results = {
                "city_distribution": self.analyze_city_distribution(df),
                "rating_distribution": self.analyze_rating_distribution(df),
                "price_distribution": self.analyze_price_distribution(df),
                "popular_spots": self.analyze_popular_spots(df),
                "timestamp": datetime.now().isoformat(),  # 修复：不再用 Column 对象
            }
            self.save_results(results)
            logger.info("基础统计分析完成")
            return results
        except Exception as e:
            logger.error(f"基础统计分析失败: {e}")
            raise

    def save_results(self, results: Dict[str, Any]):
        """保存分析结果到 JSON 文件"""
        try:
            with open(BASIC_STATS_OUTPUT, "w", encoding="utf-8") as f:
                json.dump(results, f, ensure_ascii=False, indent=2, default=str)
            logger.info(f"分析结果已保存到: {BASIC_STATS_OUTPUT}")
        except Exception as e:
            logger.error(f"保存分析结果失败: {e}")


if __name__ == "__main__":
    import logging
    from data_loader import DataLoader

    logging.basicConfig(level=logging.INFO)

    loader = DataLoader()
    try:
        df = loader.load_data()
        analyzer = BasicStatistics(loader.spark)
        results = analyzer.run_all_analysis(df)

        print("\n" + "=" * 60)
        print("基础统计分析测试完成")
        print("=" * 60)
        print(f"\n城市分布: {results['city_distribution']['total_cities']} 个城市")
        print(f"评分统计: 平均 {results['rating_distribution']['summary']['avg_rating']:.2f} 分")
        print(f"价格统计: {results['price_distribution']['summary']['free_count']} 个免费景点")
    finally:
        loader.stop_spark()