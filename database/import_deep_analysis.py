import json
import pymysql
import os

# 切换到正确目录
os.chdir('C:/Users/alexrit/Desktop/毕业设计')

# 连接数据库
conn = pymysql.connect(host='localhost', user='root', password='root', database='tourism_db', charset='utf8mb4')
cursor = conn.cursor()

# 读取JSON文件
with open('analysis_results/sentiment_analysis_spots.json', 'r', encoding='utf-8') as f:
    data = json.load(f)

spots = data.get('spot_analysis', [])
print(f'找到 {len(spots)} 个景点数据')

# 清空旧数据
cursor.execute('DELETE FROM spot_analysis_results')
print('已清空旧数据')

# 插入数据到 spot_analysis_results
insert_sql = '''
INSERT INTO spot_analysis_results (
    poi_id, name, city, total_comments, avg_rating,
    rating_5_count, rating_4_count, rating_3_count, rating_2_count, rating_1_count,
    avg_sentiment, positive_ratio, neutral_ratio, negative_ratio,
    positive_keywords, negative_keywords, keywords,
    yearly_distribution, monthly_distribution,
    aspect_scores, user_personas, core_complaints, highlight_quotes,
    created_at
) VALUES (
    %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, NOW()
)
'''

count = 0
for spot in spots:
    try:
        poi_id = spot.get('poi_id')
        name = spot.get('name', '')
        city = spot.get('city', '')

        stats = spot.get('statistics', {})
        total_comments = stats.get('total_comments', 0)
        avg_rating = stats.get('avg_rating', 0)
        rating_dist = stats.get('rating_distribution', {})

        rating_5 = rating_dist.get('5星', 0)
        rating_4 = rating_dist.get('4星', 0)
        rating_3 = rating_dist.get('3星', 0)
        rating_2 = rating_dist.get('2星', 0)
        rating_1 = rating_dist.get('1星', 0)

        sentiment = spot.get('sentiment', {})
        avg_sentiment = sentiment.get('avg_sentiment', 0)
        positive_ratio = sentiment.get('positive_ratio', 0)
        neutral_ratio = sentiment.get('neutral_ratio', 0)
        negative_ratio = sentiment.get('negative_ratio', 0)

        positive_keywords = json.dumps(sentiment.get('positive_keywords', []), ensure_ascii=False)
        negative_keywords = json.dumps(sentiment.get('negative_keywords', []), ensure_ascii=False)

        temporal = spot.get('temporal', {})
        yearly = temporal.get('yearly', [])
        monthly = temporal.get('monthly', [])

        aspect_scores = json.dumps(spot.get('aspect_scores', {}), ensure_ascii=False)
        user_personas = json.dumps(spot.get('user_personas', []), ensure_ascii=False)
        core_complaints = json.dumps(spot.get('core_complaints', []), ensure_ascii=False)
        highlight_quotes = json.dumps(spot.get('highlight_quotes', []), ensure_ascii=False)

        cursor.execute(insert_sql, (
            poi_id, name, city, total_comments, avg_rating,
            rating_5, rating_4, rating_3, rating_2, rating_1,
            avg_sentiment, positive_ratio, neutral_ratio, negative_ratio,
            positive_keywords, negative_keywords, '',
            json.dumps(yearly, ensure_ascii=False),
            json.dumps(monthly, ensure_ascii=False),
            aspect_scores, user_personas, core_complaints, highlight_quotes
        ))
        count += 1
        if count % 100 == 0:
            print(f'已处理 {count} 条...')
    except Exception as e:
        print(f'插入失败: {e}')

conn.commit()
print(f'成功插入 {count} 条数据')

cursor.close()
conn.close()