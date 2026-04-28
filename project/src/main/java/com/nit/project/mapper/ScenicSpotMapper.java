package com.nit.project.mapper;

import com.nit.project.entity.ScenicSpot;
import org.apache.ibatis.annotations.Mapper;
import org.apache.ibatis.annotations.Param;
import java.util.List;

@Mapper
public interface ScenicSpotMapper {
    List<ScenicSpot> findAll();
    List<ScenicSpot> findByPage(@Param("offset") int offset, @Param("limit") int limit, @Param("keyword") String keyword);
    int countByKeyword(@Param("keyword") String keyword);

    ScenicSpot findById(@Param("id") Integer id);

    ScenicSpot findByPoiId(@Param("poiId") Long poiId);

    List<ScenicSpot> findByCity(@Param("city") String city);

    List<ScenicSpot> findByProvince(@Param("province") String province);

    List<ScenicSpot> findHotSpots(@Param("city") String city, @Param("limit") Integer limit,
                          @Param("ratingWeight") double ratingWeight, @Param("countWeight") double countWeight);

    int insert(ScenicSpot scenicSpot);

    int update(ScenicSpot scenicSpot);

    int deleteById(@Param("id") Integer id);

    int count();

    // 推荐管理相关方法
    List<ScenicSpot> findByRecommendStatus(@Param("status") Integer status, @Param("limit") Integer limit, @Param("offset") Integer offset);

    int countByRecommendStatus(@Param("status") Integer status);

    int updateRecommendStatus(@Param("poiId") Long poiId, @Param("status") Integer status);

    int updateStatus(@Param("id") Integer id, @Param("status") String status);
}
