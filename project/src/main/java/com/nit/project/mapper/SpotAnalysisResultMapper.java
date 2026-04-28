package com.nit.project.mapper;

import com.nit.project.entity.SpotAnalysisResult;
import org.apache.ibatis.annotations.Mapper;
import org.apache.ibatis.annotations.Param;
import java.util.List;

@Mapper
public interface SpotAnalysisResultMapper {
    List<SpotAnalysisResult> findAll();

    SpotAnalysisResult findById(@Param("id") Integer id);

    SpotAnalysisResult findByPoiId(@Param("poiId") Long poiId);

    List<SpotAnalysisResult> findByCity(@Param("city") String city);

    int insert(SpotAnalysisResult spotAnalysisResult);

    int upsert(SpotAnalysisResult spotAnalysisResult);

    int deleteByPoiId(@Param("poiId") Long poiId);

    int count();
}
