package com.nit.project.mapper;

import com.nit.project.entity.RecommendConfig;
import org.apache.ibatis.annotations.Mapper;
import org.apache.ibatis.annotations.Param;
import java.util.List;

@Mapper
public interface RecommendConfigMapper {
    List<RecommendConfig> findAll();

    RecommendConfig findByKey(@Param("configKey") String configKey);

    int insert(RecommendConfig config);

    int updateByKey(RecommendConfig config);

    int updateValue(@Param("configKey") String configKey, @Param("configValue") String configValue);
}