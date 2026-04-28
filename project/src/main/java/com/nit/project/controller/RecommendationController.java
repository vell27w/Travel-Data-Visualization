package com.nit.project.controller;

import com.nit.project.entity.ScenicSpot;
import com.nit.project.service.RecommendationService;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import jakarta.servlet.http.HttpServletRequest;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

@RestController
@RequestMapping("/api/recommend")
@CrossOrigin(origins = "*")
public class RecommendationController {

    @Autowired
    private RecommendationService recommendationService;

    private Integer getCurrentUserId() {
        try {
            var requestAttr = org.springframework.web.context.request.RequestContextHolder.getRequestAttributes();
            if (requestAttr == null) {
                return null;
            }

            HttpServletRequest request = ((org.springframework.web.context.request.ServletRequestAttributes) requestAttr).getRequest();

            Object userIdAttr = request.getAttribute("userId");
            if (userIdAttr != null) {
                return (Integer) userIdAttr;
            }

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

    @GetMapping("/hot")
    public ResponseEntity<Map<String, Object>> getHotSpots(
            @RequestParam(required = false) String city,
            @RequestParam(defaultValue = "10") Integer limit) {
        Map<String, Object> result = new HashMap<>();
        List<ScenicSpot> spots = recommendationService.getHotSpots(city, limit);
        result.put("code", 200);
        result.put("data", spots);
        return ResponseEntity.ok(result);
    }

    @GetMapping("/personalized")
    public ResponseEntity<Map<String, Object>> getPersonalized(
            @RequestParam(required = false) Integer userId,
            @RequestParam(defaultValue = "10") Integer limit) {
        Map<String, Object> result = new HashMap<>();
        // 优先使用请求参数中的userId，否则从token解析
        Integer actualUserId = userId;
        if (actualUserId == null) {
            actualUserId = getCurrentUserId();
        }
        List<ScenicSpot> spots = recommendationService.getPersonalizedRecommendations(actualUserId, limit);
        result.put("code", 200);
        result.put("data", spots);
        return ResponseEntity.ok(result);
    }

    @PostMapping("/refresh")
    public ResponseEntity<Map<String, Object>> refreshRecommendations() {
        Integer userId = getCurrentUserId();
        Map<String, Object> result = new HashMap<>();
        recommendationService.refreshRecommendations(userId);
        result.put("code", 200);
        result.put("message", "推荐结果已刷新，请稍后查询");
        return ResponseEntity.ok(result);
    }

    @GetMapping("/status")
    public ResponseEntity<Map<String, Object>> getStatus() {
        Map<String, Object> result = new HashMap<>();
        result.put("code", 200);
        result.put("data", Map.of(
            "hotSpots", "available",
            "personalized", "available",
            "lastUpdate", "2024-01-01 00:00:00"
        ));
        return ResponseEntity.ok(result);
    }
}