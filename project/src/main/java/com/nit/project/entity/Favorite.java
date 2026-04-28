package com.nit.project.entity;

import lombok.Data;
import java.time.LocalDateTime;

@Data
public class Favorite {
    private Integer id;
    private Integer userId;
    private Long poiId;
    private LocalDateTime createdAt;
}
