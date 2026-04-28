package com.nit.project.entity;

import lombok.Data;
import java.math.BigDecimal;
import java.time.LocalDateTime;

@Data
public class Comment {
    private Integer id;
    private Long poiId;
    private String userName;
    private BigDecimal userRating;
    private String content;
    private LocalDateTime publishTime;
    private Integer likeCount;
    private BigDecimal sentimentScore;
    private String sentimentLabel;
    private LocalDateTime createdAt;
}
