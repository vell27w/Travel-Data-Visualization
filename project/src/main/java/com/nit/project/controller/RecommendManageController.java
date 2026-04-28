package com.nit.project.controller;

import com.nit.project.entity.ScenicSpot;
import com.nit.project.entity.AlsModelStatus;
import com.nit.project.service.RecommendManageService;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.HashMap;
import java.util.List;
import java.util.Map;

@RestController
@RequestMapping("/api/admin/recommend")
@CrossOrigin(origins = "*")
public class RecommendManageController {

    @Autowired
    private RecommendManageService recommendManageService;

    /**
     * 获取权重配置
     */
    @GetMapping("/config")
    public ResponseEntity<Map<String, Object>> getConfig() {
        Map<String, String> weights = recommendManageService.getWeights();
        Map<String, Object> result = new HashMap<>();
        result.put("code", 200);
        result.put("data", weights);
        return ResponseEntity.ok(result);
    }

    /**
     * 更新权重配置
     */
    @PutMapping("/config")
    public ResponseEntity<Map<String, Object>> updateConfig(@RequestBody Map<String, Double> config) {
        Double ratingWeight = config.get("ratingWeight");
        Double countWeight = config.get("countWeight");
        recommendManageService.updateWeights(ratingWeight, countWeight);

        Map<String, Object> result = new HashMap<>();
        result.put("code", 200);
        result.put("message", "权重配置更新成功");
        return ResponseEntity.ok(result);
    }

    /**
     * 获取景点列表（用于干预）
     */
    @GetMapping("/spots")
    public ResponseEntity<Map<String, Object>> getSpots(
            @RequestParam(required = false) Integer status,
            @RequestParam(defaultValue = "1") Integer page,
            @RequestParam(defaultValue = "10") Integer pageSize) {
        List<ScenicSpot> spots = recommendManageService.getSpotList(status, page, pageSize);
        int total = recommendManageService.getSpotCount(status);

        Map<String, Object> result = new HashMap<>();
        result.put("code", 200);
        result.put("data", Map.of(
                "list", spots,
                "total", total,
                "page", page,
                "pageSize", pageSize
        ));
        return ResponseEntity.ok(result);
    }

    /**
     * 更新景点推荐状态
     */
    @PutMapping("/spots/{poiId}/status")
    public ResponseEntity<Map<String, Object>> updateSpotStatus(
            @PathVariable Long poiId,
            @RequestBody Map<String, Integer> body) {
        Integer status = body.get("status");
        recommendManageService.updateSpotStatus(poiId, status);

        Map<String, Object> result = new HashMap<>();
        result.put("code", 200);
        result.put("message", "景点状态更新成功");
        return ResponseEntity.ok(result);
    }

    /**
     * 获取模型状态
     */
    @GetMapping("/model/status")
    public ResponseEntity<Map<String, Object>> getModelStatus() {
        AlsModelStatus modelStatus = recommendManageService.getModelStatus();
        Map<String, Object> result = new HashMap<>();
        result.put("code", 200);
        result.put("data", modelStatus);
        return ResponseEntity.ok(result);
    }

    /**
     * 触发模型训练
     */
    @PostMapping("/model/train")
    public ResponseEntity<Map<String, Object>> triggerTrain() {
        Map<String, Object> result = new HashMap<>();
        try {
            recommendManageService.triggerModelTraining();
            result.put("code", 200);
            result.put("message", "模型训练已启动");
        } catch (Exception e) {
            result.put("code", 500);
            result.put("message", "启动训练失败: " + e.getMessage());
            return ResponseEntity.status(500).body(result);
        }
        return ResponseEntity.ok(result);
    }
}