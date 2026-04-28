package com.nit.project.dto;

import lombok.Data;
import java.time.LocalDateTime;

/**
 * 用户数据传输对象（不包含敏感信息）
 */
@Data
public class UserDTO {

    private Integer id;
    private String username;
    private String email;
    private String role;
    private String avatar;
    private LocalDateTime createdAt;
    private LocalDateTime updatedAt;

    /**
     * 从User实体创建UserDTO
     */
    public static UserDTO fromEntity(com.nit.project.entity.User user) {
        if (user == null) {
            return null;
        }
        UserDTO dto = new UserDTO();
        dto.setId(user.getId());
        dto.setUsername(user.getUsername());
        dto.setEmail(user.getEmail());
        dto.setRole(user.getRole());
        dto.setAvatar(user.getAvatar());
        dto.setCreatedAt(user.getCreatedAt());
        dto.setUpdatedAt(user.getUpdatedAt());
        return dto;
    }
}