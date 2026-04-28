#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""携程API下载器模块"""

import json
import time
import random
import logging
from typing import Optional, Dict, Any

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry


logger = logging.getLogger(__name__)


# 携程API配置（可以放在配置文件中）
CTRIP_API_URL = "https://m.ctrip.com/restapi/soa2/18109/json/getAttractionList"
CTRIP_DEFAULT_HEADERS = {
    "accept": "*/*",
    "accept-language": "zh-CN,zh;q=0.9,en-US;q=0.8,en;q=0.7,en-GB;q=0.6",
    "content-type": "application/json",
    "origin": "https://you.ctrip.com",
    "referer": "https://you.ctrip.com/",
    "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/145.0.0.0 Safari/537.36 Edg/145.0.0.0",
}


def create_ctrip_session() -> requests.Session:
    """
    创建携程API专用会话

    Returns:
        配置好的requests会话
    """
    session = requests.Session()

    # 设置重试策略
    retry_strategy = Retry(
        total=3,
        backoff_factor=2.0,
        status_forcelist=[429, 500, 502, 503, 504],
        allowed_methods=["POST"]
    )

    adapter = HTTPAdapter(max_retries=retry_strategy)
    session.mount("http://", adapter)
    session.mount("https://", adapter)

    return session


def get_ctrip_request_data(district_id: int, page: int = 1, page_size: int = 10) -> Dict[str, Any]:
    """
    生成携程API请求数据

    Args:
        district_id: 地区ID (1=北京, 2=上海等)
        page: 页码（从1开始）
        page_size: 每页数量

    Returns:
        请求数据字典
    """
    # 基础请求数据模板
    base_data = {
        "head": {
            "cid": "09031161316002179805",
            "ctok": "",
            "cver": "1.0",
            "lang": "01",
            "sid": "8888",
            "syscode": "999",
            "auth": "",
            "xsid": "",
            "extension": []
        },
        "scene": "online",
        "districtId": district_id,
        "index": page,  # 可能是页码
        "sortType": 1,
        "count": page_size,
        "filter": {
            "filterItems": []
        },
        "coordinate": {
            "latitude": 39.9042,  # 默认北京坐标，实际应根据城市调整
            "longitude": 116.4074,
            "coordinateType": "WGS84"
        },
        "returnModuleType": "product"
    }

    # 根据城市调整坐标（简化处理）
    city_coordinates = {
        1: {"latitude": 39.9042, "longitude": 116.4074},  # 北京
        2: {"latitude": 31.2304, "longitude": 121.4737},  # 上海
        22: {"latitude": 30.5728, "longitude": 104.0668},  # 成都
        20: {"latitude": 23.1291, "longitude": 113.2644},  # 广州
        30: {"latitude": 22.5431, "longitude": 114.0579},  # 深圳
    }

    if district_id in city_coordinates:
        base_data["coordinate"].update(city_coordinates[district_id])

    return base_data


def download_ctrip_attraction_list(
    district_id: int,
    page: int = 1,
    page_size: int = 10,
    cookies: Optional[Dict] = None,
    timeout: int = 10
) -> Optional[str]:
    """
    下载携程景点列表

    Args:
        district_id: 地区ID
        page: 页码
        page_size: 每页数量
        cookies: cookie字典，如果为None则使用配置或默认
        timeout: 超时时间

    Returns:
        JSON响应字符串，如果失败返回None
    """
    try:
        # 生成请求数据
        request_data = get_ctrip_request_data(district_id, page, page_size)

        # 准备请求参数
        params = {
            "_fxpcqlniredt": "09031161316002179805",
            "x-traceID": f"09031161316002179805-{int(time.time()*1000)}-{random.randint(1000000, 9999999)}"
        }

        # 准备headers
        headers = CTRIP_DEFAULT_HEADERS.copy()

        # 添加随机延迟
        delay = random.uniform(1.0, 3.0)
        time.sleep(delay)

        # 创建会话并发送请求
        session = create_ctrip_session()
        response = session.post(
            CTRIP_API_URL,
            headers=headers,
            cookies=cookies,
            params=params,
            json=request_data,
            timeout=timeout
        )

        response.raise_for_status()

        # 检查响应内容
        content = response.text
        if not content:
            logger.warning(f"空响应: district_id={district_id}, page={page}")
            return None

        # 检查是否为有效JSON
        try:
            json_data = json.loads(content)
            if json_data.get("result") != 0:
                logger.warning(f"API返回错误: {json_data.get('result')}")
                return None
        except json.JSONDecodeError:
            logger.warning(f"无效JSON响应: {content[:200]}...")
            return None

        logger.info(f"成功下载携程景点列表: district_id={district_id}, page={page}, size={len(content)}")
        return content

    except requests.exceptions.RequestException as e:
        logger.error(f"下载携程API失败 district_id={district_id}, page={page}: {e}")
        return None
    except Exception as e:
        logger.error(f"处理携程API失败: {e}")
        return None


def download_ctrip_with_retry(
    district_id: int,
    page: int = 1,
    page_size: int = 10,
    max_retries: int = 3,
    retry_delay: float = 2.0
) -> Optional[str]:
    """
    带重试的携程API下载

    Args:
        district_id: 地区ID
        page: 页码
        max_retries: 最大重试次数
        retry_delay: 重试延迟基础时间

    Returns:
        JSON响应字符串，如果所有重试都失败则返回None
    """
    for attempt in range(max_retries):
        if attempt > 0:
            logger.info(f"第 {attempt + 1} 次重试携程API: district_id={district_id}, page={page}")
            # 指数退避延迟
            backoff_delay = retry_delay * (2 ** (attempt - 1)) + random.uniform(0, 1)
            time.sleep(backoff_delay)

        content = download_ctrip_attraction_list(district_id, page, page_size)
        if content is not None:
            return content

    logger.error(f"携程API下载失败，已达到最大重试次数 {max_retries}: district_id={district_id}, page={page}")
    return None


if __name__ == "__main__":
    # 测试代码
    logging.basicConfig(level=logging.INFO)
    result = download_ctrip_with_retry(2, 1)  # 测试上海第一页
    if result:
        print(f"下载成功，响应长度: {len(result)}")
        # 简单解析测试
        try:
            data = json.loads(result)
            print(f"景点数量: {len(data.get('attractionList', []))}")
            print(f"地区名称: {data.get('districtName')}")
        except:
            print("解析测试失败")
    else:
        print("下载失败")