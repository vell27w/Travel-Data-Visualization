package com.nit.project.mapper;

import com.nit.project.entity.AlsModelStatus;
import org.apache.ibatis.annotations.Mapper;
import java.util.List;

@Mapper
public interface AlsModelStatusMapper {
    List<AlsModelStatus> findAll();

    AlsModelStatus findLatest();

    int insert(AlsModelStatus status);

    int updateStatus(AlsModelStatus status);

    int updateLatest(AlsModelStatus status);
}