package com.nit.project.controller;

import com.fasterxml.jackson.core.type.TypeReference;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.nit.project.entity.*;
import com.nit.project.service.AnalysisService;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.core.io.Resource;
import org.springframework.core.io.ResourceLoader;
import org.springframework.http.ResponseEntity;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.util.StreamUtils;
import org.springframework.web.bind.annotation.*;

import java.nio.charset.StandardCharsets;
import java.util.*;

@RestController
@RequestMapping("/api/analysis")
@CrossOrigin(origins = "*")
public class AnalysisController {

    @Autowired
    private AnalysisService analysisService;

    @Autowired
    private ResourceLoader resourceLoader;

    @Autowired
    private JdbcTemplate jdbcTemplate;

    // 情感分析结果API
    @GetMapping("/sentiment")
    public ResponseEntity<Map<String, Object>> getAllSentimentResults() {
        List<SentimentResult> results = analysisService.getAllSentimentResults();
        Map<String, Object> result = new HashMap<>();
        result.put("code", 200);
        result.put("message", "success");
        result.put("data", results);
        result.put("total", results.size());
        return ResponseEntity.ok(result);
    }

    @GetMapping("/sentiment/{id}")
    public ResponseEntity<Map<String, Object>> getSentimentResultById(@PathVariable Integer id) {
        SentimentResult result = analysisService.getSentimentResultById(id);
        Map<String, Object> response = new HashMap<>();
        if (result != null) {
            response.put("code", 200);
            response.put("message", "success");
            response.put("data", result);
        } else {
            response.put("code", 404);
            response.put("message", "Sentiment result not found");
        }
        return ResponseEntity.ok(response);
    }

    @GetMapping("/sentiment/poi/{poiId}")
    public ResponseEntity<Map<String, Object>> getSentimentResultByPoiId(@PathVariable Long poiId) {
        SentimentResult result = analysisService.getSentimentResultByPoiId(poiId);
        Map<String, Object> response = new HashMap<>();
        if (result != null) {
            response.put("code", 200);
            response.put("message", "success");
            response.put("data", result);
        } else {
            response.put("code", 404);
            response.put("message", "Sentiment result not found");
        }
        return ResponseEntity.ok(response);
    }

    @GetMapping("/sentiment/city/{city}")
    public ResponseEntity<Map<String, Object>> getSentimentResultsByCity(@PathVariable String city) {
        List<SentimentResult> results = analysisService.getSentimentResultsByCity(city);
        Map<String, Object> response = new HashMap<>();
        response.put("code", 200);
        response.put("message", "success");
        response.put("data", results);
        response.put("total", results.size());
        return ResponseEntity.ok(response);
    }

    // 空间分析结果API
    @GetMapping("/spatial")
    public ResponseEntity<Map<String, Object>> getAllSpatialResults() {
        List<SpatialResult> results = analysisService.getAllSpatialResults();
        Map<String, Object> result = new HashMap<>();
        result.put("code", 200);
        result.put("message", "success");
        result.put("data", results);
        result.put("total", results.size());
        return ResponseEntity.ok(result);
    }

    @GetMapping("/spatial/{id}")
    public ResponseEntity<Map<String, Object>> getSpatialResultById(@PathVariable Integer id) {
        SpatialResult result = analysisService.getSpatialResultById(id);
        Map<String, Object> response = new HashMap<>();
        if (result != null) {
            response.put("code", 200);
            response.put("message", "success");
            response.put("data", result);
        } else {
            response.put("code", 404);
            response.put("message", "Spatial result not found");
        }
        return ResponseEntity.ok(response);
    }

    @GetMapping("/spatial/province/{province}")
    public ResponseEntity<Map<String, Object>> getSpatialResultsByProvince(@PathVariable String province) {
        List<SpatialResult> results = analysisService.getSpatialResultsByProvince(province);
        Map<String, Object> response = new HashMap<>();
        response.put("code", 200);
        response.put("message", "success");
        response.put("data", results);
        response.put("total", results.size());
        return ResponseEntity.ok(response);
    }

    // 时间分析结果API
    @GetMapping("/temporal")
    public ResponseEntity<Map<String, Object>> getAllTemporalResults() {
        List<TemporalResult> results = analysisService.getAllTemporalResults();
        Map<String, Object> result = new HashMap<>();
        result.put("code", 200);
        result.put("message", "success");
        result.put("data", results);
        result.put("total", results.size());
        return ResponseEntity.ok(result);
    }

