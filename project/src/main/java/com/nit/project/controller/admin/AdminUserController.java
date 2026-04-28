package com.nit.project.controller.admin;

import com.nit.project.common.Result;
import com.nit.project.dto.UserDTO;
import com.nit.project.entity.User;
import com.nit.project.mapper.UserMapper;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.web.bind.annotation.*;

import java.util.List;
import java.util.Map;
import java.util.stream.Collectors;

/**
 * 管理员用户管理控制器
 */
@RestController
@RequestMapping("/api/admin/users")
@CrossOrigin(origins = "*")
public class AdminUserController {

    @Autowired
    private UserMapper userMapper;

    /**
     * 获取用户列表（带分页）
     */
    @GetMapping
    @PreAuthorize("hasRole('ADMIN')")
    public Result<Map<String, Object>> getUserList(
            @RequestParam(defaultValue = "1") Integer page,
            @RequestParam(defaultValue = "10") Integer size) {

        try {
            // 计算偏移量
            int offset = (page - 1) * size;

            // 查询数据
            List<User> users = userMapper.findByPage(offset, size);
            Integer total = userMapper.countAll();

            // 转换为DTO
            List<UserDTO> userDTOs = users.stream()
                    .map(UserDTO::fromEntity)
                    .collect(Collectors.toList());

            // 返回结果
            return Result.success(Map.of(
                "list", userDTOs,
                "total", total,
                "page", page,
                "size", size,
                "pages", (int) Math.ceil((double) total / size)
            ));
        } catch (Exception e) {
            return Result.error("查询用户列表失败: " + e.getMessage());
        }
    }

    /**
     * 获取用户详情
     */
    @GetMapping("/{id}")
    @PreAuthorize("hasRole('ADMIN')")
    public Result<UserDTO> getUserDetail(@PathVariable Integer id) {
        try {
            User user = userMapper.findById(id);
            if (user == null) {
                return Result.error(404, "用户不存在");
            }
            return Result.success(UserDTO.fromEntity(user));
        } catch (Exception e) {
            return Result.error("查询用户详情失败: " + e.getMessage());
        }
    }

    /**
     * 更新用户信息
     */
    @PutMapping("/{id}")
    @PreAuthorize("hasRole('ADMIN')")
    public Result<String> updateUser(@PathVariable Integer id, @RequestBody UserDTO userDTO) {
        try {
            // 检查用户是否存在
            User existingUser = userMapper.findById(id);
            if (existingUser == null) {
                return Result.error(404, "用户不存在");
            }

            // 更新用户信息（仅更新允许的字段）
            existingUser.setEmail(userDTO.getEmail());
            existingUser.setRole(userDTO.getRole());
            existingUser.setAvatar(userDTO.getAvatar());

            int rows = userMapper.update(existingUser);
            if (rows > 0) {
                return Result.success("用户信息更新成功");
            } else {
                return Result.error("用户信息更新失败");
            }
        } catch (Exception e) {
            return Result.error("更新用户信息失败: " + e.getMessage());
        }
    }

    /**
     * 删除用户
     */
    @DeleteMapping("/{id}")
    @PreAuthorize("hasRole('ADMIN')")
    public Result<String> deleteUser(@PathVariable Integer id) {
        try {
            // 检查用户是否存在
            User user = userMapper.findById(id);
            if (user == null) {
                return Result.error(404, "用户不存在");
            }

            // 防止删除自己（可选）
            // 这里可以添加业务逻辑检查

            int rows = userMapper.deleteById(id);
            if (rows > 0) {
                return Result.success("用户删除成功");
            } else {
                return Result.error("用户删除失败");
            }
        } catch (Exception e) {
            return Result.error("删除用户失败: " + e.getMessage());
        }
    }
}