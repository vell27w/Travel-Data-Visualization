package com.nit.project.mapper;

import com.nit.project.entity.BasicStats;
import org.apache.ibatis.annotations.Mapper;
import org.apache.ibatis.annotations.Param;
import java.util.List;

@Mapper
public interface BasicStatsMapper {
    List<BasicStats> findAll();

    BasicStats findById(@Param("id") Integer id);

    List<BasicStats> findByStatsType(@Param("statsType") String statsType);

    BasicStats findByStatsName(@Param("statsName") String statsName);

    int insert(BasicStats basicStats);

    int count();
}
