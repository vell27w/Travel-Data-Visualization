package com.nit.project.service;

import com.nit.project.entity.*;
import com.nit.project.mapper.*;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.stereotype.Service;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.util.*;
import java.util.Map;
import java.util.HashMap;
import java.math.BigDecimal;

@Service
public class AnalysisService {

    private final ObjectMapper objectMapper = new ObjectMapper();

    @Autowired
    private SentimentResultMapper sentimentResultMapper;

    @Autowired
    private SpatialResultMapper spatialResultMapper;

    @Autowired
    private TemporalResultMapper temporalResultMapper;

    @Autowired
    private BasicStatsMapper basicStatsMapper;

    @Autowired
    private SpotBasicStatsMapper spotBasicStatsMapper;

    @Autowired
    private SpotAnalysisResultMapper spotAnalysisResultMapper;

    @Autowired
    private QwenService qwenService;

    // 按需触发单景点深度分析（调用Qwen API）
    public SpotAnalysisResult analyzeSpotOnDemand(Long poiId) {
        // 1. 先检查缓存（数据库已存在则直接返回）
        SpotAnalysisResult cached = spotAnalysisResultMapper.findByPoiId(poiId);
        if (cached != null) {
            return cached;  // 直接返回缓存，无API调用
        }

        // 2. 无缓存，需要触发API分析
        // TODO: 从数据库获取该景点评论，然后调用Qwen API
        // 这里暂时返回null，前端需要先获取评论再调用
        return null;
    }

    // 深度分析单个景点（需要传入评论列表）
    public SpotAnalysisResult analyzeSpotDeeply(Long poiId, String spotName, String city, List<String> comments) {
        if (comments == null || comments.isEmpty()) {
            return null;
        }

        try {
            // 调用Qwen API分析评论
            List<Map<String, Object>> analysisResults = qwenService.analyzeBatch(comments);

            // 聚合结果
            return aggregateAnalysisResult(poiId, spotName, city, comments, analysisResults);
        } catch (Exception e) {
            System.err.println("[深度分析] 错误: " + e.getMessage());
            return null;
        }
    }

    private SpotAnalysisResult aggregateAnalysisResult(Long poiId, String spotName, String city,
                                                        List<String> comments, List<Map<String, Object>> results) {
        SpotAnalysisResult result = new SpotAnalysisResult();
        result.setPoiId(poiId);
        result.setName(spotName);
        result.setCity(city);
        result.setTotalComments(comments.size());

        try {

        double totalSentiment = 0;
        double totalRating = 0;
        int positiveCount = 0;
        int neutralCount = 0;
        int negativeCount = 0;

        List<String> allPositiveKeywords = new ArrayList<>();
        List<String> allNegativeKeywords = new ArrayList<>();
        Map<String, Double> aspectSum = new HashMap<>();
        Map<String, Integer> aspectCount = new HashMap<>();
        Map<String, Integer> personaCount = new HashMap<>();
        List<String> coreComplaints = new ArrayList<>();
        List<String> highlightQuotes = new ArrayList<>();

        for (int i = 0; i < results.size(); i++) {
            Map<String, Object> r = results.get(i);

            // 情感得分
            Object sentimentObj = r.get("sentiment_score");
            double sentiment = sentimentObj instanceof Number ? ((Number) sentimentObj).doubleValue() : 0.5;
            totalSentiment += sentiment;

            // 分类
            String category = (String) r.get("category");
            if ("positive".equals(category)) positiveCount++;
            else if ("negative".equals(category)) negativeCount++;
            else neutralCount++;

            // 评分转换（情感0-1转5分制）
            totalRating += sentiment * 5;

            // 关键词
            if (r.get("positive_keywords") instanceof List) {
                allPositiveKeywords.addAll((List<String>) r.get("positive_keywords"));
            }
            if (r.get("negative_keywords") instanceof List) {
                allNegativeKeywords.addAll((List<String>) r.get("negative_keywords"));
            }

            // 维度评分
            if (r.get("aspect_scores") instanceof Map) {
                Map<String, Object> aspectScores = (Map<String, Object>) r.get("aspect_scores");
                for (Map.Entry<String, Object> entry : aspectScores.entrySet()) {
                    double score = entry.getValue() instanceof Number ? ((Number) entry.getValue()).doubleValue() : 0;
                    aspectSum.merge(entry.getKey(), score, Double::sum);
                    aspectCount.merge(entry.getKey(), 1, Integer::sum);
                }
            }

            // 用户画像
            String persona = (String) r.get("user_persona");
            if (persona != null && !persona.isEmpty()) {
                personaCount.merge(persona, 1, Integer::sum);
            }

            // 问题摘要（从所有评论中提取，过滤掉"无"和空值，最多取3条）
            String complaint = (String) r.get("core_complaint");
            if (complaint != null && !complaint.isEmpty() && !"无".equals(complaint) && coreComplaints.size() < 3) {
                coreComplaints.add(complaint);
            }

            // 代表性评论（取前5条，去重，过滤空值）
            if (highlightQuotes.size() < 5) {
                String quote = (String) r.get("highlight_quote");
                if (quote != null && !quote.isEmpty() && !highlightQuotes.contains(quote)) {
                    highlightQuotes.add(quote);
                }
            }
        }

        int count = results.size();
        result.setAvgSentiment(BigDecimal.valueOf(totalSentiment / count));
        result.setAvgRating(BigDecimal.valueOf(totalRating / count));
        result.setPositiveRatio(BigDecimal.valueOf(positiveCount * 100.0 / count));
        result.setNeutralRatio(BigDecimal.valueOf(neutralCount * 100.0 / count));
        result.setNegativeRatio(BigDecimal.valueOf(negativeCount * 100.0 / count));

        // 关键词去重并取前20
        Set<String> posSet = new HashSet<>(allPositiveKeywords);
        Set<String> negSet = new HashSet<>(allNegativeKeywords);
        List<String> posList = new ArrayList<>(posSet).subList(0, Math.min(20, posSet.size()));
        List<String> negList = new ArrayList<>(negSet).subList(0, Math.min(20, negSet.size()));
        result.setPositiveKeywords(objectMapper.writeValueAsString(posList));
        result.setNegativeKeywords(objectMapper.writeValueAsString(negList));

        // 维度评分平均
        Map<String, Double> aspectAvg = new HashMap<>();
        for (String key : aspectSum.keySet()) {
            aspectAvg.put(key, aspectSum.get(key) / aspectCount.get(key));
        }
        result.setAspectScores(objectMapper.writeValueAsString(aspectAvg));

        // 用户画像排序
        List<Map.Entry<String, Integer>> sortedPersonas = new ArrayList<>(personaCount.entrySet());
        sortedPersonas.sort((a, b) -> b.getValue() - a.getValue());
        List<String[]> personaList = new ArrayList<>();
        for (var entry : sortedPersonas) {
            personaList.add(new String[]{entry.getKey(), entry.getValue().toString()});
        }
        result.setUserPersonas(objectMapper.writeValueAsString(personaList));

        // 问题摘要：如果为空，添加默认条目
        if (coreComplaints.isEmpty()) {
            coreComplaints.add("分析结果：未发现突出问题");
        }
        result.setCoreComplaints(objectMapper.writeValueAsString(coreComplaints));

        // 代表性评论
        result.setHighlightQuotes(objectMapper.writeValueAsString(highlightQuotes));

        // 保存到数据库
        spotAnalysisResultMapper.upsert(result);

        return result;
        } catch (Exception e) {
            System.err.println("[聚合分析结果] JSON序列化失败: " + e.getMessage());
            return result;
        }
    }