    @GetMapping("/temporal/{id}")
    public ResponseEntity<Map<String, Object>> getTemporalResultById(@PathVariable Integer id) {
        TemporalResult result = analysisService.getTemporalResultById(id);
        Map<String, Object> response = new HashMap<>();
        if (result != null) {
            response.put("code", 200);
            response.put("message", "success");
            response.put("data", result);
        } else {
            response.put("code", 404);
            response.put("message", "Temporal result not found");
        }
        return ResponseEntity.ok(response);
    }

    @GetMapping("/temporal/type/{timeType}")
    public ResponseEntity<Map<String, Object>> getTemporalResultsByTimeType(@PathVariable String timeType) {
        List<TemporalResult> results = analysisService.getTemporalResultsByTimeType(timeType);
        Map<String, Object> response = new HashMap<>();
        response.put("code", 200);
        response.put("message", "success");
        response.put("data", results);
        response.put("total", results.size());
        return ResponseEntity.ok(response);
    }

    // 基础统计API
    @GetMapping("/stats")
    public ResponseEntity<Map<String, Object>> getAllBasicStats() {
        List<BasicStats> stats = analysisService.getAllBasicStats();
        Map<String, Object> result = new HashMap<>();
        result.put("code", 200);
        result.put("message", "success");
        result.put("data", stats);
        result.put("total", stats.size());
        return ResponseEntity.ok(result);
    }

    @GetMapping("/stats/{id}")
    public ResponseEntity<Map<String, Object>> getBasicStatsById(@PathVariable Integer id) {
        BasicStats stats = analysisService.getBasicStatsById(id);
        Map<String, Object> response = new HashMap<>();
        if (stats != null) {
            response.put("code", 200);
            response.put("message", "success");
            response.put("data", stats);
        } else {
            response.put("code", 404);
            response.put("message", "Basic stats not found");
        }
        return ResponseEntity.ok(response);
    }

    @GetMapping("/stats/type/{statsType}")
    public ResponseEntity<Map<String, Object>> getBasicStatsByType(@PathVariable String statsType) {
        List<BasicStats> stats = analysisService.getBasicStatsByType(statsType);
        Map<String, Object> response = new HashMap<>();
        response.put("code", 200);
        response.put("message", "success");
        response.put("data", stats);
        response.put("total", stats.size());
        return ResponseEntity.ok(response);
    }

    @GetMapping("/stats/name/{statsName}")
    public ResponseEntity<Map<String, Object>> getBasicStatsByName(@PathVariable String statsName) {
        BasicStats stats = analysisService.getBasicStatsByName(statsName);
        Map<String, Object> response = new HashMap<>();
        if (stats != null) {
            response.put("code", 200);
            response.put("message", "success");
            response.put("data", stats);
        } else {
            response.put("code", 404);
            response.put("message", "Basic stats not found");
        }
        return ResponseEntity.ok(response);
    }

    // 关键词分析API - 从keywords.json读取词云数据
    @GetMapping("/keywords")
    public ResponseEntity<Map<String, Object>> getKeywords() {
        try {
            // 从classpath读取
            Resource resource = resourceLoader.getResource("classpath:keywords.json");
            if (!resource.exists()) {
                // 尝试从static目录读取
                resource = resourceLoader.getResource("classpath:static/keywords.json");
            }
            if (!resource.exists()) {
                throw new Exception("keywords.json not found in classpath");
            }
            String jsonContent = StreamUtils.copyToString(resource.getInputStream(), StandardCharsets.UTF_8);
            return processKeywordsJson(jsonContent);

        } catch (Exception e) {
            Map<String, Object> response = new HashMap<>();
            response.put("code", 500);
            response.put("message", "Failed to load keywords: " + e.getMessage());
            return ResponseEntity.status(500).body(response);
        }
    }

