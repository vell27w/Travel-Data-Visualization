package com.nit.project.service;

import com.nit.project.entity.History;
import com.nit.project.entity.ScenicSpot;
import com.nit.project.mapper.HistoryMapper;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.stereotype.Service;
import java.util.List;

@Service
public class HistoryService {

    @Autowired
    private HistoryMapper historyMapper;

    public List<ScenicSpot> getHistoryByUserId(Integer userId) {
        return historyMapper.findByUserId(userId);
    }

    public List<ScenicSpot> getRecentHistory(Integer userId, Integer limit) {
        return historyMapper.findRecentByUserId(userId, limit);
    }

    public int addHistory(Integer userId, Long poiId, String actionType) {
        History history = new History();
        history.setUserId(userId);
        history.setPoiId(poiId);
        history.setActionType(actionType);
        int inserted = historyMapper.insert(history);
        if (inserted == 0) {
            // 记录已存在，更新时间戳
            return historyMapper.updateTimestamp(userId, poiId);
        }
        return inserted;
    }

    public int clearOldHistory(Integer userId, Integer keep) {
        return historyMapper.deleteOldByUserId(userId, keep);
    }

    public int clearHistory(Integer userId) {
        return historyMapper.deleteByUserId(userId);
    }
}
