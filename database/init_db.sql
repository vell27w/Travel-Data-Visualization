-- 旅游景点数据库表结构

-- 1. 景点表
CREATE TABLE IF NOT EXISTS scenic_spots (
    id INT PRIMARY KEY AUTO_INCREMENT,
    poi_id BIGINT UNIQUE COMMENT '携程景点ID',
    name VARCHAR(255) NOT NULL COMMENT '景点名称',
    city VARCHAR(50) COMMENT '城市',
    province VARCHAR(50) COMMENT '省份',
    rating DECIMAL(3,2) COMMENT '评分',
    review_count INT COMMENT '评论数',
    price DECIMAL(10,2) COMMENT '价格',
    is_free BOOLEAN COMMENT '是否免费',
    level VARCHAR(20) COMMENT '景区级别',
    area VARCHAR(100) COMMENT '所在区域',
    latitude DECIMAL(10,6) COMMENT '纬度',
    longitude DECIMAL(10,6) COMMENT '经度',
    introduction TEXT COMMENT '简介',
    opening_hours VARCHAR(255) COMMENT '开放时间',
    address VARCHAR(500) COMMENT '地址',
    tags VARCHAR(500) COMMENT '标签',
    image_url VARCHAR(500) COMMENT '封面图片URL',
    status VARCHAR(20) DEFAULT 'active' COMMENT '状态: active=上架, inactive=下架',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='景点表';

-- 2. 评论表
CREATE TABLE IF NOT EXISTS comments (
    id INT PRIMARY KEY AUTO_INCREMENT,
    poi_id BIGINT COMMENT '景点ID',
    comment_id VARCHAR(50) COMMENT '评论ID',
    user_name VARCHAR(100) COMMENT '用户名',
    user_rating DECIMAL(2,1) COMMENT '用户评分',
    content TEXT COMMENT '评论内容',
    publish_time DATETIME COMMENT '发布时间',
    like_count INT DEFAULT 0 COMMENT '点赞数',
    useful_count INT DEFAULT 0 COMMENT '有帮助数',
    reply_count INT DEFAULT 0 COMMENT '回复数',
    sentiment_score DECIMAL(5,4) COMMENT '情感得分',
    sentiment_label VARCHAR(10) COMMENT '情感标签',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_poi_id (poi_id),
    UNIQUE KEY uk_poi_comment (poi_id, comment_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='评论表';

-- 3. 情感分析结果表
CREATE TABLE IF NOT EXISTS sentiment_results (
    id INT PRIMARY KEY AUTO_INCREMENT,
    poi_id BIGINT COMMENT '景点ID',
    name VARCHAR(255) COMMENT '景点名称',
    city VARCHAR(50) COMMENT '城市',
    comment_count INT COMMENT '评论数',
    avg_sentiment DECIMAL(5,4) COMMENT '平均情感得分',
    avg_user_rating DECIMAL(3,2) COMMENT '平均用户评分',
    positive_ratio DECIMAL(5,2) COMMENT '正面比例',
    negative_ratio DECIMAL(5,2) COMMENT '负面比例',
    neutral_ratio DECIMAL(5,2) COMMENT '中性比例',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='情感分析结果表';

-- 4. 空间分析结果表
CREATE TABLE IF NOT EXISTS spatial_results (
    id INT PRIMARY KEY AUTO_INCREMENT,
    city VARCHAR(50) COMMENT '城市',
    province VARCHAR(50) COMMENT '省份',
    spot_count INT COMMENT '景点数量',
    latitude DECIMAL(10,6) COMMENT '中心纬度',
    longitude DECIMAL(10,6) COMMENT '中心经度',
    avg_rating DECIMAL(3,2) COMMENT '平均评分',
    avg_price DECIMAL(10,2) COMMENT '平均价格',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='空间分析结果表';

-- 5. 时间分析结果表
CREATE TABLE IF NOT EXISTS temporal_results (
    id INT PRIMARY KEY AUTO_INCREMENT,
    time_type VARCHAR(20) COMMENT '时间类型(year/month/hour)',
    time_value INT COMMENT '时间值',
    comment_count INT COMMENT '评论数',
    avg_rating DECIMAL(3,2) COMMENT '平均评分',
    avg_sentiment DECIMAL(5,4) COMMENT '平均情感得分',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='时间分析结果表';

-- 6. 基础统计汇总表
CREATE TABLE IF NOT EXISTS basic_stats (
    id INT PRIMARY KEY AUTO_INCREMENT,
    stats_type VARCHAR(50) COMMENT '统计类型',
    stats_name VARCHAR(100) COMMENT '统计名称',
    stats_value TEXT COMMENT '统计值(JSON)',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='基础统计汇总表';

-- 7. 用户表
CREATE TABLE IF NOT EXISTS users (
    id INT PRIMARY KEY AUTO_INCREMENT,
    username VARCHAR(50) UNIQUE NOT NULL COMMENT '用户名',
    password VARCHAR(255) NOT NULL COMMENT '密码',
    email VARCHAR(100) COMMENT '邮箱',
    role VARCHAR(20) DEFAULT 'user' COMMENT '角色: user/admin',
    avatar VARCHAR(500) COMMENT '头像URL',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='用户表';

-- 8. 收藏表
CREATE TABLE IF NOT EXISTS favorites (
    id INT PRIMARY KEY AUTO_INCREMENT,
    user_id INT NOT NULL COMMENT '用户ID',
    poi_id BIGINT NOT NULL COMMENT '景点ID',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uk_user_poi (user_id, poi_id),
    INDEX idx_user_id (user_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='收藏表';

-- 9. 历史记录表
CREATE TABLE IF NOT EXISTS history (
    id INT PRIMARY KEY AUTO_INCREMENT,
    user_id INT NOT NULL COMMENT '用户ID',
    poi_id BIGINT NOT NULL COMMENT '景点ID',
    action_type VARCHAR(20) COMMENT '操作类型: view/favorite/search',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_user_id (user_id),
    INDEX idx_created_at (created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='历史记录表';

-- 10. 单景点深度分析结果表
CREATE TABLE IF NOT EXISTS spot_analysis_results (
    id INT PRIMARY KEY AUTO_INCREMENT,
    poi_id BIGINT UNIQUE COMMENT '景点ID',
    name VARCHAR(255) COMMENT '景点名称',
    city VARCHAR(50) COMMENT '城市',
    total_comments INT COMMENT '总评论数',
    avg_rating DECIMAL(3,2) COMMENT '平均评分',
    rating_5_count INT COMMENT '5星数量',
    rating_4_count INT COMMENT '4星数量',
    rating_3_count INT COMMENT '3星数量',
    rating_2_count INT COMMENT '2星数量',
    rating_1_count INT COMMENT '1星数量',
    avg_sentiment DECIMAL(5,4) COMMENT '平均情感得分',
    positive_ratio DECIMAL(5,2) COMMENT '正面比例',
    negative_ratio DECIMAL(5,2) COMMENT '负面比例',
    neutral_ratio DECIMAL(5,2) COMMENT '中性比例',
    positive_keywords TEXT COMMENT '正面关键词JSON',
    negative_keywords TEXT COMMENT '负面关键词JSON',
    keywords TEXT COMMENT '关键词JSON',
    yearly_distribution TEXT COMMENT '年份分布JSON',
    monthly_distribution TEXT COMMENT '月份分布JSON',
    aspect_scores TEXT COMMENT '多维度评分JSON',
    user_personas TEXT COMMENT '用户画像JSON',
    core_complaints TEXT COMMENT '问题摘要JSON',
    highlight_quotes TEXT COMMENT '代表性评论JSON',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='单景点深度分析结果表';

-- 11. 单景点基础统计表
CREATE TABLE IF NOT EXISTS spot_basic_stats (
    id INT PRIMARY KEY AUTO_INCREMENT,
    poi_id BIGINT UNIQUE COMMENT '景点ID',
    name VARCHAR(255) COMMENT '景点名称',
    city VARCHAR(50) COMMENT '城市',
    total_comments INT COMMENT '总评论数',
    avg_rating DECIMAL(3,2) COMMENT '平均评分',
    rating5_count INT DEFAULT 0 COMMENT '5星数量',
    rating4_count INT DEFAULT 0 COMMENT '4星数量',
    rating3_count INT DEFAULT 0 COMMENT '3星数量',
    rating2_count INT DEFAULT 0 COMMENT '2星数量',
    rating1_count INT DEFAULT 0 COMMENT '1星数量',
    avg_sentiment DECIMAL(5,4) COMMENT '平均情感得分',
    positive_ratio DECIMAL(5,2) COMMENT '正面比例',
    neutral_ratio DECIMAL(5,2) COMMENT '中性比例',
    negative_ratio DECIMAL(5,2) COMMENT '负面比例',
    yearly_distribution TEXT COMMENT '年份分布JSON',
    monthly_distribution TEXT COMMENT '月份分布JSON',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='单景点基础统计表';

-- 12. 用户推荐结果表
CREATE TABLE IF NOT EXISTS user_recommendations (
    id INT PRIMARY KEY AUTO_INCREMENT,
    user_id INT NOT NULL COMMENT '用户ID',
    poi_id BIGINT NOT NULL COMMENT '景点ID',
    score DECIMAL(6,4) COMMENT '预测评分',
    rank_order INT COMMENT '推荐排名',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uk_user_poi (user_id, poi_id),
    INDEX idx_user_id (user_id),
    INDEX idx_rank (user_id, rank_order)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='用户推荐结果表';

-- 12. 推荐配置表（权重配置）
CREATE TABLE IF NOT EXISTS recommend_config (
    id INT PRIMARY KEY AUTO_INCREMENT,
    config_key VARCHAR(50) UNIQUE COMMENT '配置键',
    config_value VARCHAR(255) COMMENT '配置值',
    description VARCHAR(255) COMMENT '描述',
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='推荐配置表';

-- 13. ALS模型状态表
CREATE TABLE IF NOT EXISTS als_model_status (
    id INT PRIMARY KEY AUTO_INCREMENT,
    status VARCHAR(20) COMMENT '状态: running/success/failed',
    last_run_time DATETIME COMMENT '上次运行时间',
    user_coverage INT COMMENT '覆盖用户数',
    matrix_size INT COMMENT '特征矩阵条数',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='ALS模型状态表';

-- 初始化默认配置
INSERT INTO recommend_config (config_key, config_value, description) VALUES
('rating_weight', '0.4', '评分权重'),
('count_weight', '0.6', '评论数权重');

-- 景点表新增推荐状态字段
ALTER TABLE scenic_spots ADD COLUMN recommend_status TINYINT DEFAULT 0 COMMENT '推荐状态: 0正常, 1置顶, -1拉黑';
