package com.nit.project.entity;

import lombok.Data;
import java.math.BigDecimal;
import java.time.LocalDateTime;

@Data
public class TemporalResult {
    private Integer id;
    private String timeType;
    private Integer timeValue;
    private Integer commentCount;
    private BigDecimal avgRating;
    private BigDecimal avgSentiment;
    private LocalDateTime createdAt;
}
