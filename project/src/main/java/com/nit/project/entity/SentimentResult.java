package com.nit.project.entity;

import lombok.Data;
import java.math.BigDecimal;
import java.time.LocalDateTime;

@Data
public class SentimentResult {
    private Integer id;
    private Long poiId;
    private String name;
    private String city;
    private Integer commentCount;
    private BigDecimal avgSentiment;
    private BigDecimal avgUserRating;
    private BigDecimal positiveRatio;
    private BigDecimal negativeRatio;
    private BigDecimal neutralRatio;
    private LocalDateTime createdAt;
}
