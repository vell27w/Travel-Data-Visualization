#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
旅游景点数据分析主控制器

集成所有分析模块，提供统一的命令行界面
"""

import argparse
import json
import logging
import sys
import time
from datetime import datetime
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from analysis.data_loader import DataLoader
from analysis.basic_stats import BasicStatistics
from analysis.sentiment_analysis import SentimentAnalyzer
from analysis.spatial_temporal import SpatialTemporalAnalyzer
from analysis.config import OUTPUT_DIR, LOG_CONFIG


class AnalysisController:
    """分析控制器"""

    def __init__(self, log_level: str = "INFO", limit: int = 0):
        """
        初始化分析控制器

        Args:
            log_level: 日志级别
            limit: 情感分析评论数量限制（0=全量）
        """
        self.log_level = log_level
        self.limit = limit
        self.setup_logging()

        self.loader = None
        self.spark_session = None
        self.df = None
        self.comments_df = None

        logger.info("分析控制器初始化完成")

    def setup_logging(self):
        """设置日志"""
        global logger
        logging.basicConfig(
            level=getattr(logging, self.log_level),
            format=LOG_CONFIG["format"],
            handlers=[
                logging.FileHandler(LOG_CONFIG["file"], encoding="utf-8"),
                logging.StreamHandler()
            ]
        )
        logger = logging.getLogger(__name__)

    def initialize(self):
        """初始化数据加载器"""
        logger.info("初始化数据加载器...")
        self.loader = DataLoader()
        return self.loader

    def load_data(self):
        """加载数据"""
        logger.info("加载数据...")
        self.df = self.loader.load_data()
        return self.df

    def parse_comments(self):
        """解析评论数据"""
        logger.info("解析评论数据...")
        self.comments_df = self.loader.parse_comments_json(self.df)
        # 🚀 核心优化1：增加分区（解决 (0+1)/1 问题）
        self.comments_df = self.comments_df.repartition(5)

        # 🚀 核心优化2：缓存（避免后面重复计算 SnowNLP）
        self.comments_df = self.comments_df.cache()

        # 🚀 核心优化3：触发执行（真正缓存）
        self.total_comments = self.comments_df.count()
        logger.info(f"评论数据分区数: {self.comments_df.rdd.getNumPartitions()}")
        
        return self.comments_df

    def run_basic_analysis(self) -> dict:
        """运行基础统计分析"""
        logger.info("=" * 60)
        logger.info("开始基础统计分析")
        logger.info("=" * 60)

        analyzer = BasicStatistics(self.loader.spark)
        results = analyzer.run_all_analysis(self.df)

        logger.info("基础统计分析完成")
        return results

    def run_sentiment_analysis(self) -> dict:
        """运行情感分析和单景点深度分析（合并流程）"""
        logger.info("=" * 60)
        logger.info("开始评论情感分析和单景点深度分析")
        logger.info("=" * 60)

        if self.comments_df is None:
            self.parse_comments()

        analyzer = SentimentAnalyzer(self.loader.spark)

        # 核心优化：一次性完成情感打分和单景点分析
        # 不再分别运行全局汇总 + 单景点分析
        print("\n[主流程] 步骤3: 情感分析（打分 + 单景点分析）...")

        # ===== 关键修复：先进行情感打分 =====
        # 检查是否有 sentiment_score 字段，如果没有则先打分
        if "sentiment_score" not in self.comments_df.columns:
            print("[主流程] 正在进行情感打分（这可能需要一些时间）...")
            self.comments_df = analyzer.analyze_comments_sentiment(
                self.comments_df.limit(self.limit) if self.limit > 0 else self.comments_df
            )
            self.comments_df = self.comments_df.repartition(5).cache()
            self.comments_df.count()
            print("[主流程] 情感打分完成")

        # 直接运行单景点分析，内部会：
        # 1. 对评论打情感分（已完成）
        # 2. 按景点汇总情感
        # 3. 生成每个景点的详情
        spots_df = self.df.select("poi_id", "name", "city").distinct()
        single_spot_results = analyzer.run_single_spot_with_scored_df(
            self.comments_df,
            spots_df
        )

        # 从单景点结果汇总全局统计
        all_scores = []
        all_ratings = []
        for spot in single_spot_results:
            all_scores.append(spot.get("avg_sentiment", 0.5) * spot.get("comment_count", 0))
            all_ratings.append(spot.get("avg_rating", 0) * spot.get("comment_count", 0))

        total_comments = sum(spot.get("comment_count", 0) for spot in single_spot_results)
        avg_sentiment = sum(all_scores) / total_comments if total_comments > 0 else 0.5
        avg_rating = sum(all_ratings) / total_comments if total_comments > 0 else 0

        positive_count = sum(spot.get("positive_count", 0) for spot in single_spot_results)
        negative_count = sum(spot.get("negative_count", 0) for spot in single_spot_results)

        sentiment_results = {
            "overall": {
                "total_comments": total_comments,
                "avg_sentiment": avg_sentiment,
                "avg_user_rating": avg_rating,
                "positive_percentage": round(positive_count / total_comments * 100, 2) if total_comments > 0 else 0,
                "negative_percentage": round(negative_count / total_comments * 100, 2) if total_comments > 0 else 0,
            },
            "spot_sentiment": single_spot_results,  # 每个景点的详细情感
        }

        logger.info("情感分析和单景点分析完成")
        return sentiment_results

    def run_spatial_analysis(self) -> dict:
        """运行空间分析"""
        logger.info("=" * 60)
        logger.info("开始空间分析")
        logger.info("=" * 60)

        analyzer = SpatialTemporalAnalyzer(self.loader.spark)
        results = analyzer.run_spatial_analysis(self.df)

        logger.info("空间分析完成")
        return results

    def run_temporal_analysis(self) -> dict:
        """运行时间分析"""
        logger.info("=" * 60)
        logger.info("开始时间分析")
        logger.info("=" * 60)

        if self.comments_df is None:
            self.parse_comments()

        analyzer = SpatialTemporalAnalyzer(self.loader.spark)
        results = analyzer.run_temporal_analysis(self.comments_df)

        logger.info("时间分析完成")
        return results

    def run_single_spot_analysis(self) -> dict:
        """运行单景点深度分析"""
        logger.info("=" * 60)
        logger.info("开始单景点深度分析")
        logger.info("=" * 60)

        if self.comments_df is None:
            self.parse_comments()

        # 检查是否已有情感分析结果
        if "sentiment_score" not in self.comments_df.columns:
            logger.info("评论数据尚未进行情感分析，先进行情感分析...")
            analyzer = SentimentAnalyzer(self.loader.spark)
            self.comments_df = analyzer.analyze_comments_sentiment(self.comments_df)
            self.comments_df = self.comments_df.repartition(5).cache()
            self.comments_df.count()

        # 使用已有的情感分析结果进行单景点分析
        analyzer = SentimentAnalyzer(self.loader.spark)
        spots_df = self.df.select("poi_id", "name", "city").distinct()

        # 调用新方法，传入已评分的评论
        results = analyzer.run_single_spot_with_scored_df(self.comments_df, spots_df)

        logger.info("单景点深度分析完成")
        return {"spot_analysis": results}

    def run_all_analysis(self) -> dict:
        """运行所有分析"""
        print("\n" + "=" * 60)
        print("开始完整数据分析流程")
        print("=" * 60)
        logger.info("=" * 60)
        logger.info("开始完整数据分析流程")
        logger.info("=" * 60)

        start_time = time.time()

        try:
            # 初始化
            print("\n[主流程] 步骤1: 初始化...")
            self.initialize()
            self.load_data()
            self.parse_comments()

            # 运行各模块分析
            print("\n[主流程] 步骤2: 基础统计分析...")
            basic_results = self.run_basic_analysis()

            # 情感分析（包含单景点深度分析）
            print("\n[主流程] 步骤3: 情感分析（含单景点深度分析）...")
            sentiment_results = self.run_sentiment_analysis()

            # 空间分析（可选，首页地图用）
            print("\n[主流程] 步骤4: 空间分析...")
            spatial_results = self.run_spatial_analysis()

            # 整合结果
            all_results = {
                "basic_statistics": basic_results,
                "sentiment_analysis": sentiment_results,
                "spatial_analysis": spatial_results,
                "metadata": {
                    "total_records": self.df.count(),
                    "total_comments": self.comments_df.count() if self.comments_df else 0,
                    "analysis_timestamp": datetime.now().isoformat(),
                    "execution_time_seconds": time.time() - start_time
                }
            }

            # 保存完整结果
            self.save_complete_results(all_results)

            logger.info("=" * 60)
            logger.info("所有分析完成!")
            logger.info(f"总执行时间: {time.time() - start_time:.2f} 秒")
            logger.info("=" * 60)

            return all_results

        except Exception as e:
            logger.error(f"分析流程失败: {e}")
            raise
        finally:
            self.cleanup()

    def save_complete_results(self, results: dict):
        """保存完整分析结果"""
        output_file = OUTPUT_DIR / "complete_analysis_results.json"
        try:
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(results, f, ensure_ascii=False, indent=2)
            logger.info(f"完整分析结果已保存到: {output_file}")
        except Exception as e:
            logger.error(f"保存完整结果失败: {e}")

    def print_summary(self, results: dict):
        """打印分析摘要"""
        if not results:
            logger.warning("没有分析结果可显示")
            return

        print("\n" + "=" * 80)
        print("旅游景点数据分析摘要")
        print("=" * 80)

        metadata = results.get("metadata", {})
        basic = results.get("basic_statistics", {})
        sentiment = results.get("sentiment_analysis", {}).get("sentiment_analysis", {})
        spatial = results.get("spatial_analysis", {}).get("spatial_distribution", {})

        print(f"\n📊 数据概览:")
        print(f"   景点总数: {metadata.get('total_records', 'N/A')}")
        print(f"   评论总数: {metadata.get('total_comments', 'N/A')}")
        print(f"   分析时间: {metadata.get('analysis_timestamp', 'N/A')}")
        exec_time = metadata.get('execution_time_seconds')
        exec_time_str = f"{exec_time:.2f}秒" if isinstance(exec_time, (int, float)) else 'N/A'
        print(f"   执行时间: {exec_time_str}")

        if basic and basic.get("city_distribution"):
            city_stats = basic["city_distribution"]
            print(f"\n🏙️  城市分布:")
            print(f"   城市数量: {city_stats.get('total_cities', 'N/A')}")
            print(f"   省份数量: {city_stats.get('total_provinces', 'N/A')}")

            if city_stats.get("top_cities"):
                top_city = city_stats["top_cities"][0]
                print(f"   景点最多城市: {top_city.get('city')} ({top_city.get('spot_count')}个景点)")

        if basic and basic.get("rating_distribution"):
            rating_stats = basic["rating_distribution"]["summary"]
            print(f"\n⭐ 评分统计:")
            print(f"   平均评分: {rating_stats.get('avg_rating', 0):.2f}")
            print(f"   最高评分: {rating_stats.get('max_rating', 0):.2f}")
            print(f"   最低评分: {rating_stats.get('min_rating', 0):.2f}")

        if sentiment and sentiment.get("overall"):
            sentiment_stats = sentiment["overall"]
            print(f"\n😊 情感分析:")
            print(f"   平均情感得分: {sentiment_stats.get('avg_sentiment', 0):.3f}")
            print(f"   正面评论: {sentiment_stats.get('positive_percentage', 0):.1f}%")
            print(f"   负面评论: {sentiment_stats.get('negative_percentage', 0):.1f}%")

        if spatial:
            print(f"\n🗺️  空间分析:")
            print(f"   有坐标的景点: {spatial.get('total_with_coordinates', 0)}")
            print(f"   坐标覆盖率: {spatial.get('coverage_percentage', 0):.1f}%")
            print(f"   热点区域: {len(spatial.get('hotspots', []))}个")

        print("\n" + "=" * 80)
        print(f"分析结果文件保存在: {OUTPUT_DIR}")
        print("=" * 80)

    def cleanup(self):
        """清理资源"""
        logger.info("清理资源...")
        if self.loader:
            self.loader.stop_spark()
            logger.info("Spark会话已停止")


def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description="旅游景点数据分析系统",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  python main.py --all                    # 运行所有分析
  python main.py --basic                  # 只运行基础分析
  python main.py --sentiment --spatial    # 运行情感和空间分析
  python main.py --test                   # 测试模式
        """
    )

    parser.add_argument("--all", action="store_true", help="运行所有分析")
    parser.add_argument("--basic", action="store_true", help="基础统计分析")
    parser.add_argument("--sentiment", action="store_true", help="情感分析")
    parser.add_argument("--spatial", action="store_true", help="空间分析")
    parser.add_argument("--temporal", action="store_true", help="时间分析")
    parser.add_argument("--single-spot", action="store_true", help="单景点深度分析")
    parser.add_argument("--test", action="store_true", help="测试模式（快速测试）")
    parser.add_argument("--limit", type=int, default=0, help="情感分析评论数量限制（0=全量，50=测试模式）")
    parser.add_argument("--log", default="INFO", choices=["DEBUG", "INFO", "WARNING", "ERROR"],
                       help="日志级别（默认: INFO）")

    args = parser.parse_args()

    # 如果没有指定任何分析类型，默认运行所有
    if not any([args.all, args.basic, args.sentiment, args.spatial, args.temporal, args.single_spot, args.test]):
        args.all = True

    controller = AnalysisController(log_level=args.log, limit=args.limit)

    try:
        if args.test:
            # 测试模式：快速验证
            logger.info("进入测试模式...")
            controller.initialize()
            df = controller.load_data()
            summary = controller.loader.get_summary_statistics(df)
            logger.info(f"测试完成: {summary['total_records']} 条记录")
            controller.cleanup()
            return

        if args.all:
            # 运行所有分析
            results = controller.run_all_analysis()
            controller.print_summary(results)
        else:
            # 运行指定分析
            controller.initialize()
            controller.load_data()

            results = {}

            if args.basic:
                results["basic_statistics"] = controller.run_basic_analysis()

            if args.sentiment:
                results["sentiment_analysis"] = controller.run_sentiment_analysis()

            if args.spatial:
                results["spatial_analysis"] = controller.run_spatial_analysis()

            if results:
                # 添加 metadata
                results["metadata"] = {
                    "total_records": controller.df.count() if controller.df else 0,
                    "total_comments": controller.comments_df.count() if controller.comments_df else 0,
                }
                controller.print_summary(results)

    except KeyboardInterrupt:
        logger.info("用户中断分析")
    except Exception as e:
        logger.error(f"分析失败: {e}", exc_info=True)
        sys.exit(1)
    finally:
        controller.cleanup()


if __name__ == "__main__":
    main()