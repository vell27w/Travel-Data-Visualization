package com.nit.project.controller;

import com.nit.project.entity.ScenicSpot;
import com.nit.project.entity.User;
import com.nit.project.service.FavoriteService;
import com.nit.project.service.HistoryService;
import com.nit.project.service.UserService;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import jakarta.servlet.http.HttpServletRequest;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

@RestController
@RequestMapping("/api/user")
@CrossOrigin(origins = "*")
public class UserController {

    @Autowired
    private UserService userService;

    @Autowired
    private FavoriteService favoriteService;

    @Autowired
    private HistoryService historyService;

    private Integer getCurrentUserId() {
        try {
            var requestAttr = org.springframework.web.context.request.RequestContextHolder.getRequestAttributes();
            if (requestAttr == null) return null;

            HttpServletRequest request = ((org.springframework.web.context.request.ServletRequestAttributes) requestAttr).getRequest();

            Object userIdAttr = request.getAttribute("userId");
            if (userIdAttr != null) {
                return (Integer) userIdAttr;
            }

            // 方法2: 从Authorization header解析
            String authHeader = request.getHeader("Authorization");
            if (authHeader != null && authHeader.startsWith("Bearer ")) {
                String token = authHeader.substring(7);
                io.jsonwebtoken.Claims claims = io.jsonwebtoken.Jwts.parser()
                    .verifyWith(io.jsonwebtoken.security.Keys.hmacShaKeyFor(
                        "mySecretKeyForJWTTokenGeneration12345678901234567890".getBytes()))
                    .build()
                    .parseSignedClaims(token)
                    .getPayload();
                return claims.get("userId", Integer.class);
            }
        } catch (Exception e) {
            System.out.println("Error parsing token: " + e.getMessage());
        }
        return null;
    }

    @GetMapping("/info")
    public ResponseEntity<Map<String, Object>> getUserInfo() {
        Integer userId = getCurrentUserId();
        if (userId == null) {
            return ResponseEntity.ok(Map.of("code", 401, "message", "未登录"));
        }
        Map<String, Object> result = new HashMap<>();
        User user = userService.findById(userId);
        if (user != null) {
            result.put("code", 200);
            result.put("data", Map.of(
                "userId", user.getId(),
                "username", user.getUsername(),
                "email", user.getEmail() != null ? user.getEmail() : "",
                "role", user.getRole(),
                "avatar", user.getAvatar() != null ? user.getAvatar() : "",
                "createdAt", user.getCreatedAt()
            ));
        } else {
            result.put("code", 404);
            result.put("message", "用户不存在");
        }
        return ResponseEntity.ok(result);
    }

    @GetMapping("/favorites")
    public ResponseEntity<Map<String, Object>> getFavorites() {
        Integer userId = getCurrentUserId();
        if (userId == null) {
            return ResponseEntity.ok(Map.of("code", 401, "message", "未登录"));
        }
        Map<String, Object> result = new HashMap<>();
        List<ScenicSpot> favorites = favoriteService.getFavoritesByUserId(userId);
        result.put("code", 200);
        result.put("data", favorites);
        return ResponseEntity.ok(result);
    }

    @PostMapping("/favorites/{poiId}")
    public ResponseEntity<Map<String, Object>> addFavorite(@PathVariable Long poiId) {
        Integer userId = getCurrentUserId();
        if (userId == null) {
            return ResponseEntity.ok(Map.of("code", 401, "message", "未登录"));
        }
        Map<String, Object> result = new HashMap<>();

        if (favoriteService.isFavorited(userId, poiId)) {
            result.put("code", 400);
            result.put("message", "已经收藏过");
            return ResponseEntity.ok(result);
        }

        int rows = favoriteService.addFavorite(userId, poiId);
        result.put("code", rows > 0 ? 200 : 500);
        result.put("message", rows > 0 ? "收藏成功" : "收藏失败");
        return ResponseEntity.ok(result);
    }

    @DeleteMapping("/favorites/{poiId}")
    public ResponseEntity<Map<String, Object>> removeFavorite(@PathVariable Long poiId) {
        Integer userId = getCurrentUserId();
        if (userId == null) {
            return ResponseEntity.ok(Map.of("code", 401, "message", "未登录"));
        }
        Map<String, Object> result = new HashMap<>();
        int rows = favoriteService.removeFavorite(userId, poiId);
        result.put("code", rows > 0 ? 200 : 500);
        result.put("message", rows > 0 ? "取消收藏成功" : "取消收藏失败");
        return ResponseEntity.ok(result);
    }

    @GetMapping("/favorites/check/{poiId}")
    public ResponseEntity<Map<String, Object>> checkFavorite(@PathVariable Long poiId) {
        Integer userId = getCurrentUserId();
        if (userId == null) {
            return ResponseEntity.ok(Map.of("code", 401, "message", "未登录"));
        }
        Map<String, Object> result = new HashMap<>();
        boolean isFavorited = favoriteService.isFavorited(userId, poiId);
        result.put("code", 200);
        result.put("data", isFavorited);
        return ResponseEntity.ok(result);
    }

    @GetMapping("/history")
    public ResponseEntity<Map<String, Object>> getHistory(@RequestParam(defaultValue = "20") Integer limit) {
        Integer userId = getCurrentUserId();
        if (userId == null) {
            return ResponseEntity.ok(Map.of("code", 401, "message", "未登录"));
        }
        Map<String, Object> result = new HashMap<>();
        List<ScenicSpot> history = historyService.getRecentHistory(userId, limit);
        result.put("code", 200);
        result.put("data", history);
        return ResponseEntity.ok(result);
    }

    @PostMapping("/history/{poiId}")
    public ResponseEntity<Map<String, Object>> addHistory(
            @PathVariable Long poiId,
            @RequestParam(defaultValue = "view") String actionType) {
        Integer userId = getCurrentUserId();
        if (userId == null) {
            return ResponseEntity.ok(Map.of("code", 401, "message", "未登录"));
        }
        Map<String, Object> result = new HashMap<>();
        int rows = historyService.addHistory(userId, poiId, actionType);
        result.put("code", rows > 0 ? 200 : 500);
        return ResponseEntity.ok(result);
    }

    @DeleteMapping("/history")
    public ResponseEntity<Map<String, Object>> clearHistory() {
        Integer userId = getCurrentUserId();
        if (userId == null) {
            return ResponseEntity.ok(Map.of("code", 401, "message", "未登录"));
        }
        Map<String, Object> result = new HashMap<>();
        historyService.clearHistory(userId);
        result.put("code", 200);
        return ResponseEntity.ok(result);
    }
}