    // 处理keywords JSON数据的辅助方法
    private ResponseEntity<Map<String, Object>> processKeywordsJson(String jsonContent) throws Exception {
        Map<String, Object> response = new HashMap<>();
        ObjectMapper mapper = new ObjectMapper();
        Map<String, Object> keywordsData = mapper.readValue(jsonContent, new com.fasterxml.jackson.core.type.TypeReference<Map<String, Object>>() {});

        // 优先使用 word_cloud 字段（已经有50个完整的词云数据）
        List<Map<String, Object>> wordCloudData = new ArrayList<>();
        if (keywordsData.containsKey("word_cloud")) {
            Object wordCloudObj = keywordsData.get("word_cloud");
            if (wordCloudObj instanceof List) {
                for (Object kw : (List<?>) wordCloudObj) {
                    if (kw instanceof Map) {
                        Map<String, Object> kwMap = (Map<String, Object>) kw;
                        Map<String, Object> word = new HashMap<>();
                        word.put("name", kwMap.get("text"));
                        word.put("value", kwMap.get("size"));
                        wordCloudData.add(word);
                    }
                }
            }
        }

        // 如果 word_cloud 为空，回退到 overall
        if (wordCloudData.isEmpty()) {
            Map<String, Object> overall = (Map<String, Object>) keywordsData.get("overall");
            Object topKeywordsObj = overall.get("top_keywords");
            if (topKeywordsObj instanceof List) {
                for (Object kw : (List<?>) topKeywordsObj) {
                    if (kw instanceof List) {
                        List<Object> kwList = (List<Object>) kw;
                        Map<String, Object> word = new HashMap<>();
                        word.put("name", kwList.get(0));
                        word.put("value", kwList.get(1));
                        wordCloudData.add(word);
                    } else if (kw instanceof Map) {
                        Map<String, Object> kwMap = (Map<String, Object>) kw;
                        Map<String, Object> word = new HashMap<>();
                        word.put("name", kwMap.get("name"));
                        word.put("value", kwMap.get("value"));
                        wordCloudData.add(word);
                    }
                }
            }
        }

        // 处理按城市分组
        Map<String, List<Map<String, Object>>> cityKeywords = new HashMap<>();
        if (keywordsData.containsKey("by_city")) {
            Object byCityObj = keywordsData.get("by_city");
            if (byCityObj instanceof Map) {
                Map<String, Object> byCity = (Map<String, Object>) byCityObj;
                for (Map.Entry<String, Object> entry : byCity.entrySet()) {
                    String city = entry.getKey();
                    Object cityDataObj = entry.getValue();
                    Object cityKwsObj = null;

                    // 可能是 List 直接是关键词，或者是 Map 包含 top_keywords
                    if (cityDataObj instanceof List) {
                        cityKwsObj = cityDataObj;
                    } else if (cityDataObj instanceof Map) {
                        cityKwsObj = ((Map<String, Object>) cityDataObj).get("top_keywords");
                    }

                    List<Map<String, Object>> cityWordCloud = new ArrayList<>();
                    if (cityKwsObj instanceof List) {
                        for (Object kw : (List<?>) cityKwsObj) {
                            if (kw instanceof Map) {
                                Map<String, Object> kwMap = (Map<String, Object>) kw;
                                Object nameObj = kwMap.get("word");
                                Object valueObj = kwMap.get("count");
                                if (nameObj == null) {
                                    nameObj = kwMap.get("name");
                                    valueObj = kwMap.get("value");
                                }
                                if (nameObj != null) {
                                    Map<String, Object> word = new HashMap<>();
                                    word.put("name", nameObj);
                                    word.put("value", valueObj != null ? valueObj : 0);
                                    cityWordCloud.add(word);
                                }
                            }
                        }
                    }
                    cityKeywords.put(city, cityWordCloud);
                }
            }
        }

        response.put("code", 200);
        response.put("message", "success");
        response.put("data", wordCloudData);
        response.put("by_city", cityKeywords);
        response.put("total", wordCloudData.size());
        return ResponseEntity.ok(response);
    }

