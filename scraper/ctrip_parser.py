#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""携程API解析器模块"""

import json
from typing import List, Dict, Optional, Any


def parse_ctrip_attraction_list(json_response: str) -> List[Dict[str, Any]]:
    """
    解析携程景点列表API响应

    Args:
        json_response: API返回的JSON字符串

    Returns:
        景点数据列表
    """
    try:
        data = json.loads(json_response)

        # 检查响应状态
        if data.get("result") != 0:
            print(f"API返回错误: {data.get('result')}")
            return []

        attraction_list = data.get("attractionList", [])
        if not attraction_list:
            print("没有找到景点数据")
            return []

        parsed_items = []

        for item in attraction_list:
            if item.get("showType") != 1:
                continue  # 跳过非标准展示类型的项目

            card = item.get("card", {})
            if not card:
                continue

            # 提取基本信息
            parsed_item = {
                "poi_id": card.get("poiId"),
                "name": card.get("poiName", ""),
                "city": card.get("districtName", ""),
                "district_id": card.get("districtId"),
                "rating": card.get("commentScore", 0.0),
                "review_count": card.get("commentCount", 0),
                "price": card.get("price", 0.0),
                "market_price": card.get("marketPrice", 0.0),
                "price_type": card.get("priceType", ""),
                "price_type_desc": card.get("priceTypeDesc", ""),
                "detail_url": card.get("detailUrl", ""),
                "area": card.get("zoneName", ""),
                "level": card.get("sightLevelStr", ""),
                "is_free": card.get("isFree", False),
                "latitude": None,
                "longitude": None,
                "tags": [],
                "short_features": card.get("shortFeatures", []),
                "cover_image": card.get("coverImageUrl", ""),
            }

            # 处理坐标
            coordinate = card.get("coordinate", {})
            if coordinate:
                parsed_item["latitude"] = coordinate.get("latitude")
                parsed_item["longitude"] = coordinate.get("longitude")

            # 处理标签
            tags = card.get("tagNameList", [])
            if tags:
                parsed_item["tags"] = tags

            # 处理其他标签
            other_tags = card.get("otherTagList", [])
            if other_tags:
                other_tag_names = [tag.get("name", "") for tag in other_tags if tag.get("name")]
                parsed_item["tags"].extend(other_tag_names)

            # 去除重复标签
            if parsed_item["tags"]:
                parsed_item["tags"] = list(dict.fromkeys(parsed_item["tags"]))

            parsed_items.append(parsed_item)

        print(f"成功解析 {len(parsed_items)} 个景点")
        return parsed_items

    except json.JSONDecodeError as e:
        print(f"JSON解析失败: {e}")
        return []
    except Exception as e:
        print(f"解析携程API响应失败: {e}")
        return []


def parse_ctrip_attraction_detail(json_response: str) -> Dict[str, Any]:
    """
    解析携程景点详情API响应
    （如果需要详情API的话）

    Args:
        json_response: 详情API返回的JSON字符串

    Returns:
        景点详情数据
    """
    # 目前列表API已经包含足够信息，详情API暂不实现
    return {}


if __name__ == "__main__":
    # 测试代码
    import os
    test_file = os.path.join(os.path.dirname(__file__), "..", "test_ctrip_response.json")
    if os.path.exists(test_file):
        with open(test_file, "r", encoding="utf-8") as f:
            test_json = f.read()
            results = parse_ctrip_attraction_list(test_json)
            print(f"解析结果数量: {len(results)}")
            if results:
                print("第一个景点:")
                for key, value in results[0].items():
                    print(f"  {key}: {value}")
    else:
        print("测试文件不存在，请先保存API响应到 test_ctrip_response.json")