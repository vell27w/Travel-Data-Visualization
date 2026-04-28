#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""携程主爬虫脚本"""

import time
import random
import logging
from typing import List, Dict, Optional
from datetime import datetime

from ctrip_downloader import download_ctrip_with_retry
from ctrip_parser import parse_ctrip_attraction_list
from saver import save_ctrip_scenic_data_to_csv

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class CtripScenicScraper:
    """携程景点爬虫"""

    def __init__(self, base_delay: float = 3.0, max_pages: int = 10, page_size: int = 30, enable_detail_crawl: bool = False):
        """
        初始化爬虫

        Args:
            base_delay: 基础延迟时间（秒）
            max_pages: 每城市最大爬取页数
            page_size: 每页数量
            enable_detail_crawl: 是否启用详细页爬取
        """
        self.base_delay = base_delay
        self.max_pages = max_pages
        self.page_size = page_size
        self.enable_detail_crawl = enable_detail_crawl

        # 携程城市映射 (district_id -> 城市信息)
        # 根据用户提供的信息: districtId=1是北京，2是上海
        self.cities = [
            {"district_id": 1, "name": "北京", "province": "北京"},
            {"district_id": 2, "name": "上海", "province": "上海"},
            {"district_id": 104, "name": "成都", "province": "四川"},
            {"district_id": 152, "name": "广州", "province": "广东"},
            {"district_id": 166, "name": "南宁", "province": "广西"},
            {"district_id": 14, "name": "杭州", "province": "浙江"},
            {"district_id": 11, "name": "苏州", "province": "江苏"},
            {"district_id": 9, "name": "南京", "province": "江苏"},
            {"district_id": 7, "name": "西安", "province": "陕西"},
            {"district_id": 158, "name": "重庆", "province": "重庆"},
            {"district_id": 33, "name": "贵阳", "province": "贵州"},
            {"district_id": 145, "name": "武汉", "province": "湖北"},
            {"district_id": 148, "name": "长沙", "province": "湖南"},
            {"district_id": 157, "name": "郑州", "province": "河南"},
            {"district_id": 5, "name": "青岛", "province": "山东"},
            {"district_id": 117, "name": "乌鲁木齐", "province": "新疆"},
            {"district_id": 164, "name": "福州", "province": "福建"},
            {"district_id": 37, "name": "海口", "province": "海南"},
            {"district_id": 29, "name": "昆明", "province": "云南"},
            {"district_id": 154, "name": "天津", "province": "天津"},
        ]

    def scrape_city(self, city_info: Dict) -> List[Dict]:
        """
        爬取单个城市的景点数据

        Args:
            city_info: 城市信息字典，包含district_id, name, province

        Returns:
            该城市的景点数据列表
        """
        city_data = []
        district_id = city_info["district_id"]
        city_name = city_info["name"]
        province = city_info["province"]

        logger.info(f"开始爬取 {province}{city_name} 的景点数据 (district_id={district_id})...")

        for page in range(1, self.max_pages + 1):
            logger.info(f"爬取第 {page} 页")

            # 下载景点列表
            json_response = download_ctrip_with_retry(district_id, page, page_size=self.page_size)
            if not json_response:
                logger.warning(f"第 {page} 页下载失败，跳过")
                continue

            # 解析JSON响应
            scenic_items = parse_ctrip_attraction_list(json_response)
            if not scenic_items:
                logger.warning(f"第 {page} 页没有找到景点数据，可能已到末尾")
                break

            logger.info(f"第 {page} 页找到 {len(scenic_items)} 个景点")

            # 处理每个景点
            for item in scenic_items:
                scenic_data = self._process_scenic_item(item, city_name, province)
                if scenic_data:
                    city_data.append(scenic_data)

                # 景点间随机延迟
                delay = self.base_delay + random.uniform(0.5, 1.5)
                time.sleep(delay)

            # 页间延迟
            page_delay = self.base_delay * 2 + random.uniform(2, 4)
            logger.info(f"等待 {page_delay:.1f} 秒后处理下一页...")
            time.sleep(page_delay)

        logger.info(f"{province}{city_name} 爬取完成，共 {len(city_data)} 个景点")
        return city_data

    def _process_scenic_item(self, item: Dict, city_name: str, province: str) -> Optional[Dict]:
        """
        处理单个景点项

        Args:
            item: 景点基本信息（从API解析）
            city_name: 城市名称
            province: 省份名称

        Returns:
            处理后的景点数据
        """
        try:
            # 基础信息
            scenic_data = {
                "name": item.get("name", ""),
                "city": city_name,
                "province": province,
                "district_id": item.get("district_id"),
                "poi_id": item.get("poi_id"),
                "detail_url": item.get("detail_url", ""),
                "crawl_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            }

            # 详细页爬取（如果启用）
            if self.enable_detail_crawl and scenic_data["detail_url"] and scenic_data["poi_id"]:
                try:
                    # 延迟避免请求过快
                    import time
                    import random
                    detail_delay = self.base_delay + random.uniform(1.0, 2.0)
                    logger.info(f"等待 {detail_delay:.1f} 秒后爬取详细页...")
                    time.sleep(detail_delay)

                    # 导入详细页爬虫
                    from ctrip_detail_crawler import CtripDetailCrawler

                    # 创建详细页爬虫实例
                    detail_crawler = CtripDetailCrawler(base_delay=self.base_delay)

                    # 爬取详细页数据
                    logger.info(f"爬取详细页: {scenic_data['name']}")
                    detail_data = detail_crawler.crawl_detail_page(
                        scenic_data["detail_url"],
                        scenic_data["poi_id"]
                    )

                    if detail_data:
                        # 合并详细页数据
                        scenic_data["introduction"] = detail_data.get("introduction", "")
                        scenic_data["opening_hours"] = detail_data.get("opening_hours", "")
                        scenic_data["traffic_info"] = detail_data.get("traffic_info", "")
                        scenic_data["tips"] = detail_data.get("tips", "")
                        scenic_data["contact_info"] = detail_data.get("contact_info", "")

                        # 将评论列表转换为JSON字符串
                        import json
                        comments = detail_data.get("comments", [])
                        scenic_data["comments_json"] = json.dumps(comments, ensure_ascii=False)
                        scenic_data["comments_count"] = len(comments)
                        scenic_data["detail_crawl_time"] = detail_data.get("detail_crawl_time", "")

                        logger.info(f"[OK] 详细页爬取成功: {len(comments)} 条评论")
                    else:
                        logger.warning(f"[WARN] 详细页爬取失败: {scenic_data['name']}")
                        # 设置默认值
                        scenic_data["introduction"] = ""
                        scenic_data["opening_hours"] = ""
                        scenic_data["traffic_info"] = ""
                        scenic_data["tips"] = ""
                        scenic_data["contact_info"] = ""
                        scenic_data["comments_json"] = "[]"
                        scenic_data["comments_count"] = 0
                        scenic_data["detail_crawl_time"] = ""

                except Exception as e:
                    logger.error(f"详细页爬取异常 {scenic_data['name']}: {e}")
                    # 设置默认值
                    scenic_data["introduction"] = ""
                    scenic_data["opening_hours"] = ""
                    scenic_data["traffic_info"] = ""
                    scenic_data["tips"] = ""
                    scenic_data["contact_info"] = ""
                    scenic_data["comments_json"] = "[]"
                    scenic_data["comments_count"] = 0
                    scenic_data["detail_crawl_time"] = ""
            else:
                # 未启用详细页爬取，设置默认值
                scenic_data["introduction"] = ""
                scenic_data["opening_hours"] = ""
                scenic_data["traffic_info"] = ""
                scenic_data["tips"] = ""
                scenic_data["contact_info"] = ""
                scenic_data["comments_json"] = "[]"
                scenic_data["comments_count"] = 0
                scenic_data["detail_crawl_time"] = ""

            # 评分和评论（基础数据）
            scenic_data["rating"] = item.get("rating", 0.0)
            scenic_data["review_count"] = item.get("review_count", 0)

            # 价格信息
            scenic_data["price"] = item.get("price", 0.0)
            scenic_data["market_price"] = item.get("market_price", 0.0)
            scenic_data["price_type"] = item.get("price_type", "")
            scenic_data["price_type_desc"] = item.get("price_type_desc", "")
            scenic_data["is_free"] = item.get("is_free", False)

            # 位置信息
            scenic_data["area"] = item.get("area", "")
            scenic_data["level"] = item.get("level", "")
            scenic_data["latitude"] = item.get("latitude")
            scenic_data["longitude"] = item.get("longitude")

            # 标签和特色
            tags = item.get("tags", [])
            scenic_data["tags"] = ", ".join(tags) if tags else ""
            scenic_data["short_features"] = ", ".join(item.get("short_features", []))

            # 图片
            scenic_data["cover_image"] = item.get("cover_image", "")

            logger.info(f"[OK] 已爬取: {scenic_data['name']} ({city_name})")
            return scenic_data

        except Exception as e:
            logger.error(f"处理景点失败 {item.get('name', '未知')}: {e}")
            return None

    def run(self, cities_to_scrape: List[str] = None, output_file: str = "ctrip_scenic_all.csv") -> List[Dict]:
        """
        运行爬虫

        Args:
            cities_to_scrape: 要爬取的城市名称列表，如果为None则爬取所有城市
            output_file: 输出CSV文件名

        Returns:
            所有爬取的数据
        """
        all_data = []

        if cities_to_scrape:
            # 只爬取指定的城市
            target_cities = [c for c in self.cities if c["name"] in cities_to_scrape]
        else:
            # 爬取所有城市
            target_cities = self.cities

        logger.info(f"开始爬取 {len(target_cities)} 个城市的景点数据")

        for city_info in target_cities:
            city_data = self.scrape_city(city_info)
            all_data.extend(city_data)

            # 城市间延迟
            city_delay = self.base_delay * 5 + random.uniform(5, 10)
            logger.info(f"等待 {city_delay:.1f} 秒后处理下一个城市...")
            time.sleep(city_delay)

        # 保存数据
        if all_data:
            save_ctrip_scenic_data_to_csv(all_data, output_file)
            logger.info(f"数据已保存到 {output_file}，共 {len(all_data)} 条记录")
        else:
            logger.warning("没有爬取到任何数据")

        return all_data


def main():
    """主函数"""
    import argparse

    parser = argparse.ArgumentParser(description="携程景点数据爬虫")
    parser.add_argument("--cities", nargs="+", help="要爬取的城市列表（空格分隔）")
    parser.add_argument("--output", default="../ctrip_scenic_all.csv", help="输出CSV文件名")
    parser.add_argument("--pages", type=int, default=3, help="每城市最大爬取页数")
    parser.add_argument("--delay", type=float, default=3.0, help="基础延迟时间（秒）")
    parser.add_argument("--page-size", type=int, default=20, help="每页数量")
    parser.add_argument("--detail", action="store_true", help="启用详细页爬取（获取介绍和评论）")
    parser.add_argument("--test", action="store_true", help="测试模式，只爬取上海前2页")

    args = parser.parse_args()

    if args.test:
        # 测试模式
        scraper = CtripScenicScraper(
            base_delay=1.0,
            max_pages=2,
            page_size=10,
            enable_detail_crawl=args.detail
        )
        scraper.cities = [{"district_id": 2, "name": "上海", "province": "上海"}]
        scraper.run(output_file="ctrip_scenic_test.csv")
    else:
        # 正常模式
        scraper = CtripScenicScraper(
            base_delay=args.delay,
            max_pages=args.pages,
            page_size=args.page_size,
            enable_detail_crawl=args.detail
        )
        scraper.run(cities_to_scrape=args.cities, output_file=args.output)

#运行 python main_scraper.py --cities 上海 --pages 1 --page-size 10 --output 测试.csv
if __name__ == "__main__":
    main()
