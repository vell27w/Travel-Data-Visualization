package com.nit.project.service;

import com.fasterxml.jackson.databind.ObjectMapper;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;
import org.springframework.web.client.RestTemplate;
import org.springframework.http.*;

import java.util.*;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

@Service
public class QwenService {

    @Value("${qwen.api.key}")
    private String apiKey;

    @Value("${qwen.api.base}")
    private String apiBase;

    @Value("${qwen.api.model}")
    private String model;

    private final RestTemplate restTemplate;
    private final ObjectMapper objectMapper;

    private static final String ANALYSIS_PROMPT = """
请分析以下景区评论，返回JSON格式的分析结果。

要求：
1. 只返回JSON，不要其他内容
2. 情感得分0-1，0是极度负面，1是极度正面
3. 提取有情感意义的关键词，过滤地点词
4. 必须提供core_complaint字段：如果评论提到问题，提取主要问题描述；如果没有问题，写"无"
5. 必须提供highlight_quote字段：从评论中提取最代表性的句子或短语
6. 必须提供aspect_scores字段：评估评论涉及的维度，1-5分制，请严格评分
7. 必须提供user_persona字段：推断评论者的用户类型

评论：%s

返回格式：
{
    "sentiment_score": 0.85,
    "category": "positive",
    "positive_keywords": ["关键词1", "关键词2"],
    "negative_keywords": ["负面词1"],
    "aspect_scores": {"scenery": 5, "service": 3, "price": 4},
    "user_persona": "情侣游",
    "core_complaint": "主要问题描述（如：排队时间太长）",
    "highlight_quote": "从评论中提取的代表性句子"
}

评分标准：
- aspect_scores评分1-5分制，请根据评论内容客观评分：
  * 1分：非常差，有明显缺陷或强烈负面评价
  * 2分：较差，有较多不满意之处
  * 3分：一般/中等，既无明显优点也无明显缺点
  * 4分：较好，有值得肯定的优点
  * 5分：非常好，有突出的优点或强烈推荐
- 请避免默认给满分（5分），只有评论明确表达非常满意时才给5分
- 如果评论未明确提及某维度，请不要为该维度评分

建议评估维度（根据评论内容选择）：
- 风景/景色 (scenery)
- 服务/接待 (service)
- 价格/性价比 (price)
- 交通/可达性 (transportation/accessibility)
- 设施/设备 (facilities)
- 安全/治安 (safety)
- 卫生/清洁 (cleanliness)
- 氛围/环境 (atmosphere/environment)
- 文化/历史 (culture_history)
- 拥挤程度 (crowd)
- 建筑/设计 (architecture)
- 美食/餐饮 (food)
- 购物/纪念品 (shopping)
- 住宿/休息 (accommodation)
- 娱乐/活动 (entertainment)

其他要求：
- user_persona必须从以下选择：情侣游/亲子游/老年游/独自游/团队游/商务游/朋友游/家庭游
- core_complaint: 必须提供，即使没有问题也要写"无"
- highlight_quote: 必须提供，从原评论中提取最具代表性的句子或短语
- aspect_scores: 必须提供至少1个维度的评分，最多不超过8个主要维度
- user_persona: 必须提供用户类型推断，基于评论内容合理判断
- 只返回JSON，不要任何解释性文字！""";

    public QwenService() {
        this.restTemplate = new RestTemplate();
        this.objectMapper = new ObjectMapper();
    }

    public Map<String, Object> analyzeComment(String comment) {
        if (comment == null || comment.trim().length() < 5) {
            return getDefaultResult();
        }

        try {
            String prompt = String.format(ANALYSIS_PROMPT, comment.substring(0, Math.min(comment.length(), 500)));
            String response = callQwenApi(prompt);
            return parseResponse(response);
        } catch (Exception e) {
            return getDefaultResult();
        }
    }

    public List<Map<String, Object>> analyzeBatch(List<String> comments) {
        List<Map<String, Object>> results = new ArrayList<>();
        for (String comment : comments) {
            results.add(analyzeComment(comment));
        }
        return results;
    }

    private String callQwenApi(String prompt) {
        try {
            String url = apiBase + "/chat/completions";

            HttpHeaders headers = new HttpHeaders();
            headers.setContentType(MediaType.APPLICATION_JSON);
            headers.set("Authorization", "Bearer " + apiKey);

            Map<String, Object> body = new HashMap<>();
            body.put("model", model);
            body.put("messages", new Object[]{
                Map.of("role", "user", "content", prompt)
            });
            body.put("temperature", 0.1);
            body.put("max_tokens", 4000);

            HttpEntity<Map<String, Object>> request = new HttpEntity<>(body, headers);

            ResponseEntity<String> response = restTemplate.exchange(
                url,
                HttpMethod.POST,
                request,
                String.class
            );

            if (response.getStatusCode() == HttpStatus.OK) {
                Map<String, Object> responseMap = objectMapper.readValue(response.getBody(), Map.class);
                List<Map<String, Object>> choices = (List<Map<String, Object>>) responseMap.get("choices");
                if (choices != null && !choices.isEmpty()) {
                    Map<String, Object> message = (Map<String, Object>) choices.get(0).get("message");
                    return (String) message.get("content");
                }
            }
            throw new RuntimeException("API调用失败: " + response.getStatusCode());
        } catch (Exception e) {
            throw new RuntimeException("Qwen API调用异常: " + e.getMessage());
        }
    }

    @SuppressWarnings("unchecked")
    private Map<String, Object> parseResponse(String response) {
        try {
            String jsonStr = response.trim();
            if (jsonStr.startsWith("```json")) {
                jsonStr = jsonStr.substring(7);
            } else if (jsonStr.startsWith("```")) {
                jsonStr = jsonStr.substring(3);
            }
            if (jsonStr.endsWith("```")) {
                jsonStr = jsonStr.substring(0, jsonStr.length() - 3);
            }
            jsonStr = jsonStr.trim();

            Pattern pattern = Pattern.compile("\\{[\\s\\S]*\\}");
            Matcher matcher = pattern.matcher(jsonStr);
            if (matcher.find()) {
                jsonStr = matcher.group();
            }

            return objectMapper.readValue(jsonStr, Map.class);
        } catch (Exception e) {
            return getDefaultResult();
        }
    }

    private Map<String, Object> getDefaultResult() {
        Map<String, Object> result = new HashMap<>();
        result.put("sentiment_score", 0.5);
        result.put("category", "neutral");
        result.put("positive_keywords", new ArrayList<>());
        result.put("negative_keywords", new ArrayList<>());
        result.put("aspect_scores", new HashMap<>());
        result.put("user_persona", "");
        result.put("core_complaint", "");
        result.put("highlight_quote", "");
        return result;
    }
}
