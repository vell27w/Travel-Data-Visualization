package com.nit.project.mapper;

import com.nit.project.entity.UserRecommendation;
import org.apache.ibatis.annotations.Mapper;
import org.apache.ibatis.annotations.Param;
import java.util.List;

@Mapper
public interface UserRecommendationMapper {
    List<UserRecommendation> findByUserId(@Param("userId") Integer userId, @Param("limit") Integer limit);

    int insert(UserRecommendation recommendation);

    int deleteByUserId(@Param("userId") Integer userId);

    int batchInsert(@Param("list") List<UserRecommendation> recommendations);
}