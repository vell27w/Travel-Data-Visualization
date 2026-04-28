package com.nit.project.service;

import com.nit.project.entity.RecommendConfig;
import com.nit.project.entity.ScenicSpot;
import com.nit.project.entity.AlsModelStatus;
import com.nit.project.mapper.RecommendConfigMapper;
import com.nit.project.mapper.ScenicSpotMapper;
import com.nit.project.mapper.AlsModelStatusMapper;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.io.File;
import java.time.LocalDateTime;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

@Service
public class RecommendManageService {

    @Autowired
    private RecommendConfigMapper configMapper;

    @Autowired
    private ScenicSpotMapper scenicSpotMapper;

    @Autowired
    private AlsModelStatusMapper modelStatusMapper;

    /**
     * 获取权重配置
     */
    public Map<String, String> getWeights() {
        List<RecommendConfig> configs = configMapper.findAll();
        Map<String, String> weights = new HashMap<>();
        for (RecommendConfig config : configs) {
            weights.put(config.getConfigKey(), config.getConfigValue());
        }
        return weights;
    }

    /**
     * 更新权重配置
     */
    @Transactional
    public void updateWeights(double ratingWeight, double countWeight) {
        configMapper.updateValue("rating_weight", String.valueOf(ratingWeight));
        configMapper.updateValue("count_weight", String.valueOf(countWeight));
    }

    /**
     * 获取景点列表（用于干预）
     */
    public List<ScenicSpot> getSpotList(Integer status, Integer page, Integer pageSize) {
        Integer offset = (page - 1) * pageSize;
        return scenicSpotMapper.findByRecommendStatus(status, pageSize, offset);
    }

    /**
     * 获取景点总数
     */
    public int getSpotCount(Integer status) {
        return scenicSpotMapper.countByRecommendStatus(status);
    }

    /**
     * 更新景点推荐状态
     */
    @Transactional
    public void updateSpotStatus(Long poiId, Integer status) {
        scenicSpotMapper.updateRecommendStatus(poiId, status);
    }

    /**
     * 获取模型状态
     */
    public AlsModelStatus getModelStatus() {
        return modelStatusMapper.findLatest();
    }

    /**
     * 触发模型训练
     */
    @Transactional
    public void triggerModelTraining() throws Exception {
        // 先记录启动状态
        AlsModelStatus status = new AlsModelStatus();
        status.setStatus("running");
        status.setLastRunTime(LocalDateTime.now());
        status.setUserCoverage(0);
        status.setMatrixSize(0);
        modelStatusMapper.insert(status);

        // 使用正确的项目根目录路径
        File recommendationDir = new File("C:/Users/alexrit/Desktop/毕业设计/recommendation");

        // 构建Python脚本路径
        File scriptFile = new File(recommendationDir, "als_trainer.py");
        if (!scriptFile.exists()) {
            scriptFile = new File("C:/Users/alexrit/Desktop/毕业设计/recommendation/als_trainer.py");
        }

        try {
            ProcessBuilder pb;
            if (System.getProperty("os.name").toLowerCase().contains("windows")) {
                pb = new ProcessBuilder("cmd", "/c", "start", "python", "-c",
                    "import sys; sys.path.insert(0, r'C:/Users/alexrit/Desktop/毕业设计'); " +
                    "from recommendation.als_trainer import train_and_save; train_and_save()");
            } else {
                pb = new ProcessBuilder("python3", "-c", "...");
            }
            pb.directory(new File("C:/Users/alexrit/Desktop/毕业设计"));
            pb.redirectErrorStream(true);
            Process process = pb.start();

            System.out.println("ALS训练已启动");
        } catch (Exception e) {
            // 更新状态为失败
            updateModelStatusOnError("failed");
            throw new RuntimeException("启动训练失败: " + e.getMessage());
        }
    }

    private void updateModelStatusOnError(String status) {
        AlsModelStatus s = modelStatusMapper.findLatest();
        if (s != null) {
            s.setStatus(status);
            modelStatusMapper.updateLatest(s);
        }
    }

    /**
     * 获取评分权重
     */
    public double getRatingWeight() {
        RecommendConfig config = configMapper.findByKey("rating_weight");
        if (config != null) {
            return Double.parseDouble(config.getConfigValue());
        }
        return 0.4;
    }

    /**
     * 获取评论数权重
     */
    public double getCountWeight() {
        RecommendConfig config = configMapper.findByKey("count_weight");
        if (config != null) {
            return Double.parseDouble(config.getConfigValue());
        }
        return 0.6;
    }
}