-- 景点管理功能升级 SQL
-- 为已有数据库添加新字段

-- 添加 status 字段（上下架状态）
ALTER TABLE scenic_spots ADD COLUMN status VARCHAR(20) DEFAULT 'active' COMMENT '状态: active=上架, inactive=下架';

-- 为已存在的记录设置默认值
UPDATE scenic_spots SET status = 'active' WHERE status IS NULL;