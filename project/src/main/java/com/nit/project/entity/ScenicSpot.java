package com.nit.project.entity;

import lombok.Data;
import java.math.BigDecimal;
import java.time.LocalDateTime;

@Data
public class ScenicSpot {
    private Integer id;
    private Long poiId;
    private String name;
    private String city;
    private String province;
    private BigDecimal rating;
    private Integer reviewCount;
    private BigDecimal price;
    private Boolean isFree;
    private String level;
    private String area;
    private BigDecimal latitude;
    private BigDecimal longitude;
    private String introduction;
    private String openingHours;
    private String address;
    private String tags;
    private String imageUrl;  // 封面图片URL
    private String status;    // 状态: active=上架, inactive=下架
    private LocalDateTime createdAt;
    private Integer recommendStatus; // 推荐状态: 0正常, 1置顶, -1拉黑
}