    // 情感分析结果
    public List<SentimentResult> getAllSentimentResults() {
        return sentimentResultMapper.findAll();
    }

    public SentimentResult getSentimentResultById(Integer id) {
        return sentimentResultMapper.findById(id);
    }

    public SentimentResult getSentimentResultByPoiId(Long poiId) {
        return sentimentResultMapper.findByPoiId(poiId);
    }

    public List<SentimentResult> getSentimentResultsByCity(String city) {
        return sentimentResultMapper.findByCity(city);
    }

    public int getSentimentResultCount() {
        return sentimentResultMapper.count();
    }

    // 空间分析结果
    public List<SpatialResult> getAllSpatialResults() {
        return spatialResultMapper.findAll();
    }

    public SpatialResult getSpatialResultById(Integer id) {
        return spatialResultMapper.findById(id);
    }

    public List<SpatialResult> getSpatialResultsByProvince(String province) {
        return spatialResultMapper.findByProvince(province);
    }

    public int getSpatialResultCount() {
        return spatialResultMapper.count();
    }

    // 时间分析结果
    public List<TemporalResult> getAllTemporalResults() {
        return temporalResultMapper.findAll();
    }

    public TemporalResult getTemporalResultById(Integer id) {
        return temporalResultMapper.findById(id);
    }

    public List<TemporalResult> getTemporalResultsByTimeType(String timeType) {
        return temporalResultMapper.findByTimeType(timeType);
    }

    public int getTemporalResultCount() {
        return temporalResultMapper.count();
    }

    // 基础统计
    public List<BasicStats> getAllBasicStats() {
        return basicStatsMapper.findAll();
    }

    public BasicStats getBasicStatsById(Integer id) {
        return basicStatsMapper.findById(id);
    }

    public List<BasicStats> getBasicStatsByType(String statsType) {
        return basicStatsMapper.findByStatsType(statsType);
    }

    public BasicStats getBasicStatsByName(String statsName) {
        return basicStatsMapper.findByStatsName(statsName);
    }

    public int getBasicStatsCount() {
        return basicStatsMapper.count();
    }

    // 景点基础统计
    public SpotBasicStats getSpotBasicStats(Long poiId) {
        return spotBasicStatsMapper.findByPoiId(poiId);
    }

    // 单景点深度分析结果
    public List<SpotAnalysisResult> getAllSpotAnalysisResults() {
        return spotAnalysisResultMapper.findAll();
    }

    public SpotAnalysisResult getSpotAnalysisResultById(Integer id) {
        return spotAnalysisResultMapper.findById(id);
    }

    public SpotAnalysisResult getSpotAnalysisResultByPoiId(Long poiId) {
        return spotAnalysisResultMapper.findByPoiId(poiId);
    }

    public List<SpotAnalysisResult> getSpotAnalysisResultsByCity(String city) {
        return spotAnalysisResultMapper.findByCity(city);
    }

    public int getSpotAnalysisResultCount() {
        return spotAnalysisResultMapper.count();
    }

    // 清除指定景点的缓存分析结果
    public boolean clearSpotAnalysisCache(Long poiId) {
        try {
            int deleted = spotAnalysisResultMapper.deleteByPoiId(poiId);
            System.out.println("[清除缓存] 删除了 " + deleted + " 条记录，poiId=" + poiId);
            return deleted > 0;
        } catch (Exception e) {
            System.err.println("[清除缓存] 错误: " + e.getMessage());
            return false;
        }
    }
}