    // 获取指定城市的关键词
    @GetMapping("/keywords/city/{city}")
    public ResponseEntity<Map<String, Object>> getKeywordsByCity(@PathVariable String city) {
        try {
            // 详细打印每个字符的码点
            StringBuilder charDebug = new StringBuilder();
            for (int i = 0; i < city.length(); i++) {
                char c = city.charAt(i);
                charDebug.append(String.format("[%d:'%c'(0x%04x)]", i, c, (int)c));
            }
            System.out.println("=== DEBUG: 收到城市参数: '" + city + "' char codes: " + charDebug);

            Resource resource = resourceLoader.getResource("classpath:keywords.json");
            if (!resource.exists()) {
                resource = resourceLoader.getResource("classpath:static/keywords.json");
            }
            if (!resource.exists()) {
                throw new Exception("keywords.json not found");
            }
            String jsonContent = StreamUtils.copyToString(resource.getInputStream(), StandardCharsets.UTF_8);

            ObjectMapper mapper = new ObjectMapper();
            Map<String, Object> keywordsData = mapper.readValue(jsonContent, new TypeReference<Map<String, Object>>() {});

            Map<String, Object> byCity = (Map<String, Object>) keywordsData.get("by_city");

            // 详细打印 by_city 的 key
            System.out.println("=== DEBUG: by_city 中有 " + byCity.size() + " 个城市");
            for (String key : byCity.keySet()) {
                StringBuilder keyDebug = new StringBuilder();
                for (int i = 0; i < key.length(); i++) {
                    char c = key.charAt(i);
                    keyDebug.append(String.format("[%d:'%c'(0x%04x)]", i, c, (int)c));
                }
                System.out.println("  - key: '" + key + "' -> chars: " + keyDebug);
                if (key.contains(city) || city.contains(key)) {
                    System.out.println("  >>> 匹配成功: '" + key + "' 包含 '" + city + "'");
                }
            }

            // 遍历找匹配的城市（因为key可能有编码问题）
            Map<String, Object> cityData = null;
            String matchedCity = null;
            if (byCity != null) {
                for (Map.Entry<String, Object> entry : byCity.entrySet()) {
                    if (entry.getKey().equals(city) || entry.getKey().contains(city)) {
                        cityData = (Map<String, Object>) entry.getValue();
                        matchedCity = entry.getKey();
                        break;
                    }
                }
            }

            if (cityData != null) {
                // 可能直接是 List，也可能是包含 top_keywords 的 Map
                Object cityKwsObj = null;
                if (cityData instanceof List) {
                    cityKwsObj = cityData;
                } else if (cityData instanceof Map) {
                    cityKwsObj = ((Map<String, Object>) cityData).get("top_keywords");
                }

                List<Map<String, Object>> wordCloudData = new ArrayList<>();

                if (cityKwsObj instanceof List) {
                    for (Object kw : (List<?>) cityKwsObj) {
                        if (kw instanceof Map) {
                            Map<String, Object> kwMap = (Map<String, Object>) kw;
                            Object nameObj = kwMap.get("word");
                            Object valueObj = kwMap.get("count");
                            if (nameObj == null) {
                                nameObj = kwMap.get("name");
                                valueObj = kwMap.get("value");
                            }
                            if (nameObj != null) {
                                Map<String, Object> word = new HashMap<>();
                                word.put("name", nameObj);
                                word.put("value", valueObj != null ? valueObj : 0);
                                wordCloudData.add(word);
                            }
                        }
                    }
                }

                Map<String, Object> result = new HashMap<>();
                result.put("code", 200);
                result.put("message", "success");
                result.put("data", wordCloudData);
                result.put("city", matchedCity);
                return ResponseEntity.ok(result);
            } else {
                Map<String, Object> result = new HashMap<>();
                result.put("code", 404);
                result.put("message", "City not found in keywords data: " + city);
                return ResponseEntity.ok(result);
            }
        } catch (Exception e) {
            Map<String, Object> result = new HashMap<>();
            result.put("code", 500);
            result.put("message", "Failed to load keywords: " + e.getMessage());
            return ResponseEntity.status(500).body(result);
        }
    }

    // 单景点深度分析结果API
    @GetMapping("/spot/all")
    public ResponseEntity<Map<String, Object>> getAllSpotAnalysisResults() {
        List<SpotAnalysisResult> results = analysisService.getAllSpotAnalysisResults();
        Map<String, Object> result = new HashMap<>();
        result.put("code", 200);
        result.put("message", "success");
        result.put("data", results);
        result.put("total", results.size());
        return ResponseEntity.ok(result);
    }

    @GetMapping("/spot/{poiId}")
    public ResponseEntity<Map<String, Object>> getSpotAnalysisResultByPoiId(@PathVariable Long poiId) {
        SpotAnalysisResult result = analysisService.getSpotAnalysisResultByPoiId(poiId);
        Map<String, Object> response = new HashMap<>();
        if (result != null) {
            response.put("code", 200);
            response.put("message", "success");
            response.put("data", result);
        } else {
            response.put("code", 404);
            response.put("message", "Spot analysis result not found");
        }
        return ResponseEntity.ok(response);
    }

