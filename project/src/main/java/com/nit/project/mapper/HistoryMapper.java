package com.nit.project.mapper;

import com.nit.project.entity.History;
import com.nit.project.entity.ScenicSpot;
import org.apache.ibatis.annotations.Mapper;
import org.apache.ibatis.annotations.Param;
import java.util.List;

@Mapper
public interface HistoryMapper {
    List<ScenicSpot> findByUserId(@Param("userId") Integer userId);

    List<ScenicSpot> findRecentByUserId(@Param("userId") Integer userId, @Param("limit") Integer limit);

    int insert(History history);

    int deleteById(@Param("id") Integer id);

    int deleteOldByUserId(@Param("userId") Integer userId, @Param("keep") Integer keep);

    int deleteByUserId(@Param("userId") Integer userId);

    int updateTimestamp(@Param("userId") Integer userId, @Param("poiId") Long poiId);
}
