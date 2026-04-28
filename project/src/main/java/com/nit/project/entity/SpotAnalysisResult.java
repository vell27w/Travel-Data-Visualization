package com.nit.project.entity;

import com.fasterxml.jackson.annotation.JsonProperty;
import java.math.BigDecimal;

public class SpotAnalysisResult {
    private Integer id;

    @JsonProperty("poiId")
    private Long poiId;

    private String name;
    private String city;
    private Integer totalComments;
    private BigDecimal avgRating;
    private Integer rating5Count;
    private Integer rating4Count;
    private Integer rating3Count;
    private Integer rating2Count;
    private Integer rating1Count;
    private BigDecimal avgSentiment;
    private BigDecimal positiveRatio;
    private BigDecimal negativeRatio;
    private BigDecimal neutralRatio;
    private String positiveKeywords;
    private String negativeKeywords;
    private String keywords;
    private String yearlyDistribution;
    private String monthlyDistribution;
    private String aspectScores;
    private String userPersonas;
    private String coreComplaints;
    private String highlightQuotes;
    private String createdAt;

    // Getters and Setters
    public Integer getId() { return id; }
    public void setId(Integer id) { this.id = id; }

    public Long getPoiId() { return poiId; }
    public void setPoiId(Long poiId) { this.poiId = poiId; }

    public String getName() { return name; }
    public void setName(String name) { this.name = name; }

    public String getCity() { return city; }
    public void setCity(String city) { this.city = city; }

    public Integer getTotalComments() { return totalComments; }
    public void setTotalComments(Integer totalComments) { this.totalComments = totalComments; }

    public BigDecimal getAvgRating() { return avgRating; }
    public void setAvgRating(BigDecimal avgRating) { this.avgRating = avgRating; }

    public Integer getRating5Count() { return rating5Count; }
    public void setRating5Count(Integer rating5Count) { this.rating5Count = rating5Count; }

    public Integer getRating4Count() { return rating4Count; }
    public void setRating4Count(Integer rating4Count) { this.rating4Count = rating4Count; }

    public Integer getRating3Count() { return rating3Count; }
    public void setRating3Count(Integer rating3Count) { this.rating3Count = rating3Count; }

    public Integer getRating2Count() { return rating2Count; }
    public void setRating2Count(Integer rating2Count) { this.rating2Count = rating2Count; }

    public Integer getRating1Count() { return rating1Count; }
    public void setRating1Count(Integer rating1Count) { this.rating1Count = rating1Count; }

    public BigDecimal getAvgSentiment() { return avgSentiment; }
    public void setAvgSentiment(BigDecimal avgSentiment) { this.avgSentiment = avgSentiment; }

    public BigDecimal getPositiveRatio() { return positiveRatio; }
    public void setPositiveRatio(BigDecimal positiveRatio) { this.positiveRatio = positiveRatio; }

    public BigDecimal getNegativeRatio() { return negativeRatio; }
    public void setNegativeRatio(BigDecimal negativeRatio) { this.negativeRatio = negativeRatio; }

    public BigDecimal getNeutralRatio() { return neutralRatio; }
    public void setNeutralRatio(BigDecimal neutralRatio) { this.neutralRatio = neutralRatio; }

    public String getPositiveKeywords() { return positiveKeywords; }
    public void setPositiveKeywords(String positiveKeywords) { this.positiveKeywords = positiveKeywords; }

    public String getNegativeKeywords() { return negativeKeywords; }
    public void setNegativeKeywords(String negativeKeywords) { this.negativeKeywords = negativeKeywords; }

    public String getKeywords() { return keywords; }
    public void setKeywords(String keywords) { this.keywords = keywords; }

    public String getYearlyDistribution() { return yearlyDistribution; }
    public void setYearlyDistribution(String yearlyDistribution) { this.yearlyDistribution = yearlyDistribution; }

    public String getMonthlyDistribution() { return monthlyDistribution; }
    public void setMonthlyDistribution(String monthlyDistribution) { this.monthlyDistribution = monthlyDistribution; }

    public String getAspectScores() { return aspectScores; }
    public void setAspectScores(String aspectScores) { this.aspectScores = aspectScores; }

    public String getUserPersonas() { return userPersonas; }
    public void setUserPersonas(String userPersonas) { this.userPersonas = userPersonas; }

    public String getCoreComplaints() { return coreComplaints; }
    public void setCoreComplaints(String coreComplaints) { this.coreComplaints = coreComplaints; }

    public String getHighlightQuotes() { return highlightQuotes; }
    public void setHighlightQuotes(String highlightQuotes) { this.highlightQuotes = highlightQuotes; }

    public String getCreatedAt() { return createdAt; }
    public void setCreatedAt(String createdAt) { this.createdAt = createdAt; }
}
