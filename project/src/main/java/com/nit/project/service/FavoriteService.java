package com.nit.project.service;

import com.nit.project.entity.Favorite;
import com.nit.project.entity.ScenicSpot;
import com.nit.project.mapper.FavoriteMapper;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.stereotype.Service;
import java.util.List;

@Service
public class FavoriteService {

    @Autowired
    private FavoriteMapper favoriteMapper;

    public List<ScenicSpot> getFavoritesByUserId(Integer userId) {
        return favoriteMapper.findByUserId(userId);
    }

    public Favorite getFavorite(Integer userId, Long poiId) {
        return favoriteMapper.findByUserIdAndPoiId(userId, poiId);
    }

    public boolean isFavorited(Integer userId, Long poiId) {
        return favoriteMapper.findByUserIdAndPoiId(userId, poiId) != null;
    }

    public int addFavorite(Integer userId, Long poiId) {
        Favorite favorite = new Favorite();
        favorite.setUserId(userId);
        favorite.setPoiId(poiId);
        return favoriteMapper.insert(favorite);
    }

    public int removeFavorite(Integer userId, Long poiId) {
        return favoriteMapper.delete(userId, poiId);
    }
}
