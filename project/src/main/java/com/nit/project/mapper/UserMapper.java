package com.nit.project.mapper;

import com.nit.project.entity.User;
import org.apache.ibatis.annotations.Mapper;
import org.apache.ibatis.annotations.Param;
import java.util.List;

@Mapper
public interface UserMapper {
    User findById(@Param("id") Integer id);

    User findByUsername(@Param("username") String username);

    int insert(User user);

    int update(User user);

    int deleteById(@Param("id") Integer id);

    /**
     * 查询所有用户
     */
    List<User> findAll();

    /**
     * 分页查询用户
     */
    List<User> findByPage(@Param("offset") Integer offset, @Param("limit") Integer limit);

    /**
     * 统计用户总数
     */
    Integer countAll();
}
