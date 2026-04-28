package com.nit.project.service;

import com.nit.project.entity.ScenicSpot;
import com.nit.project.entity.UserRecommendation;
import com.nit.project.mapper.HistoryMapper;
import com.nit.project.mapper.UserRecommendationMapper;
import com.nit.project.mapper.ScenicSpotMapper;
import com.nit.project.mapper.FavoriteMapper;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.stereotype.Service;
import java.util.ArrayList;
import java.util.List;

@Service
public class RecommendationService {

    @Autowired
    private ScenicSpotMapper scenicSpotMapper;

    @Autowired
    private UserRecommendationMapper userRecommendationMapper;

    @Autowired
    private HistoryMapper historyMapper;

    @Autowired
    private FavoriteMapper favoriteMapper;

    @Autowired
    private RecommendManageService recommendManageService;

    /**
     * 获取热门景点推荐（基础层）
     * 评分公式: review_count * countWeight + rating * ratingWeight
     * 支持动态权重配置和人工干预
     */
    public List<ScenicSpot> getHotSpots(String city, Integer limit) {
        if (limit == null || limit <= 0) {
            limit = 10;
        }
        // 获取动态权重配置
        double ratingWeight = recommendManageService.getRatingWeight();
        double countWeight = recommendManageService.getCountWeight();
        return scenicSpotMapper.findHotSpots(city, limit, countWeight, ratingWeight);
    }

    /**
     * 获取个性化推荐（核心层）
     * 检查用户是否有收藏/历史记录
     * - 有行为：返回user_recommendations表中的推荐结果
     * - 无行为：返回热门推荐（冷启动解决方案）
     */
    public List<ScenicSpot> getPersonalizedRecommendations(Integer userId, Integer limit) {
        if (limit == null || limit <= 0) {
            limit = 10;
        }
        if (userId == null) {
            return getHotSpots(null, limit);
        }

        boolean hasBehavior = hasUserBehavior(userId);
        if (!hasBehavior) {
            return getHotSpots(null, limit);
        }

        List<UserRecommendation> recs = userRecommendationMapper.findByUserId(userId, limit);
        if (recs == null || recs.isEmpty()) {
            return getHotSpots(null, limit);
        }

        List<ScenicSpot> results = new ArrayList<>();
        for (UserRecommendation rec : recs) {
            ScenicSpot spot = scenicSpotMapper.findByPoiId(rec.getPoiId());
            if (spot != null) {
                results.add(spot);
            }
        }

        if (results.size() < limit) {
            List<ScenicSpot> hotSpots = getHotSpots(null, limit);
            for (ScenicSpot spot : hotSpots) {
                boolean exists = results.stream().anyMatch(s -> s.getPoiId().equals(spot.getPoiId()));
                if (!exists && results.size() < limit) {
                    results.add(spot);
                }
            }
        }

        return results;
    }

    /**
     * 检查用户是否有收藏或浏览记录
     */
    private boolean hasUserBehavior(Integer userId) {
        List<?> favorites = favoriteMapper.findByUserId(userId);
        if (favorites != null && !favorites.isEmpty()) {
            return true;
        }
        List<?> history = historyMapper.findByUserId(userId);
        return history != null && !history.isEmpty();
    }

    /**
     * 刷新推荐结果（用于手动触发或定时任务）
     * 注意：这里只清理旧数据，实际ALS计算由Python脚本完成
     */
    public void refreshRecommendations(Integer userId) {
        if (userId != null) {
            userRecommendationMapper.deleteByUserId(userId);
        }
    }
}