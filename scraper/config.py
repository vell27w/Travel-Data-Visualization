#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""爬虫配置模块"""

import json
import os
from typing import Dict, Any


class ScraperConfig:
    """爬虫配置类"""

    def __init__(self, config_file: str = None):
        """
        初始化配置

        Args:
            config_file: 配置文件路径，如果为None则使用默认配置
        """
        self.config_file = config_file
        self.config = self._load_config()

    def _load_config(self) -> Dict[str, Any]:
        """加载配置"""
        default_config = {
            # 请求配置
            "request": {
                "timeout": 10,
                "max_retries": 3,
                "retry_delay": 2.0,
                "base_delay": 3.0,
                "random_delay_range": (1, 5),
                "user_agents": [
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/92.0.4515.107 Safari/537.36",
                    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:89.0) Gecko/20100101 Firefox/89.0",
                    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/14.1.1 Safari/605.1.15",
                ],
                "headers": {
                    "Referer": "https://travel.qunar.com/",
                    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
                    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
                    "Accept-Encoding": "gzip, deflate, br",
                    "Connection": "keep-alive",
                    "Upgrade-Insecure-Requests": "1",
                }
            },
            # 爬取配置
            "scraping": {
                "max_pages_per_city": 10,
                "max_items_per_page": 30,
                "city_delay_multiplier": 5,
                "page_delay_multiplier": 2,
                "item_delay_multiplier": 1,
            },
            # 城市配置
            "cities": [
                {"id": "22-chengdu-300085", "name": "成都", "province": "四川"},
                {"id": "1-beijing-300010", "name": "北京", "province": "北京"},
                {"id": "2-shanghai-300020", "name": "上海", "province": "上海"},
                {"id": "20-guangzhou-300055", "name": "广州", "province": "广东"},
                {"id": "30-shenzhen-300080", "name": "深圳", "province": "广东"},
                {"id": "25-hangzhou-300060", "name": "杭州", "province": "浙江"},
                {"id": "26-suzhou-300061", "name": "苏州", "province": "江苏"},
                {"id": "36-nanjing-300075", "name": "南京", "province": "江苏"},
                {"id": "17-xian-300040", "name": "西安", "province": "陕西"},
                {"id": "35-chongqing-300073", "name": "重庆", "province": "重庆"},
            ],
            # 数据库配置
            "database": {
                "host": "localhost",
                "port": 3306,
                "user": "root",
                "password": "",
                "database": "travel_analysis",
                "charset": "utf8mb4"
            },
            # 输出配置
            "output": {
                "csv_encoding": "utf-8-sig",
                "default_csv_file": "qunar_scenic_all.csv",
                "backup_count": 5,
                "log_level": "INFO",
            }
        }

        if self.config_file and os.path.exists(self.config_file):
            try:
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    user_config = json.load(f)
                    # 深度合并配置
                    self._deep_update(default_config, user_config)
            except Exception as e:
                print(f"加载配置文件失败 {self.config_file}: {e}，使用默认配置")

        return default_config

    def _deep_update(self, base: Dict, update: Dict) -> Dict:
        """深度更新字典"""
        for key, value in update.items():
            if key in base and isinstance(base[key], dict) and isinstance(value, dict):
                self._deep_update(base[key], value)
            else:
                base[key] = value
        return base

    def get(self, key: str, default: Any = None) -> Any:
        """获取配置值"""
        keys = key.split('.')
        value = self.config
        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default
        return value

    def save(self, filepath: str = None) -> bool:
        """保存配置到文件"""
        if filepath is None:
            filepath = self.config_file or "scraper_config.json"

        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(self.config, f, ensure_ascii=False, indent=2)
            return True
        except Exception as e:
            print(f"保存配置文件失败 {filepath}: {e}")
            return False


# 全局配置实例
_config_instance = None


def get_config(config_file: str = None) -> ScraperConfig:
    """获取配置实例（单例模式）"""
    global _config_instance
    if _config_instance is None:
        _config_instance = ScraperConfig(config_file)
    return _config_instance