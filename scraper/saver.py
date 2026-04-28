#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""数据保存器模块"""

import csv
import json
from typing import List, Dict


def save_to_csv(data: List[Dict], filepath: str, fieldnames: List[str] = None) -> bool:
    """
    将数据保存到CSV文件

    Args:
        data: 数据列表，每个元素是一个字典
        filepath: 保存的文件路径
        fieldnames: CSV列名，如果为None则从数据中提取

    Returns:
        成功保存返回True，失败返回False
    """
    if not data:
        print("警告：没有数据可保存")
        return False

    try:
        # 如果未指定列名，从第一条数据中提取
        if fieldnames is None:
            fieldnames = list(data[0].keys())

        # 确保文本字段中的换行符被替换
        for item in data:
            # 处理可能包含换行符的文本字段
            text_fields = ["hot_comment", "introduction", "opening_hours",
                          "traffic_info", "tips", "contact_info"]
            for field in text_fields:
                if field in item and item[field]:
                    item[field] = str(item[field]).replace("\n", " ").replace("\r", " ")

        with open(filepath, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(data)

        print(f"数据已保存到 {filepath}，共 {len(data)} 条记录")
        return True

    except Exception as e:
        print(f"保存CSV文件失败 {filepath}: {e}")
        return False


def save_scenic_data_to_csv(scenic_data: List[Dict], filepath: str = "qunar_scenic.csv") -> bool:
    """
    保存景点数据到CSV文件（去哪儿网专用函数）

    Args:
        scenic_data: 景点数据列表
        filepath: 保存的文件路径

    Returns:
        成功保存返回True，失败返回False
    """
    if not scenic_data:
        print("警告：没有景点数据可保存")
        return False

    # 动态获取所有字段名（从所有数据项中收集）
    all_fieldnames = set()
    for item in scenic_data:
        all_fieldnames.update(item.keys())

    # 定义字段顺序（常用字段在前）
    preferred_order = [
        "rank", "name", "city", "province", "rating", "review_count",
        "hot_comment", "location", "price", "open_time",
        "category", "description", "detail_url", "crawl_time"
    ]

    # 按照偏好顺序排序字段名
    fieldnames = []
    for field in preferred_order:
        if field in all_fieldnames:
            fieldnames.append(field)
            all_fieldnames.remove(field)

    # 添加剩余字段
    fieldnames.extend(sorted(all_fieldnames))

    return save_to_csv(scenic_data, filepath, fieldnames)


def save_ctrip_scenic_data_to_csv(scenic_data: List[Dict], filepath: str = "ctrip_scenic.csv") -> bool:
    """
    保存携程景点数据到CSV文件

    Args:
        scenic_data: 景点数据列表
        filepath: 保存的文件路径

    Returns:
        成功保存返回True，失败返回False
    """
    if not scenic_data:
        print("警告：没有携程景点数据可保存")
        return False

    # 动态获取所有字段名（从所有数据项中收集）
    all_fieldnames = set()
    for item in scenic_data:
        all_fieldnames.update(item.keys())

    # 定义字段顺序（携程数据常用字段在前）
    preferred_order = [
        "name", "city", "province",
        # 详细页信息
        "introduction", "opening_hours", "traffic_info", "tips", "contact_info",
        "comments_json", "comments_count", "detail_crawl_time",
        # 评分评论
        "rating", "review_count",
        # 价格信息
        "price", "market_price", "price_type", "price_type_desc", "is_free",
        # 位置信息
        "area", "level", "detail_url", "poi_id", "district_id",
        "latitude", "longitude", "cover_image",
        # 其他信息
        "short_features", "tags", "crawl_time"
    ]

    # 按照偏好顺序排序字段名
    fieldnames = []
    for field in preferred_order:
        if field in all_fieldnames:
            fieldnames.append(field)
            all_fieldnames.remove(field)

    # 添加剩余字段
    fieldnames.extend(sorted(all_fieldnames))

    return save_to_csv(scenic_data, filepath, fieldnames)


def save_ctrip_detail_data_to_csv(detail_data: List[Dict], filepath: str = "ctrip_detail.csv") -> bool:
    """
    保存携程详细页数据到CSV文件

    Args:
        detail_data: 详细页数据列表
        filepath: 保存的文件路径

    Returns:
        成功保存返回True，失败返回False
    """
    if not detail_data:
        print("警告：没有详细页数据可保存")
        return False

    # 处理评论字段：将列表转换为JSON字符串
    processed_data = []
    for item in detail_data:
        processed_item = item.copy()

        # 将评论列表转换为JSON字符串
        if "comments" in processed_item and isinstance(processed_item["comments"], list):
            processed_item["comments_json"] = json.dumps(processed_item["comments"], ensure_ascii=False)
            # 移除原始的comments字段，避免CSV格式问题
            del processed_item["comments"]

        # 确保文本字段中没有换行符
        text_fields = ["introduction", "opening_hours", "traffic_info", "tips", "contact_info"]
        for field in text_fields:
            if field in processed_item and processed_item[field]:
                processed_item[field] = processed_item[field].replace("\n", " ").replace("\r", " ")

        processed_data.append(processed_item)

    # 动态获取所有字段名
    all_fieldnames = set()
    for item in processed_data:
        all_fieldnames.update(item.keys())

    # 定义字段顺序（详细页数据常用字段在前）
    preferred_order = [
        "poi_id", "name", "city", "detail_url", "introduction",
        "opening_hours", "traffic_info", "tips", "contact_info",
        "comments_count", "comments_json", "html_parse_status",
        "detail_crawl_time"
    ]

    # 按照偏好顺序排序字段名
    fieldnames = []
    for field in preferred_order:
        if field in all_fieldnames:
            fieldnames.append(field)
            all_fieldnames.remove(field)

    # 添加剩余字段
    fieldnames.extend(sorted(all_fieldnames))

    return save_to_csv(processed_data, filepath, fieldnames)