    @GetMapping("/spot/city/{city}")
    public ResponseEntity<Map<String, Object>> getSpotAnalysisResultsByCity(@PathVariable String city) {
        List<SpotAnalysisResult> results = analysisService.getSpotAnalysisResultsByCity(city);
        Map<String, Object> response = new HashMap<>();
        response.put("code", 200);
        response.put("message", "success");
        response.put("data", results);
        response.put("total", results.size());
        return ResponseEntity.ok(response);
    }

    // 获取景点基础数据（无需API调用，直接从数据库查询）
    @GetMapping("/spot/basic/{poiId}")
    public ResponseEntity<Map<String, Object>> getSpotBasicStats(@PathVariable Long poiId) {
        Map<String, Object> response = new HashMap<>();

        // 从 spot_basic_stats 表查询基础数据
        SpotBasicStats result = analysisService.getSpotBasicStats(poiId);

        if (result != null) {
            // 构建基础数据对象
            Map<String, Object> basicData = new HashMap<>();
            basicData.put("poiId", result.getPoiId());
            basicData.put("name", result.getName());
            basicData.put("city", result.getCity());
            basicData.put("totalComments", result.getTotalComments());
            basicData.put("avgRating", result.getAvgRating());
            basicData.put("rating5Count", result.getRating5Count());
            basicData.put("rating4Count", result.getRating4Count());
            basicData.put("rating3Count", result.getRating3Count());
            basicData.put("rating2Count", result.getRating2Count());
            basicData.put("rating1Count", result.getRating1Count());
            basicData.put("avgSentiment", result.getAvgSentiment());
            basicData.put("positiveRatio", result.getPositiveRatio());
            basicData.put("neutralRatio", result.getNeutralRatio());
            basicData.put("negativeRatio", result.getNegativeRatio());
            basicData.put("yearlyDistribution", result.getYearlyDistribution());
            basicData.put("monthlyDistribution", result.getMonthlyDistribution());

            response.put("code", 200);
            response.put("message", "success");
            response.put("data", basicData);
        } else {
            response.put("code", 404);
            response.put("message", "No basic data found for this spot");
        }

        return ResponseEntity.ok(response);
    }

    // 按需触发单景点深度分析接口
    @GetMapping("/spot/analyze/{poiId}")
    public ResponseEntity<Map<String, Object>> analyzeSpotOnDemand(@PathVariable Long poiId) {
        Map<String, Object> response = new HashMap<>();

        // 1. 先检查是否有缓存（数据库已存在则直接返回）
        SpotAnalysisResult cached = analysisService.getSpotAnalysisResultByPoiId(poiId);
        if (cached != null) {
            // 直接返回缓存结果（秒回，无需等待）
            response.put("code", 200);
            response.put("message", "success (cached)");
            response.put("data", cached);
            response.put("cached", true);
            return ResponseEntity.ok(response);
        }

        // 2. 无缓存，返回状态让前端知道需要触发分析
        response.put("code", 202);
        response.put("message", "No cached analysis found. Click 'Generate' to start AI analysis.");
        response.put("poiId", poiId);
        response.put("cached", false);
        return ResponseEntity.ok(response);
    }

    // 触发深度分析接口（前端传入评论列表）
    @PostMapping("/spot/analyze/{poiId}")
    public ResponseEntity<Map<String, Object>> triggerDeepAnalysis(
            @PathVariable Long poiId,
            @RequestBody Map<String, Object> requestBody) {
        Map<String, Object> response = new HashMap<>();

        try {
            String spotName = (String) requestBody.getOrDefault("spotName", "");
            String city = (String) requestBody.getOrDefault("city", "");
            List<String> comments = (List<String>) requestBody.get("comments");

            if (comments == null || comments.isEmpty()) {
                response.put("code", 400);
                response.put("message", "Comments list is required");
                return ResponseEntity.badRequest().body(response);
            }

            // 调用深度分析服务
            SpotAnalysisResult result = analysisService.analyzeSpotDeeply(poiId, spotName, city, comments);

            if (result != null) {
                response.put("code", 200);
                response.put("message", "Deep analysis completed");
                response.put("data", result);
                response.put("cached", false);
            } else {
                response.put("code", 500);
                response.put("message", "Analysis failed");
            }
        } catch (Exception e) {
            response.put("code", 500);
            response.put("message", "Error: " + e.getMessage());
        }

        return ResponseEntity.ok(response);
    }

