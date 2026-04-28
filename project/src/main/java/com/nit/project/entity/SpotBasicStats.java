package com.nit.project.entity;

import lombok.Data;
import java.math.BigDecimal;
import java.time.LocalDateTime;

@Data
public class SpotBasicStats {
    private Integer id;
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
    private BigDecimal neutralRatio;
    private BigDecimal negativeRatio;
    private String yearlyDistribution;
    private String monthlyDistribution;
    private LocalDateTime createdAt;
}