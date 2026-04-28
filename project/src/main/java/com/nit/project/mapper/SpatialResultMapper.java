package com.nit.project.mapper;

import com.nit.project.entity.SpatialResult;
import org.apache.ibatis.annotations.Mapper;
import org.apache.ibatis.annotations.Param;
import java.util.List;

@Mapper
public interface SpatialResultMapper {
    List<SpatialResult> findAll();

    SpatialResult findById(@Param("id") Integer id);

    List<SpatialResult> findByProvince(@Param("province") String province);

    int insert(SpatialResult spatialResult);

    int count();
}
