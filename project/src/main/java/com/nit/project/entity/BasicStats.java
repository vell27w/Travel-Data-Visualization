package com.nit.project.entity;

import lombok.Data;
import java.time.LocalDateTime;

@Data
public class BasicStats {
    private Integer id;
    private String statsType;
    private String statsName;
    private String statsValue;
    private LocalDateTime createdAt;
}
