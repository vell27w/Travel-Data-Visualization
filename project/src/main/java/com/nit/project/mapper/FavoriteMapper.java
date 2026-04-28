package com.nit.project.mapper;

import com.nit.project.entity.Favorite;
import com.nit.project.entity.ScenicSpot;
import org.apache.ibatis.annotations.Mapper;
import org.apache.ibatis.annotations.Param;
import java.util.List;

@Mapper
public interface FavoriteMapper {
    List<ScenicSpot> findByUserId(@Param("userId") Integer userId);

    Favorite findByUserIdAndPoiId(@Param("userId") Integer userId, @Param("poiId") Long poiId);

    int insert(Favorite favorite);

    int delete(@Param("userId") Integer userId, @Param("poiId") Long poiId);

    int deleteById(@Param("id") Integer id);
}
