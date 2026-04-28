#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""携程详细页爬虫控制器

整合HTML解析和评论API，提供完整的详细页数据爬取功能。
"""

import time
import random
import logging
from datetime import datetime
from typing import Dict, Optional, List
import requests

from ctrip_detail_parser import parse_detail_html
from ctrip_comment_downloader import fetch_comments

# 配置日志
logger = logging.getLogger(__name__)


class CtripDetailCrawler:
    """携程详细页爬虫控制器"""

    def __init__(self, base_delay: float = 2.0, max_retries: int = 3):
        """
        初始化详细页爬虫

        Args:
            base_delay: 基础延迟时间（秒）
            max_retries: 最大重试次数
        """
        self.base_delay = base_delay
        self.max_retries = max_retries

        # 创建会话
        self.session = requests.Session()

        # 设置通用请求头
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
            "Accept-Encoding": "gzip, deflate, br",
            "Connection": "keep-alive",
            "Upgrade-Insecure-Requests": "1",
            "Sec-Fetch-Dest": "document",
            "Sec-Fetch-Mode": "navigate",
            "Sec-Fetch-Site": "none",
            "Sec-Fetch-User": "?1",
            "Cache-Control": "max-age=0",
        })

        # 状态统计
        self.stats = {
            "total_crawled": 0,
            "successful": 0,
            "failed": 0,
            "total_time": 0.0
        }

    def download_html(self, url: str, retry_count: int = 0) -> Optional[str]:
        """下载HTML页面，支持重试"""
        try:
            # 添加随机延迟
            if retry_count > 0:
                delay = self.base_delay * (2 ** retry_count) + random.uniform(0.5, 1.5)
                logger.info(f"第{retry_count + 1}次重试，等待{delay:.1f}秒...")
                time.sleep(delay)
            else:
                delay = self.base_delay + random.uniform(0.5, 1.5)
                time.sleep(delay)

            logger.info(f"下载HTML: {url}")

            response = self.session.get(url, timeout=15)

            if response.status_code == 200:
                logger.info(f"[OK] HTML下载成功: {response.status_code}")
                return response.text
            elif response.status_code == 403:
                logger.error(f"[ERROR] 访问被拒绝 (403)，可能被反爬虫")
                return None
            elif response.status_code == 404:
                logger.warning(f"[WARN] 页面不存在 (404)")
                return None
            elif response.status_code == 429:
                logger.warning(f"[WARN] 请求过多 (429)，等待后重试")
                if retry_count < self.max_retries - 1:
                    return self.download_html(url, retry_count + 1)
                else:
                    return None
            else:
                logger.warning(f"[WARN] HTTP错误: {response.status_code}")
                if retry_count < self.max_retries - 1:
                    return self.download_html(url, retry_count + 1)
                else:
                    return None

        except requests.exceptions.Timeout:
            logger.warning(f"[WARN] 请求超时")
            if retry_count < self.max_retries - 1:
                return self.download_html(url, retry_count + 1)
            else:
                return None
        except requests.exceptions.ConnectionError:
            logger.warning(f"[WARN] 连接错误")
            if retry_count < self.max_retries - 1:
                return self.download_html(url, retry_count + 1)
            else:
                return None
        except Exception as e:
            logger.error(f"[ERROR] 下载HTML异常: {e}")
            if retry_count < self.max_retries - 1:
                return self.download_html(url, retry_count + 1)
            else:
                return None

    def crawl_detail_page(self, detail_url: str, poi_id: int) -> Optional[Dict]:
        """爬取详细页数据

        Args:
            detail_url: 详细页URL
            poi_id: 景点ID

        Returns:
            详细页数据字典，包含介绍、评论等信息
        """
        start_time = time.time()
        logger.info(f"开始爬取详细页: {detail_url} (POI_ID: {poi_id})")

        try:
            # 1. 下载HTML页面
            html_content = self.download_html(detail_url)
            if not html_content:
                logger.error(f"[ERROR] 无法下载HTML页面")
                self.stats["failed"] += 1
                return None

            # 2. 解析HTML内容
            logger.info("解析HTML内容...")
            html_data = parse_detail_html(html_content)

            if html_data.get("parse_status") != "success":
                logger.warning(f"[WARN] HTML解析状态: {html_data.get('parse_status')}")

            # 3. 获取评论（添加额外延迟）
            time.sleep(self.base_delay + random.uniform(0.5, 1.5))
            logger.info("获取评论数据...")
            comments = fetch_comments(poi_id, max_comments=40)

            # 4. 整合数据
            detail_data = {
                "poi_id": poi_id,
                "detail_url": detail_url,
                "introduction": html_data.get("introduction", ""),
                "opening_hours": html_data.get("opening_hours", ""),
                "traffic_info": html_data.get("traffic_info", ""),
                "tips": html_data.get("tips", ""),
                "contact_info": html_data.get("contact_info", ""),
                "comments": comments,
                "comments_count": len(comments),
                "html_parse_status": html_data.get("parse_status", ""),
                "detail_crawl_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            }

            # 5. 记录统计信息
            elapsed_time = time.time() - start_time
            self.stats["total_crawled"] += 1
            self.stats["successful"] += 1
            self.stats["total_time"] += elapsed_time

            logger.info(f"[OK] 详细页爬取完成，耗时{elapsed_time:.1f}秒")
            logger.info(f"  介绍长度: {len(detail_data['introduction'])} 字符")
            logger.info(f"  评论数量: {len(comments)} 条")

            return detail_data

        except Exception as e:
            elapsed_time = time.time() - start_time
            logger.error(f"[ERROR] 爬取详细页失败: {e}")
            self.stats["total_crawled"] += 1
            self.stats["failed"] += 1
            self.stats["total_time"] += elapsed_time
            return None

    def crawl_multiple_pages(self, url_poi_pairs: List[tuple], max_concurrent: int = 1) -> List[Dict]:
        """批量爬取多个详细页

        Args:
            url_poi_pairs: (detail_url, poi_id) 对列表
            max_concurrent: 最大并发数（当前版本只支持顺序爬取）

        Returns:
            详细页数据列表
        """
        results = []

        logger.info(f"开始批量爬取 {len(url_poi_pairs)} 个详细页")

        for i, (detail_url, poi_id) in enumerate(url_poi_pairs, 1):
            logger.info(f"处理第 {i}/{len(url_poi_pairs)} 个景点...")

            # 爬取详细页
            detail_data = self.crawl_detail_page(detail_url, poi_id)

            if detail_data:
                results.append(detail_data)
            else:
                logger.warning(f"[WARN] 第 {i} 个景点爬取失败")

            # 添加城市间延迟（最后一个不延迟）
            if i < len(url_poi_pairs):
                city_delay = self.base_delay * 3 + random.uniform(2, 5)
                logger.info(f"等待 {city_delay:.1f} 秒后处理下一个景点...")
                time.sleep(city_delay)

        # 输出统计信息
        self.print_stats()

        return results

    def print_stats(self):
        """打印爬虫统计信息"""
        if self.stats["total_crawled"] == 0:
            return

        success_rate = (self.stats["successful"] / self.stats["total_crawled"]) * 100
        avg_time = self.stats["total_time"] / self.stats["total_crawled"] if self.stats["total_crawled"] > 0 else 0

        print("\n" + "=" * 60)
        print("详细页爬虫统计信息")
        print("=" * 60)
        print(f"总爬取数量: {self.stats['total_crawled']}")
        print(f"成功数量: {self.stats['successful']}")
        print(f"失败数量: {self.stats['failed']}")
        print(f"成功率: {success_rate:.1f}%")
        print(f"总耗时: {self.stats['total_time']:.1f}秒")
        print(f"平均耗时: {avg_time:.1f}秒/个")
        print("=" * 60)

    def reset_stats(self):
        """重置统计信息"""
        self.stats = {
            "total_crawled": 0,
            "successful": 0,
            "failed": 0,
            "total_time": 0.0
        }


if __name__ == "__main__":
    """测试代码"""
    import logging

    # 配置日志
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

    print("测试详细页爬虫控制器")
    print("=" * 60)

    # 创建爬虫实例
    crawler = CtripDetailCrawler(base_delay=1.0)

    # 测试数据（外滩）
    test_url = "https://you.ctrip.com/sight/shanghai2/736.html?scene=online"
    test_poi_id = 75611

    # 单个页面测试
    print(f"测试单个详细页爬取...")
    print(f"URL: {test_url}")
    print(f"POI_ID: {test_poi_id}")

    detail_data = crawler.crawl_detail_page(test_url, test_poi_id)

    if detail_data:
        print(f"\n[SUCCESS] 爬取成功!")
        print(f"介绍长度: {len(detail_data['introduction'])} 字符")
        print(f"开放时间: {detail_data['opening_hours']}")
        print(f"评论数量: {detail_data['comments_count']}")

        if detail_data['comments']:
            print(f"\n评论预览:")
            for i, comment in enumerate(detail_data['comments'][:2], 1):
                print(f"  评论{i}: {comment['user_name']} - {comment['rating']}分")
                print(f"    内容: {comment['content'][:80]}...")
    else:
        print(f"\n[ERROR] 爬取失败")

    # 打印统计信息
    crawler.print_stats()