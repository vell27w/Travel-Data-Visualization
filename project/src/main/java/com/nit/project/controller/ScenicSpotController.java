package com.nit.project.controller;

import com.nit.project.entity.ScenicSpot;
import com.nit.project.service.ScenicSpotService;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.HashMap;
import java.util.List;
import java.util.Map;

@RestController
@RequestMapping("/api/scenic-spots")
@CrossOrigin(origins = "*")
public class ScenicSpotController {

    @Autowired
    private ScenicSpotService scenicSpotService;

    @GetMapping
    public ResponseEntity<Map<String, Object>> getScenicSpots(
            @RequestParam(defaultValue = "1") int page,
            @RequestParam(defaultValue = "12") int size,
            @RequestParam(required = false) String keyword) {

        List<ScenicSpot> spots = scenicSpotService.getScenicSpotsByPage(page, size, keyword);
        int total = scenicSpotService.countByKeyword(keyword);

        Map<String, Object> result = new HashMap<>();
        result.put("code", 200);
        result.put("message", "success");
        result.put("data", Map.of(
            "list", spots,
            "total", total,
            "page", page,
            "size", size,
            "pages", (int) Math.ceil((double) total / size)
        ));
        return ResponseEntity.ok(result);
    }

    @GetMapping("/all")
    public ResponseEntity<Map<String, Object>> getAllScenicSpots() {
        List<ScenicSpot> spots = scenicSpotService.getAllScenicSpots();
        Map<String, Object> result = new HashMap<>();
        result.put("code", 200);
        result.put("message", "success");
        result.put("data", spots);
        result.put("total", spots.size());
        return ResponseEntity.ok(result);
    }

    @GetMapping("/{id}")
    public ResponseEntity<Map<String, Object>> getScenicSpotById(@PathVariable Integer id) {
        ScenicSpot spot = scenicSpotService.getScenicSpotById(id);
        Map<String, Object> result = new HashMap<>();
        if (spot != null) {
            result.put("code", 200);
            result.put("message", "success");
            result.put("data", spot);
        } else {
            result.put("code", 404);
            result.put("message", "Scenic spot not found");
        }
        return ResponseEntity.ok(result);
    }

    @GetMapping("/poi/{poiId}")
    public ResponseEntity<Map<String, Object>> getScenicSpotByPoiId(@PathVariable Long poiId) {
        ScenicSpot spot = scenicSpotService.getScenicSpotByPoiId(poiId);
        Map<String, Object> result = new HashMap<>();
        if (spot != null) {
            result.put("code", 200);
            result.put("message", "success");
            result.put("data", spot);
        } else {
            result.put("code", 404);
            result.put("message", "Scenic spot not found");
        }
        return ResponseEntity.ok(result);
    }

    @GetMapping("/city/{city}")
    public ResponseEntity<Map<String, Object>> getScenicSpotsByCity(@PathVariable String city) {
        List<ScenicSpot> spots = scenicSpotService.getScenicSpotsByCity(city);
        Map<String, Object> result = new HashMap<>();
        result.put("code", 200);
        result.put("message", "success");
        result.put("data", spots);
        result.put("total", spots.size());
        return ResponseEntity.ok(result);
    }

    @GetMapping("/province/{province}")
    public ResponseEntity<Map<String, Object>> getScenicSpotsByProvince(@PathVariable String province) {
        List<ScenicSpot> spots = scenicSpotService.getScenicSpotsByProvince(province);
        Map<String, Object> result = new HashMap<>();
        result.put("code", 200);
        result.put("message", "success");
        result.put("data", spots);
        result.put("total", spots.size());
        return ResponseEntity.ok(result);
    }

    @PostMapping
    public ResponseEntity<Map<String, Object>> addScenicSpot(@RequestBody ScenicSpot scenicSpot) {
        int rows = scenicSpotService.saveScenicSpot(scenicSpot);
        Map<String, Object> result = new HashMap<>();
        result.put("code", 200);
        result.put("message", "success");
        result.put("data", rows);
        return ResponseEntity.ok(result);
    }

    @PutMapping("/{id}")
    public ResponseEntity<Map<String, Object>> updateScenicSpot(@PathVariable Integer id, @RequestBody ScenicSpot scenicSpot) {
        scenicSpot.setId(id);
        int rows = scenicSpotService.saveScenicSpot(scenicSpot);
        Map<String, Object> result = new HashMap<>();
        result.put("code", 200);
        result.put("message", "success");
        result.put("data", rows);
        return ResponseEntity.ok(result);
    }

    @DeleteMapping("/{id}")
    public ResponseEntity<Map<String, Object>> deleteScenicSpot(@PathVariable Integer id) {
        int rows = scenicSpotService.deleteScenicSpot(id);
        Map<String, Object> result = new HashMap<>();
        result.put("code", 200);
        result.put("message", "success");
        result.put("data", rows);
        return ResponseEntity.ok(result);
    }

    @GetMapping("/count")
    public ResponseEntity<Map<String, Object>> getCount() {
        int count = scenicSpotService.getCount();
        Map<String, Object> result = new HashMap<>();
        result.put("code", 200);
        result.put("message", "success");
        result.put("data", count);
        return ResponseEntity.ok(result);
    }
}
