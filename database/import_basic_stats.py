import json
import pymysql

# 连接数据库
conn = pymysql.connect(
    host='localhost',
    user='root',
    password='root',
    database='tourism_db',
    charset='utf8mb4'
)

cursor = conn.cursor()

# 读取JSON文件
with open('C:/Users/alexrit/Desktop/毕业设计/analysis_results/sentiment_analysis_spots.json', 'r', encoding='utf-8') as f:
    data = json.load(f)

spot_list = data.get('spot_analysis', [])
print(f"找到 {len(spot_list)} 个景点数据")

# 插入数据
insert_sql = """
INSERT INTO spot_basic_stats (
    poi_id, name, city, total_comments, avg_rating,
    rating5_count, rating4_count, rating3_count, rating2_count, rating1_count,
    avg_sentiment, positive_ratio, neutral_ratio, negative_ratio,
    yearly_distribution, monthly_distribution, created_at
) VALUES (
    %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, NOW()
)
ON DUPLICATE KEY UPDATE
    name = VALUES(name), city = VALUES(city), total_comments = VALUES(total_comments),
    avg_rating = VALUES(avg_rating), rating5_count = VALUES(rating5_count),
    rating4_count = VALUES(rating4_count), rating3_count = VALUES(rating3_count),
    rating2_count = VALUES(rating2_count), rating1_count = VALUES(rating1_count),
    avg_sentiment = VALUES(avg_sentiment), positive_ratio = VALUES(positive_ratio),
    neutral_ratio = VALUES(neutral_ratio), negative_ratio = VALUES(negative_ratio),
    yearly_distribution = VALUES(yearly_distribution), monthly_distribution = VALUES(monthly_distribution)
"""

count = 0
for spot in spot_list:
    try:
        poi_id = spot.get('poi_id')
        name = spot.get('name', '')
        city = spot.get('city', '')
        stats = spot.get('statistics', {})
        sentiment = spot.get('sentiment', {})
        temporal = spot.get('temporal', {})

        total_comments = stats.get('total_comments', 0)
        avg_rating = stats.get('avg_rating', 0)
        rating_dist = stats.get('rating_distribution', {})

        rating5 = rating_dist.get('5星', 0)
        rating4 = rating_dist.get('4星', 0)
        rating3 = rating_dist.get('3星', 0)
        rating2 = rating_dist.get('2星', 0)
        rating1 = rating_dist.get('1星', 0)

        avg_sentiment = sentiment.get('avg_sentiment', 0)
        positive_ratio = sentiment.get('positive_ratio', 0)
        neutral_ratio = sentiment.get('neutral_ratio', 0)
        negative_ratio = sentiment.get('negative_ratio', 0)

        # 时间分布
        yearly = temporal.get('yearly', [])
        monthly = temporal.get('monthly', [])

        cursor.execute(insert_sql, (
            poi_id, name, city, total_comments, avg_rating,
            rating5, rating4, rating3, rating2, rating1,
            avg_sentiment, positive_ratio, neutral_ratio, negative_ratio,
            json.dumps(yearly, ensure_ascii=False),
            json.dumps(monthly, ensure_ascii=False)
        ))
        count += 1
    except Exception as e:
        print(f"插入失败: {e}")

conn.commit()
print(f"成功插入 {count} 条数据")

cursor.close()
conn.close()