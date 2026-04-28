#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""携程评论API下载器模块

基于用户发现的API端点：
URL: https://m.ctrip.com/restapi/soa2/13444/json/getCommentCollapseList
Method: POST
Content-Type: application/json

请求体结构：
{
    "arg": {
        "channelType": 2,
        "collapseType": 0,
        "commentTagId": 0,
        "pageIndex": 1,
        "pageSize": 10,
        "poiId": 75611,
        "sourceType": 1,
        "sortType": 3,
        "starType": 0
    },
    "head": {
        "cid": "09031046316022902694",
        "ctok": "",
        "cver": "1.0",
        "lang": "01",
        "sid": "8888",
        "syscode": "09",
        "auth": "",
        "xsid": "",
        "extension": []
    }
}
"""

import json
import time
import random
import re
from typing import List, Dict, Optional
import requests


def clean_comment_text(text: str) -> str:
    """清理评论文本，处理Emoji和特殊字符"""
    if not text:
        return ""

    # 移除Emoji和非ASCII字符（但保留中文等）
    # 只保留ASCII字符、中文、标点等
    cleaned = re.sub(r'[^\u4e00-\u9fa5\u3000-\u303f\uff00-\uffef\u0020-\u007e\u00a0-\u00ff\u2013-\u2014\u2018-\u201a\u201c-\u201e\u2026]', '', text)

    # 替换多个空白字符为单个空格
    cleaned = re.sub(r'\s+', ' ', cleaned.strip())

    # 移除HTML标签
    cleaned = re.sub(r'<[^>]+>', '', cleaned)

    return cleaned


def generate_request_params(poi_id: int, max_comments: int = 5) -> tuple:
    """生成动态请求参数"""
    timestamp = int(time.time() * 1000)
    random_suffix = random.randint(1000, 9999)
    guid = f"0903{timestamp}{random_suffix}"

    # 请求参数
    params = {
        "_fxpcqlniredt": guid,
        "x-traceID": f"{guid}-{timestamp}-{random.randint(1000000, 9999999)}"
    }

    # 请求体
    data = {
        "arg": {
            "channelType": 2,
            "collapseType": 0,
            "commentTagId": 0,
            "pageIndex": 1,
            "pageSize": max_comments,
            "poiId": poi_id,
            "sourceType": 1,
            "sortType": 3,  # 按热度排序
            "starType": 0
        },
        "head": {
            "cid": guid,
            "ctok": "",
            "cver": "1.0",
            "lang": "01",
            "sid": "8888",
            "syscode": "09",
            "auth": "",
            "xsid": "",
            "extension": []
        }
    }

    # 请求头
    headers = {
        "accept": "*/*",
        "accept-language": "zh-CN,zh;q=0.9,en;q=0.8",
        "content-type": "application/json",
        "origin": "https://you.ctrip.com",
        "referer": "https://you.ctrip.com/",
        "user-agent": f"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/{random.randint(120, 130)}.0.0.0 Safari/537.36",
        "x-ctx-ubt-pageid": str(random.randint(290000, 291000)),
        "x-ctx-ubt-pvid": str(random.randint(1, 10)),
        "x-ctx-ubt-sid": "1",
        "x-ctx-ubt-vid": f"{timestamp}.{random.randint(1000, 9999)}",
        "x-ctx-wclient-req": f"{random.randint(1000000000000000, 9999999999999999):x}"
    }

    # Cookie（简化版）
    cookies = {
        "GUID": guid,
        "_RGUID": f"{random.randint(10000000, 99999999):x}-{random.randint(1000, 9999)}-{random.randint(1000, 9999)}-{random.randint(1000, 9999)}-{random.randint(100000000000, 999999999999):x}"
    }

    return params, data, headers, cookies


def parse_comment_response(response_data: Dict) -> List[Dict]:
    """解析评论API响应"""
    comments = []

    try:
        result = response_data.get("result", {})
        comment_list = result.get("items", [])

        for comment in comment_list:
            try:
                user_info = comment.get("user", {})
                content = comment.get("content", "")

                # 清理评论内容
                cleaned_content = clean_comment_text(content)

                # 解析时间戳
                publish_time_raw = comment.get("publishTime", "")
                publish_time = parse_ctrip_timestamp(publish_time_raw)

                comment_data = {
                    "user_name": user_info.get("nickName", "匿名用户"),
                    "user_avatar": user_info.get("avatar", ""),
                    "rating": comment.get("score", 0),
                    "content": cleaned_content,
                    "publish_time": publish_time,
                    "publish_time_raw": publish_time_raw,
                    "like_count": comment.get("likeCount", 0),
                    "comment_id": comment.get("commentId", ""),
                    "useful_count": comment.get("usefulCount", 0),
                    "reply_count": comment.get("replyCount", 0)
                }

                # 只添加有内容的评论
                if cleaned_content and len(cleaned_content.strip()) > 5:
                    comments.append(comment_data)

            except Exception as e:
                print(f"[WARN] 解析单条评论失败: {e}")
                continue

    except Exception as e:
        print(f"[ERROR] 解析评论响应失败: {e}")

    return comments


def parse_ctrip_timestamp(timestamp_str: str) -> str:
    """解析携程时间戳格式：/Date(1731205735000+0800)/"""
    if not timestamp_str or not timestamp_str.startswith("/Date("):
        return timestamp_str

    try:
        # 提取毫秒时间戳
        match = re.search(r'/Date\((\d+)([+-]\d+)\)/', timestamp_str)
        if match:
            milliseconds = int(match.group(1))
            # 转换为本地时间
            local_time = time.localtime(milliseconds / 1000)
            return time.strftime("%Y-%m-%d %H:%M:%S", local_time)
        else:
            return timestamp_str
    except:
        return timestamp_str


def fetch_comments(poi_id: int, max_comments: int = 5, max_retries: int = 3) -> List[Dict]:
    """获取景点评论

    Args:
        poi_id: 景点ID
        max_comments: 最大评论数量
        max_retries: 最大重试次数

    Returns:
        评论数据列表
    """
    url = "https://m.ctrip.com/restapi/soa2/13444/json/getCommentCollapseList"

    for attempt in range(max_retries):
        try:
            # 生成动态参数
            params, data, headers, cookies = generate_request_params(poi_id, max_comments)

            # 添加随机延迟，避免请求过快
            if attempt > 0:
                delay = 2 ** attempt + random.uniform(0.5, 1.5)
                print(f"[INFO] 第{attempt + 1}次重试，等待{delay:.1f}秒...")
                time.sleep(delay)

            print(f"[INFO] 获取评论 (POI_ID: {poi_id}, 尝试 {attempt + 1}/{max_retries})")

            response = requests.post(
                url,
                headers=headers,
                cookies=cookies,
                params=params,
                data=json.dumps(data, separators=(',', ':')),
                timeout=15
            )

            if response.status_code != 200:
                print(f"[ERROR] API请求失败: {response.status_code}")
                if attempt < max_retries - 1:
                    continue
                else:
                    return []

            # 解析响应
            result = response.json()

            # 检查API返回状态
            if "result" not in result:
                print(f"[ERROR] API响应格式异常: {list(result.keys())}")
                if attempt < max_retries - 1:
                    continue
                else:
                    return []

            # 解析评论
            comments = parse_comment_response(result)

            if comments:
                print(f"[OK] 成功获取 {len(comments)} 条评论")
                return comments[:max_comments]  # 确保不超过最大数量
            else:
                print(f"[WARN] 未获取到有效评论")
                return []

        except json.JSONDecodeError as e:
            print(f"[ERROR] JSON解析失败: {e}")
            if attempt < max_retries - 1:
                continue
            else:
                return []
        except requests.exceptions.Timeout:
            print(f"[ERROR] 请求超时")
            if attempt < max_retries - 1:
                continue
            else:
                return []
        except requests.exceptions.ConnectionError:
            print(f"[ERROR] 连接错误")
            if attempt < max_retries - 1:
                continue
            else:
                return []
        except Exception as e:
            print(f"[ERROR] 获取评论异常: {e}")
            if attempt < max_retries - 1:
                continue
            else:
                return []

    return []


def fetch_comments_summary(poi_id: int) -> Dict:
    """获取评论摘要信息（评分分布、总评论数等）"""
    try:
        params, data, headers, cookies = generate_request_params(poi_id, max_comments=1)

        url = "https://m.ctrip.com/restapi/soa2/13444/json/getCommentCollapseList"

        response = requests.post(
            url,
            headers=headers,
            cookies=cookies,
            params=params,
            data=json.dumps(data, separators=(',', ':')),
            timeout=10
        )

        if response.status_code == 200:
            result = response.json().get("result", {})
            return {
                "total_count": result.get("totalCount", 0),
                "average_score": result.get("averageScore", 0.0),
                "score_distribution": result.get("scoreDistribution", {}),
                "comment_tags": result.get("commentTags", [])
            }
        else:
            return {}

    except Exception as e:
        print(f"[ERROR] 获取评论摘要失败: {e}")
        return {}


if __name__ == "__main__":
    """测试代码"""
    print("测试评论API下载器")
    print("=" * 60)

    # 测试POI_ID（外滩）
    test_poi_id = 75611

    # 获取评论
    comments = fetch_comments(test_poi_id, max_comments=3)

    if comments:
        print(f"\n成功获取 {len(comments)} 条评论:")
        for i, comment in enumerate(comments, 1):
            print(f"\n评论{i}:")
            print(f"  用户: {comment['user_name']}")
            print(f"  评分: {comment['rating']}分")
            print(f"  时间: {comment['publish_time']}")
            print(f"  点赞: {comment['like_count']}")
            print(f"  内容: {comment['content'][:100]}...")
    else:
        print("\n未获取到评论")

    # 获取评论摘要
    print("\n获取评论摘要...")
    summary = fetch_comments_summary(test_poi_id)
    if summary:
        print(f"总评论数: {summary.get('total_count', 0)}")
        print(f"平均评分: {summary.get('average_score', 0.0)}")
    else:
        print("未获取到评论摘要")