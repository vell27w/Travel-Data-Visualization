package com.nit.project.controller;

import com.nit.project.config.SecurityConfig;
import com.nit.project.entity.User;
import com.nit.project.service.UserService;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.ResponseEntity;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.web.bind.annotation.*;

import java.util.HashMap;
import java.util.Map;

@RestController
@RequestMapping("/api/auth")
@CrossOrigin(origins = "*")
public class AuthController {

    @Autowired
    private UserService userService;

    @Autowired
    private PasswordEncoder passwordEncoder;

    @Autowired
    private SecurityConfig securityConfig;

    @PostMapping("/register")
    public ResponseEntity<Map<String, Object>> register(@RequestBody User user) {
        Map<String, Object> result = new HashMap<>();

        // 检查用户名是否已存在
        if (userService.findByUsername(user.getUsername()) != null) {
            result.put("code", 400);
            result.put("message", "用户名已存在");
            return ResponseEntity.ok(result);
        }

        // 加密密码
        user.setPassword(passwordEncoder.encode(user.getPassword()));
        user.setRole("user");

        int rows = userService.saveUser(user);
        if (rows > 0) {
            result.put("code", 200);
            result.put("message", "注册成功");
        } else {
            result.put("code", 500);
            result.put("message", "注册失败");
        }
        return ResponseEntity.ok(result);
    }

    @PostMapping("/login")
    public ResponseEntity<Map<String, Object>> login(@RequestBody Map<String, String> loginData) {
        Map<String, Object> result = new HashMap<>();

        String username = loginData.get("username");
        String password = loginData.get("password");

        User user = userService.findByUsername(username);
        if (user == null) {
            result.put("code", 401);
            result.put("message", "用户名或密码错误");
            return ResponseEntity.ok(result);
        }

        if (!passwordEncoder.matches(password, user.getPassword())) {
            result.put("code", 401);
            result.put("message", "用户名或密码错误");
            return ResponseEntity.ok(result);
        }

        // 生成Token
        String token = securityConfig.generateToken(user.getId(), user.getUsername(), user.getRole());

        result.put("code", 200);
        result.put("message", "登录成功");
        result.put("data", Map.of(
            "token", token,
            "userId", user.getId(),
            "username", user.getUsername(),
            "role", user.getRole(),
            "avatar", user.getAvatar() != null ? user.getAvatar() : ""
        ));
        return ResponseEntity.ok(result);
    }
}