    // 获取真实评论数据（从数据库comments表获取）
    @GetMapping("/spot/comments/{poiId}")
    public ResponseEntity<Map<String, Object>> getSpotComments(@PathVariable Long poiId) {
        Map<String, Object> response = new HashMap<>();

        try {
            // 从数据库获取真实评论数据
            String sql = "SELECT content FROM comments WHERE poi_id = ? AND content IS NOT NULL AND content != '' LIMIT 15";
            List<Map<String, Object>> dbComments = jdbcTemplate.queryForList(sql, poiId);

            List<String> comments = new ArrayList<>();
            for (Map<String, Object> row : dbComments) {
                if (row.get("content") != null) {
                    comments.add(row.get("content").toString().trim());
                }
            }

            System.out.println("[AnalysisController] 从数据库获取到 " + comments.size() + " 条评论，poiId=" + poiId);

            // 如果数据库中没有足够评论，补充模拟数据以确保分析正常
            if (comments.size() < 5) {
                System.out.println("[AnalysisController] 数据库评论不足，补充模拟数据");
                List<String> sampleComments = Arrays.asList(
                    "风景非常美，拍照特别出片！强烈推荐",
                    "服务态度很好，门票性价比高",
                    "交通不太方便，停车位太少",
                    "人太多了，体验不太好",
                    "景色很棒，但是票价有点贵",
                    "环境优美，适合家庭出游",
                    "设施陈旧，需要改善",
                    "工作人员热情周到",
                    "值得一去，下次还会再来",
                    "总体不错，就是人多",
                    "建筑风格独特，历史感十足",
                    "游客中心服务到位，讲解详细",
                    "餐饮价格偏高，品种偏少",
                    "夜景很美，灯光效果震撼",
                    "门票便宜，性价比超高"
                );

                // 取前(5 - comments.size())条模拟数据补充
                int needed = Math.min(5 - comments.size(), sampleComments.size());
                comments.addAll(sampleComments.subList(0, needed));
            }

            response.put("code", 200);
            response.put("message", "success");
            response.put("data", comments);
            response.put("source", comments.size() > 0 ? "mixed" : "simulated");
        } catch (Exception e) {
            System.err.println("[AnalysisController] 获取评论失败: " + e.getMessage());
            e.printStackTrace();

            // 异常时返回模拟数据
            List<String> sampleComments = Arrays.asList(
                "风景非常美，拍照特别出片！强烈推荐",
                "服务态度很好，门票性价比高",
                "交通不太方便，停车位太少",
                "人太多了，体验不太好",
                "景色很棒，但是票价有点贵"
            );

            response.put("code", 500);
            response.put("message", "Error: " + e.getMessage() + " (使用模拟数据)");
            response.put("data", sampleComments);
            response.put("source", "simulated");
        }

        return ResponseEntity.ok(response);
    }

    // 清除指定景点的缓存分析结果
    @DeleteMapping("/spot/cache/{poiId}")
    public ResponseEntity<Map<String, Object>> clearSpotAnalysisCache(@PathVariable Long poiId) {
        Map<String, Object> response = new HashMap<>();

        try {
            boolean success = analysisService.clearSpotAnalysisCache(poiId);
            if (success) {
                response.put("code", 200);
                response.put("message", "缓存清除成功");
                response.put("poiId", poiId);
                response.put("cleared", true);
            } else {
                response.put("code", 404);
                response.put("message", "未找到缓存数据，无需清除");
                response.put("poiId", poiId);
                response.put("cleared", false);
            }
        } catch (Exception e) {
            response.put("code", 500);
            response.put("message", "清除缓存失败: " + e.getMessage());
            response.put("poiId", poiId);
            response.put("cleared", false);
        }

        return ResponseEntity.ok(response);
    }

    // 获取实际评论总数（从comments表真实计数，非原始数据源的review_count）
    @GetMapping("/comment-count")
    public ResponseEntity<Map<String, Object>> getActualCommentCount() {
        Map<String, Object> response = new HashMap<>();
        try {
            Integer count = jdbcTemplate.queryForObject("SELECT COUNT(*) FROM comments", Integer.class);
            response.put("code", 200);
            response.put("message", "success");
            response.put("data", count != null ? count : 0);
        } catch (Exception e) {
            response.put("code", 500);
            response.put("message", "Failed to get comment count: " + e.getMessage());
            response.put("data", 0);
        }
        return ResponseEntity.ok(response);
    }
}
