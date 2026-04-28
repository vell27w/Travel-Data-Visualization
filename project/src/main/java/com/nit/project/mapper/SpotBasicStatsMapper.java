package com.nit.project.mapper;

import com.nit.project.entity.SpotBasicStats;
import org.apache.ibatis.annotations.Mapper;
import org.apache.ibatis.annotations.Param;

@Mapper
public interface SpotBasicStatsMapper {
    SpotBasicStats findByPoiId(@Param("poiId") Long poiId);

    int insert(SpotBasicStats stats);

    int update(SpotBasicStats stats);

    default void upsert(SpotBasicStats stats) {
        SpotBasicStats existing = findByPoiId(stats.getPoiId());
        if (existing != null) {
            stats.setId(existing.getId());
            update(stats);
        } else {
            insert(stats);
        }
    }
}