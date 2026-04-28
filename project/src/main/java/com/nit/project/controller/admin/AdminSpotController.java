package com.nit.project.controller.admin;

import com.nit.project.common.Result;
import com.nit.project.entity.ScenicSpot;
import com.nit.project.service.ScenicSpotService;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.web.bind.annotation.*;

import java.math.BigDecimal;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

/**
 * 管理员景点管理控制器
 */
@RestController
@RequestMapping("/api/admin/spots")
@CrossOrigin(origins = "*")
public class AdminSpotController {

    @Autowired
    private ScenicSpotService scenicSpotService;

    /**
     * 获取景点列表（带分页）
     */
    @GetMapping
    @PreAuthorize("hasRole('ADMIN')")
    public Result<Map<String, Object>> getSpotList(
            @RequestParam(defaultValue = "1") Integer page,
            @RequestParam(defaultValue = "10") Integer size,
            @RequestParam(required = false) String keyword) {

        try {
            List<ScenicSpot> spots = scenicSpotService.getScenicSpotsByPage(page, size, keyword);
            int total = scenicSpotService.countByKeyword(keyword);

            // 为每个景点设置默认状态
            spots.forEach(spot -> {
                if (spot.getStatus() == null) {
                    spot.setStatus("active");
                }
            });

            Map<String, Object> result = new HashMap<>();
            result.put("list", spots);
            result.put("total", total);
            result.put("page", page);
            result.put("size", size);
            result.put("pages", (int) Math.ceil((double) total / size));

            return Result.success(result);
        } catch (Exception e) {
            return Result.error("查询景点列表失败: " + e.getMessage());
        }
    }

    /**
     * 获取景点详情
     */
    @GetMapping("/{id}")
    @PreAuthorize("hasRole('ADMIN')")
    public Result<ScenicSpot> getSpotDetail(@PathVariable Integer id) {
        try {
            ScenicSpot spot = scenicSpotService.getScenicSpotById(id);
            if (spot == null) {
                return Result.error(404, "景点不存在");
            }
            if (spot.getStatus() == null) {
                spot.setStatus("active");
            }
            return Result.success(spot);
        } catch (Exception e) {
            return Result.error("查询景点详情失败: " + e.getMessage());
        }
    }

    /**
     * 更新景点信息
     */
    @PutMapping("/{id}")
    @PreAuthorize("hasRole('ADMIN')")
    public Result<String> updateSpot(@PathVariable Integer id, @RequestBody ScenicSpot spotData) {
        try {
            ScenicSpot existingSpot = scenicSpotService.getScenicSpotById(id);
            if (existingSpot == null) {
                return Result.error(404, "景点不存在");
            }

            // 更新允许编辑的字段
            if (spotData.getName() != null) {
                existingSpot.setName(spotData.getName());
            }
            if (spotData.getLevel() != null) {
                existingSpot.setLevel(spotData.getLevel());
            }
            if (spotData.getRating() != null) {
                existingSpot.setRating(spotData.getRating());
            }
            if (spotData.getPrice() != null) {
                existingSpot.setPrice(spotData.getPrice());
            }
            if (spotData.getIsFree() != null) {
                existingSpot.setIsFree(spotData.getIsFree());
            }
            if (spotData.getOpeningHours() != null) {
                existingSpot.setOpeningHours(spotData.getOpeningHours());
            }
            if (spotData.getIntroduction() != null) {
                existingSpot.setIntroduction(spotData.getIntroduction());
            }

            existingSpot.setId(id);
            int rows = scenicSpotService.saveScenicSpot(existingSpot);
            if (rows > 0) {
                return Result.success("景点信息更新成功");
            } else {
                return Result.error("景点信息更新失败");
            }
        } catch (Exception e) {
            return Result.error("更新景点信息失败: " + e.getMessage());
        }
    }

    /**
     * 切换景点上下架状态
     */
    @PatchMapping("/{id}/status")
    @PreAuthorize("hasRole('ADMIN')")
    public Result<String> toggleSpotStatus(@PathVariable Integer id, @RequestBody Map<String, String> request) {
        try {
            ScenicSpot spot = scenicSpotService.getScenicSpotById(id);
            if (spot == null) {
                return Result.error(404, "景点不存在");
            }

            String status = request.get("status");
            if (status == null || (!status.equals("active") && !status.equals("inactive"))) {
                return Result.error(400, "无效的状态值");
            }

            int rows = scenicSpotService.updateStatus(id, status);
            if (rows > 0) {
                String actionText = "active".equals(status) ? "上架" : "下架";
                return Result.success("景点已" + actionText);
            } else {
                return Result.error("更新状态失败");
            }
        } catch (Exception e) {
            return Result.error("更新状态失败: " + e.getMessage());
        }
    }
}