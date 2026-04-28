package com.nit.project.mapper;

import com.nit.project.entity.SentimentResult;
import org.apache.ibatis.annotations.Mapper;
import org.apache.ibatis.annotations.Param;
import java.util.List;

@Mapper
public interface SentimentResultMapper {
    List<SentimentResult> findAll();

    SentimentResult findById(@Param("id") Integer id);

    SentimentResult findByPoiId(@Param("poiId") Long poiId);

    List<SentimentResult> findByCity(@Param("city") String city);

    int insert(SentimentResult sentimentResult);

    int count();
}
