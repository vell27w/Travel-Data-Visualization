#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AI 行程规划模块
使用 Qwen（通义千问）API 生成个性化旅行规划建议，支持联网搜索
"""

import json, logging, os, sys, pymysql

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(message)s", stream=sys.stderr)
logger = logging.getLogger(__name__)

QWEN_API_KEY = os.environ.get("QWEN_API_KEY", "sk-19a8bab02d3f4701b2999791e2412496")
QWEN_API_URL = "https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions"
QWEN_MODEL = "qwen-plus"

MYSQL_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "root",
    "database": "tourism_db",
}


def get_candidate_spots(user_id=None, limit=8):
    """获取候选景点列表"""
    conn = pymysql.connect(**MYSQL_CONFIG)
    cur = conn.cursor()
    spots = []

    if user_id:
        # 优先从用户收藏中取
        cur.execute("""
            SELECT s.poi_id, s.name, s.city, s.rating, COALESCE(s.review_count, 0), COALESCE(s.introduction, '')
            FROM favorites f
            JOIN scenic_spots s ON f.poi_id = s.poi_id
            WHERE f.user_id = %s
            ORDER BY f.created_at DESC
            LIMIT %s
        """, (user_id, limit))
        spots = cur.fetchall()

    if len(spots) < 5:
        # extra热门景点
        cur.execute("""
            SELECT poi_id, name, city, rating, COALESCE(review_count, 0), COALESCE(introduction, '')
            FROM scenic_spots
            WHERE rating >= 4.0
            ORDER BY review_count DESC, rating DESC
            LIMIT %s
        """, (limit if not spots else limit - len(spots)))
        extra = cur.fetchall()
        existing_ids = {s[0] for s in spots}
        for s in extra:
            if s[0] not in existing_ids:
                spots.append(s)

    conn.close()
    return spots


def build_spot_text(spots):
    """将景点列表格式化为文本"""
    lines = []
    for i, (poi_id, name, city, rating, reviews, desc) in enumerate(spots, 1):
        desc_str = (desc[:50] + "...") if desc and len(desc) > 50 else (desc or "著名旅游景点")
        lines.append(f"{i}. {name} | 评分{rating} | {city} | {reviews}条评论 | {desc_str}")
    return "\n".join(lines)


def build_prompt(preference, spots_text):
    """构建发送给 LLM 的 Prompt"""
    return f"""你是一个旅行规划师。根据用户的需求，生成出行总结和景点推荐。

用户需求：{preference}

参考景点（可不选这些，自行推荐更合适的）：
{spots_text}

请返回一个 JSON 对象，包含两个字段：
1. summary: 一段100-200字的整体出行总结，必须写具体内容（结合用户需求概括行程亮点、节奏、温馨提醒），不要空字符串
2. spots: 数组，每个元素包含：poiId（参考列表中的填ID，否则填0）、name、city、reason（推荐理由）、schedule（行程安排）、fitFor（适合人群）、tips（小贴士），选3-5个景点

只返回 JSON，不要其他文字。

注意：如果用户输入的不是旅行或出行相关的问题（如编程、数学、新闻等），请不要回答，而是在 summary 中礼貌拒绝并说明你只回答旅行相关问题，并将 spots 设为空数组。"""


def call_llm(prompt):
    """调用千问 API（支持联网搜索）"""
    import urllib.request
    import urllib.error

    payload = {
        "model": QWEN_MODEL,
        "messages": [{"role": "user", "content": prompt}],
        "enable_search": True,
        "stream": False,
    }
    req = urllib.request.Request(
        QWEN_API_URL,
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {QWEN_API_KEY}"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            result = json.loads(resp.read().decode("utf-8"))
            # 检查 Qwen API 返回的错误
            if "error" in result:
                logger.error(f"Qwen API 返回错误: {result['error']}")
                return None
            msg = result.get("choices", [{}])[0].get("message", {})
            content = msg.get("content", "")
            if not content:
                logger.error("Qwen API 返回空内容")
                return None
            return content
    except Exception as e:
        logger.error(f"API 调用失败: {e}")
        return None


def parse_response(text):
    """从响应文本中解析 JSON"""
    if not text:
        return []

    # 尝试提取 JSON 块（优先匹配最外层对象，避免被数组内部的括号截断）
    text = text.strip()
    # 优先找顶层对象 {}，再找数组 []
    first_brace = text.find("{")
    first_bracket = text.find("[")
    if first_brace >= 0 and (first_bracket < 0 or first_brace < first_bracket):
        text = text[first_brace:]
    elif first_bracket >= 0:
        text = text[first_bracket:]

    try:
        return json.loads(text)
    except json.JSONDecodeError:
        # 尝试截取到第一个 ] 或 }
        end_idx = len(text)
        for end in ["]", "}"]:
            last = text.rfind(end)
            if last >= 0:
                end_idx = min(end_idx, last + 1)

        try:
            return json.loads(text[:end_idx])
        except json.JSONDecodeError:
            logger.error(f"解析 LLM 响应失败，原始响应内容: {text[:300]}")
            return []


def plan_trip(preference, user_id=None):
    """主流程：输入偏好，返回规划结果"""
    logger.info(f"开始规划: preference={preference}, user_id={user_id}")

    # 1. 获取候选景点
    spots = get_candidate_spots(user_id)
    if not spots:
        # 兜底：随机选景点
        conn = pymysql.connect(**MYSQL_CONFIG)
        cur = conn.cursor()
        cur.execute("SELECT poi_id, name, city, rating, COALESCE(review_count, 0), COALESCE(introduction, '') FROM scenic_spots ORDER BY RAND() LIMIT 8")
        spots = cur.fetchall()
        conn.close()

    spots_text = build_spot_text(spots)

    # 2. 构建 Prompt
    prompt = build_prompt(preference, spots_text)

    # 3. 调用 LLM
    response = call_llm(prompt)
    if not response:
        return {"success": False, "message": "AI 服务暂时不可用，请稍后再试"}

    # 4. 解析结果
    plans = parse_response(response)
    if not plans:
        return {"success": False, "message": "生成结果解析失败，请尝试换一种描述方式"}

    # 兼容两种返回格式：带 summary 的 dict 或纯数组（旧版）
    if isinstance(plans, dict):
        summary = plans.get("summary", "")
        spots = plans.get("spots", [])
    elif isinstance(plans, list):
        summary = ""
        spots = plans
    else:
        summary = ""
        spots = plans if isinstance(plans, list) else []

    if not spots:
        return {"success": False, "message": "未能生成有效的行程推荐"}

    return {"success": True, "data": {"summary": summary, "spots": spots}}


def main():
    args = sys.argv
    if len(args) < 2:
        print(json.dumps({"success": False, "message": "缺少参数"}))
        return

    preference = args[1]
    user_id = int(args[2]) if len(args) > 2 and args[2].isdigit() else None

    result = plan_trip(preference, user_id)
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()