package com.nit.project.entity;

import lombok.Data;
import java.time.LocalDateTime;

@Data
public class History {
    private Integer id;
    private Integer userId;
    private Long poiId;
    private String actionType;
    private LocalDateTime createdAt;
}
