#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""携程详细页HTML解析器模块

基于用户发现的HTML结构：
<div class="detailModuleRef">
  <div class="detailModule normalModule">
    <div class="moduleTitle">介绍</div>
    <div class="moduleContent">
      <div class="LimitHeightText">
        <div><p>...</p></div>
      </div>
    </div>
    <div class="moduleTitle">开放时间</div>
    <div class="moduleContent">...</div>
  </div>
</div>
"""

import re
import json
from typing import Dict, List, Optional
from bs4 import BeautifulSoup


def clean_text(text: str) -> str:
    """清理文本，移除多余空格和换行，处理编码问题"""
    if not text:
        return ""

    # 替换多个空白字符为单个空格
    cleaned = re.sub(r'\s+', ' ', text.strip())
    return cleaned


def safe_get_text(element, default: str = "") -> str:
    """安全获取元素文本"""
    if not element:
        return default
    try:
        text = element.get_text(strip=True)
        return clean_text(text)
    except:
        return default


def extract_introduction(html_content: str) -> str:
    """从HTML中提取景点介绍"""
    try:
        soup = BeautifulSoup(html_content, 'html.parser')

        # 方法1: 使用用户发现的class结构
        detail_module_ref = soup.find('div', class_='detailModuleRef')
        if detail_module_ref:
            # 查找包含"介绍"的moduleTitle
            intro_title = detail_module_ref.find('div', class_='moduleTitle', string=re.compile('介绍'))
            if intro_title:
                intro_content = intro_title.find_next('div', class_='moduleContent')
                if intro_content:
                    # 查找LimitHeightText
                    limit_height = intro_content.find('div', class_='LimitHeightText')
                    if limit_height:
                        return safe_get_text(limit_height)
                    return safe_get_text(intro_content)

        # 方法2: 备用方法 - 搜索所有包含"介绍"的文本
        intro_elements = soup.find_all(string=re.compile('介绍'))
        for elem in intro_elements:
            parent = elem.parent
            if parent.name == 'div' and 'moduleTitle' in parent.get('class', []):
                content = parent.find_next('div', class_='moduleContent')
                if content:
                    return safe_get_text(content)

        # 方法3: 查找最长的文本块（通常是介绍）
        all_p_tags = soup.find_all('p')
        longest_text = ""
        for p in all_p_tags:
            text = safe_get_text(p)
            if len(text) > len(longest_text) and len(text) > 100:
                longest_text = text

        if longest_text:
            return longest_text

        # 方法4: 查找包含"外滩位于"等模式的开头
        patterns = [
            r'位于.*?。',
            r'是.*?景点',
            r'主要特色.*?。',
        ]

        all_text = soup.get_text()
        for pattern in patterns:
            match = re.search(pattern, all_text)
            if match:
                return clean_text(match.group(0))

        return ""

    except Exception as e:
        print(f"[ERROR] 提取介绍失败: {e}")
        return ""


def extract_opening_hours(html_content: str) -> str:
    """提取开放时间"""
    try:
        soup = BeautifulSoup(html_content, 'html.parser')

        # 查找"开放时间"模块
        opening_title = soup.find('div', class_='moduleTitle', string=re.compile('开放时间'))
        if opening_title:
            content = opening_title.find_next('div', class_='moduleContent')
            if content:
                return safe_get_text(content)

        # 备用方法
        opening_patterns = [
            r'开放时间[：:]\s*([^\n]+)',
            r'营业时间[：:]\s*([^\n]+)',
            r'开园时间[：:]\s*([^\n]+)',
        ]

        all_text = soup.get_text()
        for pattern in opening_patterns:
            match = re.search(pattern, all_text)
            if match:
                return clean_text(match.group(1))

        return ""

    except Exception as e:
        print(f"[ERROR] 提取开放时间失败: {e}")
        return ""


def extract_traffic_info(html_content: str) -> str:
    """提取交通信息"""
    try:
        soup = BeautifulSoup(html_content, 'html.parser')

        # 查找"交通"模块
        traffic_title = soup.find('div', class_='moduleTitle', string=re.compile('交通'))
        if traffic_title:
            content = traffic_title.find_next('div', class_='moduleContent')
            if content:
                return safe_get_text(content)

        # 备用方法
        traffic_patterns = [
            r'交通[：:]\s*([^\n]+)',
            r'乘车路线[：:]\s*([^\n]+)',
            r'如何到达[：:]\s*([^\n]+)',
        ]

        all_text = soup.get_text()
        for pattern in traffic_patterns:
            match = re.search(pattern, all_text)
            if match:
                return clean_text(match.group(1))

        return ""

    except Exception as e:
        print(f"[ERROR] 提取交通信息失败: {e}")
        return ""


def extract_tips(html_content: str) -> str:
    """提取贴士/提示信息"""
    try:
        soup = BeautifulSoup(html_content, 'html.parser')

        # 查找"贴士"模块
        tips_title = soup.find('div', class_='moduleTitle', string=re.compile('贴士'))
        if tips_title:
            content = tips_title.find_next('div', class_='moduleContent')
            if content:
                return safe_get_text(content)

        return ""

    except Exception as e:
        print(f"[ERROR] 提取贴士失败: {e}")
        return ""


def extract_contact_info(html_content: str) -> str:
    """提取联系方式"""
    try:
        soup = BeautifulSoup(html_content, 'html.parser')

        # 查找"联系方式"或"电话"模块
        contact_patterns = ['联系方式', '电话', '联系电话', '咨询电话']

        for pattern in contact_patterns:
            contact_title = soup.find('div', class_='moduleTitle', string=re.compile(pattern))
            if contact_title:
                content = contact_title.find_next('div', class_='moduleContent')
                if content:
                    return safe_get_text(content)

        # 查找电话号码
        phone_pattern = r'(?:电话|Tel|tel)[：:]\s*([0-9\-\(\)\s]+)'
        all_text = soup.get_text()
        match = re.search(phone_pattern, all_text)
        if match:
            return clean_text(match.group(1))

        return ""

    except Exception as e:
        print(f"[ERROR] 提取联系方式失败: {e}")
        return ""


def parse_detail_html(html_content: str) -> Dict[str, str]:
    """解析详细页HTML，提取所有信息"""
    result = {
        "introduction": "",
        "opening_hours": "",
        "traffic_info": "",
        "tips": "",
        "contact_info": "",
        "parse_status": "success"
    }

    try:
        if not html_content or len(html_content) < 100:
            result["parse_status"] = "empty_html"
            return result

        result["introduction"] = extract_introduction(html_content)
        result["opening_hours"] = extract_opening_hours(html_content)
        result["traffic_info"] = extract_traffic_info(html_content)
        result["tips"] = extract_tips(html_content)
        result["contact_info"] = extract_contact_info(html_content)

        # 检查是否提取到有效内容
        if not any(result.values()):
            result["parse_status"] = "no_content_found"

        return result

    except Exception as e:
        print(f"[ERROR] 解析详细页HTML失败: {e}")
        result["parse_status"] = f"error: {str(e)}"
        return result


if __name__ == "__main__":
    """测试代码"""
    import requests

    # 测试URL
    test_url = "https://you.ctrip.com/sight/shanghai2/736.html?scene=online"

    print("测试详细页HTML解析器")
    print("=" * 60)

    try:
        response = requests.get(test_url, timeout=10)
        if response.status_code == 200:
            html = response.text

            result = parse_detail_html(html)

            print(f"解析状态: {result['parse_status']}")
            print(f"介绍长度: {len(result['introduction'])} 字符")
            print(f"开放时间: {result['opening_hours']}")
            print(f"交通信息: {result['traffic_info'][:100]}...")
            print(f"贴士: {result['tips'][:100]}...")
            print(f"联系方式: {result['contact_info']}")

            if result['introduction']:
                print(f"\n介绍预览: {result['introduction'][:200]}...")
        else:
            print(f"[ERROR] HTTP请求失败: {response.status_code}")

    except Exception as e:
        print(f"[ERROR] 测试失败: {e}")