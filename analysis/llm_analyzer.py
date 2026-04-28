#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
基于大模型的情感分析器
使用 Qwen（通义千问）API 进行情感分析和关键词提取
"""

import os
import sys
import json
import re
import asyncio
import aiohttp
import threading
from typing import List, Dict, Any, Optional
from pathlib import Path

# 添加项目根目录到路径
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from analysis.config import QWEN_CONFIG

# Qwen API 配置

# Prompt 模板（单条评论）
ANALYSIS_PROMPT = """你是一个专业的旅游景区评论分析师。请分析以下评论，返回JSON格式的分析结果。

要求：
1. 只返回JSON，不要其他内容
2. 情感得分0-1，0是极度负面，1是极度正面
3. 提取有情感意义的关键词，过滤地点词（如外滩、上海、西湖等）

评论：{}

返回格式：
{{
    "sentiment_score": 0.85,
    "category": "positive",
    "positive_keywords": ["水质清澈", "超级出片"],
    "negative_keywords": ["摆渡车排队久"],
    "aspect_scores": {{
        "scenery": 5,
        "service": 2,
        "price": 3,
        "transportation": 1
    }},
    "user_persona": "情侣游",
    "core_complaint": "交通问题描述",
    "highlight_quote": "代表性评论引用"
}}

注意：
- aspect_scores 评分1-5，如果评论未涉及某方面则不返回该字段
- user_persona 可选：情侣游/亲子游/老年游/独自游/团队游
- 只返回JSON！"""

# 批量分析 Prompt 模板（一次分析多条评论）
BATCH_ANALYSIS_PROMPT = """你是一个专业的旅游景区评论分析师。请分析以下多条评论，返回JSON格式的分析结果数组。

要求：
1. 只返回JSON数组，不要其他内容
2. 每条评论对应一个分析结果，按输入顺序返回
3. 情感得分0-1，0是极度负面，1是极度正面
4. 提取有情感意义的关键词，过滤地点词（如外滩、上海、西湖等）

评论列表：
{}

返回格式（JSON数组）：
[
    {{
        "sentiment_score": 0.85,
        "category": "positive",
        "positive_keywords": ["水质清澈", "超级出片"],
        "negative_keywords": ["摆渡车排队久"],
        "aspect_scores": {{"scenery": 5, "service": 2}},
        "user_persona": "情侣游",
        "core_complaint": "交通问题描述",
        "highlight_quote": "代表性评论引用"
    }},
    ...
]

