package com.nit.project.entity;

import lombok.Data;
import java.math.BigDecimal;
import java.time.LocalDateTime;

@Data
public class SpatialResult {
    private Integer id;
    private String city;
    private String province;
    private Integer spotCount;
    private BigDecimal latitude;
    private BigDecimal longitude;
    private BigDecimal avgRating;
    private BigDecimal avgPrice;
    private LocalDateTime createdAt;
}
