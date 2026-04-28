#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
推荐系统主入口

提供命令行接口运行推荐系统
"""

import argparse
import logging
from .als_trainer import ALSTrainer, train_and_save
from .data_loader import RecommendationDataLoader

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


def main():
    """主入口"""
    parser = argparse.ArgumentParser(description="旅游景点推荐系统")
    parser.add_argument(
        "action",
        choices=["train", "generate", "stats"],
        help="要执行的操作"
    )
    parser.add_argument(
        "--top-n",
        type=int,
        default=10,
        help="推荐数量"
    )
    parser.add_argument(
        "--user-id",
        type=int,
        help="指定用户ID（可选）"
    )

    args = parser.parse_args()

    if args.action == "train":
        logger.info("开始训练ALS模型...")
        train_and_save()

    elif args.action == "generate":
        if not args.user_id:
            logger.error("生成推荐需要指定 --user-id")
            return
        logger.info(f"为用户 {args.user_id} 生成 Top {args.top_n} 推荐...")
        _generate_for_user(args.user_id, args.top_n)

    elif args.action == "stats":
        logger.info("查看推荐系统统计...")
        loader = RecommendationDataLoader()
        try:
            behavior_df = loader.load_user_behavior()
            if behavior_df:
                print(f"\n用户行为数据: {behavior_df.count()} 条")
                behavior_df.show(10)
        finally:
            loader.stop()


def _generate_for_user(user_id: int, top_n: int = 10):
    """从已训练的 user_recommendations 表中查询指定用户的推荐结果"""
    import pymysql
    from .data_loader import MYSQL_CONFIG as cfg

    conn = pymysql.connect(**cfg)
    cur = conn.cursor()
    cur.execute("""
        SELECT r.poi_id, r.score, s.name, s.city, s.rating, s.image_url
        FROM user_recommendations r
        JOIN scenic_spots s ON r.poi_id = s.poi_id
        WHERE r.user_id = %s
        ORDER BY r.rank_order ASC
        LIMIT %s
    """, (user_id, top_n))
    rows = cur.fetchall()
    conn.close()

    if not rows:
        print(f"用户 {user_id} 暂无推荐结果，请先运行 train 生成推荐")
        return

    print(f"\n用户 {user_id} 的 Top {top_n} 推荐：")
    print("-" * 80)
    for i, row in enumerate(rows, 1):
        print(f"{i}. [{row['name']}]({row['city']}) - 评分:{float(row['rating'])} 预测得分:{float(row['score']):.4f}")
    print("-" * 80)


if __name__ == "__main__":
    main()