注意：
- 必须返回与输入评论数量相同的JSON对象数组
- 按输入顺序返回结果
- 只返回JSON！"""


class QwenAnalyzer:
    """基于 Qwen（通义千问）的情感分析器"""

    def __init__(self, config: Dict = None):
        self.config = config or QWEN_CONFIG
        self.api_key = self.config.get("api_key")
        self.api_base = self.config.get("api_base")
        self.model = self.config.get("model", "qwen-plus")
        self.batch_size = self.config.get("batch_size", 10)

        self._lock = threading.Lock()
        self._session = None

        if not self.api_key or self.api_key == "your-qwen-api-key-here":
            raise ValueError("请设置环境变量 QWEN_API_KEY")

    def _get_session(self):
        """获取或创建 HTTP session"""
        if self._session is None:
            self._session = aiohttp.ClientSession(
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json"
                }
            )
        return self._session

    def analyze(self, text: str) -> Dict[str, Any]:
        """分析单条评论"""
        if not text or len(text.strip()) < 5:
            return self._default_result()

        prompt = ANALYSIS_PROMPT.format(text[:500])  # 限制长度

        try:
            result = self._call_api([text])
            if result:
                return result[0]
        except Exception as e:
            print(f"[Qwen分析] 错误: {e}")

        return self._default_result()

    def analyze_batch(self, texts: List[str]) -> List[Dict[str, Any]]:
        """批量分析"""
        if not texts:
            return []

        # 过滤空文本
        valid_texts = []
        valid_indices = []
        for i, text in enumerate(texts):
            if text and len(text.strip()) >= 5:
                valid_texts.append(text[:500])
                valid_indices.append(i)

        if not valid_texts:
            return [self._default_result() for _ in texts]

        try:
            results = self._call_api(valid_texts)
        except Exception as e:
            print(f"[Qwen批量分析] 错误: {e}")
            results = [self._default_result() for _ in valid_texts]

        # 合并结果
        all_results = []
        result_idx = 0
        for i, text in enumerate(texts):
            if text and len(text.strip()) >= 5:
                all_results.append(results[result_idx])
                result_idx += 1
            else:
                all_results.append(self._default_result())

        return all_results

    def _call_api(self, texts: List[str]) -> List[Dict[str, Any]]:
        """调用 Qwen API（批量优化版）"""
        url = f"{self.api_base}/chat/completions"

        # 根据 batch_size 分批处理
        batch_size = self.batch_size
        results = []

        for i in range(0, len(texts), batch_size):
            batch = texts[i:i + batch_size]
            batch_num = i // batch_size + 1
            total_batches = (len(texts) + batch_size - 1) // batch_size

            # 构建批量评论列表
            comments_list = "\n".join([f"{j+1}. {text}" for j, text in enumerate(batch)])
            prompt = BATCH_ANALYSIS_PROMPT.format(comments_list)

            payload = {
                "model": self.model,
                "messages": [
                    {"role": "user", "content": prompt}
                ],
                "temperature": 0.1,
                "max_tokens": 8000,
            }

            # 重试机制
            max_retries = 3
            for retry in range(max_retries):
                try:
                    import requests
                    print(f"[API] 正在调用 Qwen... (批次 {batch_num}/{total_batches}, {len(batch)} 条)")
                    response = requests.post(
                        url,
                        headers={
                            "Authorization": f"Bearer {self.api_key}",
                            "Content-Type": "application/json"
                        },
                        json=payload,
                        timeout=120
                    )

                    if response.status_code == 200:
                        data = response.json()
                        content = data["choices"][0]["message"]["content"]
                        batch_results = self._parse_batch_json(content, len(batch))
                        results.extend(batch_results)
                        break
                    else:
                        print(f"[API错误] {response.status_code}: {response.text[:100]}")
                        results.extend([self._default_result() for _ in batch])
                        break

                except Exception as e:
                    print(f"[API调用] 错误: {e} (重试 {retry + 1}/{max_retries})")
                    if retry == max_retries - 1:
                        results.extend([self._default_result() for _ in batch])

        return results

    def _parse_batch_json(self, text: str, expected_count: int) -> List[Dict[str, Any]]:
        """解析批量返回的 JSON 数组"""
        # 清理多余字符
        text = text.strip()

        # 移除 markdown 代码块标记 ```json ... ```
        if text.startswith('```json'):
            text = text[7:]
        elif text.startswith('```'):
            text = text[3:]
        if text.endswith('```'):
            text = text[:-3]
        text = text.strip()

        # 尝试直接解析
        try:
            data = json.loads(text)
            if isinstance(data, list):
                print(f"[解析成功] 直接解析得到 {len(data)} 条")
                return data[:expected_count]
        except Exception as e:
            print(f"[解析失败] 直接解析: {e}")

        # 尝试提取 [ ... ] 部分
        try:
            match = re.search(r'\[[\s\S]*\]', text)
            if match:
                data = json.loads(match.group())
                if isinstance(data, list):
                    print(f"[解析成功] 正则提取得到 {len(data)} 条")
                    return data[:expected_count]
        except Exception as e:
            print(f"[解析失败] 正则提取: {e}")

        # 尝试提取独立的 JSON 对象（处理截断情况）
        try:
            objects = self._extract_json_objects(text)
            if len(objects) >= expected_count:
                data = []
                for obj_text in objects[:expected_count]:
                    try:
                        obj = json.loads(obj_text)
                        data.append(obj)
                    except:
                        data.append(self._default_result())
                print(f"[解析成功] 提取独立对象得到 {len(data)} 条")
                return data
            elif objects:
                # 如果提取到一些对象但不够，补全默认值
                data = []
                for obj_text in objects:
                    try:
                        obj = json.loads(obj_text)
                        data.append(obj)
                    except:
                        data.append(self._default_result())
                # 补足数量
                while len(data) < expected_count:
                    data.append(self._default_result())
                print(f"[解析部分成功] 提取 {len(objects)} 个对象，补全至 {expected_count} 条")
                return data
        except Exception as e:
            print(f"[解析失败] 提取独立对象: {e}")

        # 解析失败
        print(f"[解析失败] 返回默认值，原始文本前100字符: {text[:100]}")
        return [self._default_result() for _ in range(expected_count)]

    def _extract_json_objects(self, text: str) -> List[str]:
        """从文本中提取平衡的 JSON 对象字符串（处理嵌套大括号）"""
        objects = []
        stack = []
        start = -1

        for i, char in enumerate(text):
            if char == '{':
                if not stack:  # 新的对象开始
                    start = i
                stack.append('{')
            elif char == '}':
                if stack:
                    stack.pop()
                    if not stack and start != -1:  # 对象结束
                        objects.append(text[start:i+1])
                        start = -1

        return objects

    def _parse_json(self, text: str) -> Dict[str, Any]:
        """解析返回的 JSON"""
        try:
            # 尝试直接解析
            return json.loads(text)
        except:
            pass

        # 尝试提取 JSON 块
        try:
            # 移除 markdown 代码块标记
            text = re.sub(r'^```json\s*', '', text)
            text = re.sub(r'^```\s*', '', text)
            text = re.sub(r'```$', '', text)
            return json.loads(text)
        except:
            pass

        # 尝试提取 {...} 部分
        try:
            match = re.search(r'\{[^{}]*\}', text, re.DOTALL)
            if match:
                return json.loads(match.group())
        except:
            pass

        return self._default_result()

    def _default_result(self) -> Dict[str, Any]:
        """默认结果"""
        return {
            "sentiment_score": 0.5,
            "category": "neutral",
            "positive_keywords": [],
            "negative_keywords": [],
            "aspect_scores": {},
            "user_persona": "",
            "core_complaint": "",
            "highlight_quote": ""
        }


# 单例
_analyzer = None
_init_lock = threading.Lock()


def get_analyzer(config: Dict = None) -> QwenAnalyzer:
    """获取分析器单例"""
    global _analyzer
    if _analyzer is None:
        with _init_lock:
            if _analyzer is None:
                _analyzer = QwenAnalyzer(config)
    return _analyzer


# 测试
if __name__ == "__main__":
    analyzer = get_analyzer()

    test_comments = [
        "风景超级美，水很清澈，拍照特别出片！但是摆渡车排队太久，票价有点贵",
        "服务态度很差，工作人员爱答不理的不会再来了",
        "性价比高，适合情侣约会，就是交通不太方便"
    ]

    results = analyzer.analyze_batch(test_comments)

    for i, result in enumerate(results):
        print(f"\n--- 评论 {i+1} ---")
        print(json.dumps(result, ensure_ascii=False, indent=2))