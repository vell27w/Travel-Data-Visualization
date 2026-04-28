package com.nit.project.service;

import com.nit.project.entity.ScenicSpot;
import com.nit.project.mapper.ScenicSpotMapper;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.stereotype.Service;
import java.util.List;

@Service
public class ScenicSpotService {

    @Autowired
    private ScenicSpotMapper scenicSpotMapper;

    public List<ScenicSpot> getAllScenicSpots() {
        return scenicSpotMapper.findAll();
    }

    public List<ScenicSpot> getScenicSpotsByPage(int page, int size, String keyword) {
        int offset = (page - 1) * size;
        return scenicSpotMapper.findByPage(offset, size, keyword);
    }

    public int countByKeyword(String keyword) {
        return scenicSpotMapper.countByKeyword(keyword);
    }

    public ScenicSpot getScenicSpotById(Integer id) {
        return scenicSpotMapper.findById(id);
    }

    public ScenicSpot getScenicSpotByPoiId(Long poiId) {
        return scenicSpotMapper.findByPoiId(poiId);
    }

    public List<ScenicSpot> getScenicSpotsByCity(String city) {
        return scenicSpotMapper.findByCity(city);
    }

    public List<ScenicSpot> getScenicSpotsByProvince(String province) {
        return scenicSpotMapper.findByProvince(province);
    }

    public int saveScenicSpot(ScenicSpot scenicSpot) {
        if (scenicSpot.getId() == null) {
            return scenicSpotMapper.insert(scenicSpot);
        } else {
            return scenicSpotMapper.update(scenicSpot);
        }
    }

    public int deleteScenicSpot(Integer id) {
        return scenicSpotMapper.deleteById(id);
    }

    public int getCount() {
        return scenicSpotMapper.count();
    }

    public int updateStatus(Integer id, String status) {
        return scenicSpotMapper.updateStatus(id, status);
    }
}
