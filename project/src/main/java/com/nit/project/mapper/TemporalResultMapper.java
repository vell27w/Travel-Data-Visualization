package com.nit.project.mapper;

import com.nit.project.entity.TemporalResult;
import org.apache.ibatis.annotations.Mapper;
import org.apache.ibatis.annotations.Param;
import java.util.List;

@Mapper
public interface TemporalResultMapper {
    List<TemporalResult> findAll();

    TemporalResult findById(@Param("id") Integer id);

    List<TemporalResult> findByTimeType(@Param("timeType") String timeType);

    int insert(TemporalResult temporalResult);

    int count();
}
