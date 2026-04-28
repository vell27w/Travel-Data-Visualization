"""
数据导入脚本
将JSON分析结果导入MySQL数据库

修复内容：
1. import_scenic_spots 改从 cleaned_spots.json 读取，包含完整字段
2. spatial_results / temporal_results 加 ON DUPLICATE KEY UPDATE 防止重复插入
3. import_scenic_spots 循环内读文件的低效逻辑移除
4. basic_stats 加 ON DUPLICATE KEY UPDATE 防止重复插入
5. 统一错误处理风格
"""

import json
import csv
import os
import sys
from datetime import datetime

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database.db_config import init_database, get_connection

# 数据文件路径
DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'analysis_results')


def execute_sql_file(sql_file):
    """执行SQL文件，创建表结构"""
    with open(sql_file, 'r', encoding='utf-8') as f:
        sql_content = f.read()

    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            statements = [s.strip() for s in sql_content.split(';') if s.strip()]
            for statement in statements:
                cursor.execute(statement)
        conn.commit()
        print("表结构创建成功")
    except Exception as e:
        print(f"执行SQL出错: {e}")
        conn.rollback()
    finally:
        conn.close()


def load_image_urls_from_csv():
    """从CSV文件加载poi_id到图片URL的映射"""
    csv_file = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'ctrip_scenic_all.csv')
    image_map = {}

    if not os.path.exists(csv_file):
        print(f"[WARNING] CSV文件不存在: {csv_file}")
        return image_map

    try:
        with open(csv_file, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                poi_id = row.get('poi_id')
                cover_image = row.get('cover_image')
                if poi_id and cover_image:
                    try:
                        # 转换poi_id为整数（与JSON中的类型匹配）
                        image_map[int(poi_id)] = cover_image
                    except ValueError:
                        image_map[poi_id] = cover_image

        print(f"[IMAGE] 从CSV加载了 {len(image_map)} 个图片URL")
        return image_map
    except Exception as e:
        print(f"[ERROR] 读取CSV失败: {e}")
        return image_map


def import_scenic_spots():
    """
    从 cleaned_spots.json 导入景点数据，并从CSV补充图片URL。
    """
    print("\n开始导入景点数据...")

    # 1. 加载图片URL映射
    image_map = load_image_urls_from_csv()

    # 2. 加载JSON数据
    json_file = os.path.join(DATA_DIR, 'cleaned_spots.json')
    if not os.path.exists(json_file):
        print(f"文件不存在: {json_file}")
        print("请先运行 PySpark 分析模块生成 cleaned_spots.json")
        return

    with open(json_file, 'r', encoding='utf-8') as f:
        spots = json.load(f)

    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            count = 0
            image_count = 0  # 统计有图片的记录

            for row in spots:
                if not row.get('name') or not row.get('poi_id'):
                    continue

                # 从映射中获取图片URL
                poi_id = row.get('poi_id')
                image_url = image_map.get(poi_id)
                if image_url:
                    image_count += 1

                # 修复后的SQL语句，包含image_url字段
                sql = """
                INSERT INTO scenic_spots (
                    poi_id, name, city, province, rating, review_count,
                    price, is_free, level, area, latitude, longitude,
                    introduction, opening_hours, address, tags, image_url
                ) VALUES (
                    %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s
                ) ON DUPLICATE KEY UPDATE
                    name=VALUES(name), city=VALUES(city), province=VALUES(province),
                    rating=VALUES(rating), review_count=VALUES(review_count),
                    price=VALUES(price), is_free=VALUES(is_free), level=VALUES(level),
                    area=VALUES(area), latitude=VALUES(latitude), longitude=VALUES(longitude),
                    introduction=VALUES(introduction), opening_hours=VALUES(opening_hours),
                    address=VALUES(address), tags=VALUES(tags), image_url=VALUES(image_url)
                """

                # 安全转换数值类型
                rating = float(row['rating']) if row.get('rating') not in (None, '', '0.0', 0) else None
                price = float(row['price']) if row.get('price') not in (None, '', '0.0', 0) else None
                lat = float(row['latitude']) if row.get('latitude') else None
                lng = float(row['longitude']) if row.get('longitude') else None
                review_count = int(row['review_count']) if row.get('review_count') else None
                is_free = str(row.get('is_free', 'False')) == 'True'

                cursor.execute(sql, (
                    row.get('poi_id'),
                    row.get('name'),
                    row.get('city'),
                    row.get('province'),
                    rating,
                    review_count,
                    price,
                    is_free,
                    row.get('level'),
                    row.get('area'),
                    lat,
                    lng,
                    row.get('introduction'),
                    row.get('opening_hours'),
                    row.get('tips'),   # tips字段映射到address
                    row.get('tags'),
                    image_url,  # 使用从CSV获取的图片URL
                ))
                count += 1

            conn.commit()
            print(f"[SUCCESS] 景点数据导入成功，共 {count} 条")
            print(f"[IMAGE] 其中 {image_count} 条有图片URL ({image_count/count*100:.1f}%)")
    except Exception as e:
        print(f"[ERROR] 导入景点数据出错: {e}")
        conn.rollback()
    finally:
        conn.close()


def import_sentiment_results():
    """导入情感分析结果（按景点汇总）"""
    print("\n开始导入情感分析结果...")

    json_file = os.path.join(DATA_DIR, 'sentiment_analysis.json')
    if not os.path.exists(json_file):
        print(f"文件不存在: {json_file}")
        return

    with open(json_file, 'r', encoding='utf-8') as f:
        data = json.load(f)

    sentiment_data = data.get('sentiment_analysis', {}).get('spot_sentiment', [])

    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            count = 0
            for item in sentiment_data:
                sql = """
                INSERT INTO sentiment_results (
                    poi_id, name, city, comment_count, avg_sentiment,
                    avg_user_rating, positive_ratio, negative_ratio, neutral_ratio
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE
                    name=VALUES(name), city=VALUES(city),
                    comment_count=VALUES(comment_count),
                    avg_sentiment=VALUES(avg_sentiment),
                    avg_user_rating=VALUES(avg_user_rating),
                    positive_ratio=VALUES(positive_ratio),
                    negative_ratio=VALUES(negative_ratio),
                    neutral_ratio=VALUES(neutral_ratio)
                """
                cursor.execute(sql, (
                    item.get('poi_id'),
                    item.get('name'),
                    item.get('city'),
                    item.get('comment_count'),
                    item.get('avg_sentiment'),
                    item.get('avg_user_rating'),
                    item.get('positive_ratio'),
                    item.get('negative_ratio'),
                    item.get('neutral_ratio'),
                ))
                count += 1

        conn.commit()
        print(f"情感分析结果导入成功，共 {count} 条")
    except Exception as e:
        print(f"导入情感分析结果出错: {e}")
        conn.rollback()
    finally:
        conn.close()


def import_spatial_results():
    """
    导入空间分析结果（城市中心点）。
    加了 ON DUPLICATE KEY UPDATE，重复运行不会插入重复数据。
    前提：spatial_results 表的 city 字段有 UNIQUE KEY。
    """
    print("\n开始导入空间分析结果...")

    json_file = os.path.join(DATA_DIR, 'spatial_analysis.json')
    if not os.path.exists(json_file):
        print(f"文件不存在: {json_file}")
        return

    with open(json_file, 'r', encoding='utf-8') as f:
        data = json.load(f)

    spatial_data = data.get('spatial_distribution', {}).get('city_centers', [])

    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            count = 0
            for item in spatial_data:
                sql = """
                INSERT INTO spatial_results (
                    city, province, spot_count, latitude, longitude, avg_rating, avg_price
                ) VALUES (%s, %s, %s, %s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE
                    province=VALUES(province),
                    spot_count=VALUES(spot_count),
                    latitude=VALUES(latitude),
                    longitude=VALUES(longitude),
                    avg_rating=VALUES(avg_rating),
                    avg_price=VALUES(avg_price)
                """
                cursor.execute(sql, (
                    item.get('city'),
                    item.get('province'),
                    item.get('spot_count'),
                    item.get('latitude'),
                    item.get('longitude'),
                    item.get('avg_rating'),
                    item.get('avg_price'),
                ))
                count += 1

        conn.commit()
        print(f"空间分析结果导入成功，共 {count} 条")
    except Exception as e:
        print(f"导入空间分析结果出错: {e}")
        conn.rollback()
    finally:
        conn.close()


def import_temporal_results():
    """
    导入时间分析结果（年度+月度）。
    加了 ON DUPLICATE KEY UPDATE，重复运行不会插入重复数据。
    前提：temporal_results 表的 (time_type, time_value) 有 UNIQUE KEY。
    """
    print("\n开始导入时间分析结果...")

    json_file = os.path.join(DATA_DIR, 'temporal_analysis.json')
    if not os.path.exists(json_file):
        print(f"文件不存在: {json_file}")
        return

    with open(json_file, 'r', encoding='utf-8') as f:
        data = json.load(f)

    temporal_data = data.get('temporal_features', {})
    yearly = temporal_data.get('yearly_distribution', [])
    monthly = temporal_data.get('monthly_distribution', [])

    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            count = 0

            for item in yearly:
                sql = """
                INSERT INTO temporal_results
                    (time_type, time_value, comment_count, avg_rating, avg_sentiment)
                VALUES ('year', %s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE
                    comment_count=VALUES(comment_count),
                    avg_rating=VALUES(avg_rating),
                    avg_sentiment=VALUES(avg_sentiment)
                """
                cursor.execute(sql, (
                    item.get('year'),
                    item.get('comment_count'),
                    item.get('avg_rating'),
                    item.get('avg_sentiment'),   # 可能是 null，没关系
                ))
                count += 1

            for item in monthly:
                sql = """
                INSERT INTO temporal_results
                    (time_type, time_value, comment_count, avg_rating, avg_sentiment)
                VALUES ('month', %s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE
                    comment_count=VALUES(comment_count),
                    avg_rating=VALUES(avg_rating),
                    avg_sentiment=VALUES(avg_sentiment)
                """
                cursor.execute(sql, (
                    item.get('month'),
                    item.get('comment_count'),
                    item.get('avg_rating'),
                    item.get('avg_sentiment'),
                ))
                count += 1

        conn.commit()
        print(f"时间分析结果导入成功，共 {count} 条")
    except Exception as e:
        print(f"导入时间分析结果出错: {e}")
        conn.rollback()
    finally:
        conn.close()


def import_basic_stats():
    """
    导入基础统计结果（城市分布、评分分布、价格分布、热门景点）。
    加了 ON DUPLICATE KEY UPDATE，重复运行会更新而不是新增。
    """
    print("\n开始导入基础统计结果...")

    json_file = os.path.join(DATA_DIR, 'complete_analysis_results.json')
    if not os.path.exists(json_file):
        print(f"文件不存在: {json_file}")
        return

    with open(json_file, 'r', encoding='utf-8') as f:
        data = json.load(f)

    basic_stats = data.get('basic_statistics', {})

    # 要导入的统计项
    stats_items = [
        ('city_distribution',  basic_stats.get('city_distribution', {})),
        ('rating_distribution', basic_stats.get('rating_distribution', {})),
        ('price_distribution',  basic_stats.get('price_distribution', {})),
        ('popular_spots',       basic_stats.get('popular_spots', {})),
    ]

    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            for stats_name, stats_value in stats_items:
                sql = """
                INSERT INTO basic_stats (stats_type, stats_name, stats_value)
                VALUES ('basic_statistics', %s, %s)
                ON DUPLICATE KEY UPDATE
                    stats_value=VALUES(stats_value)
                """
                cursor.execute(sql, (
                    stats_name,
                    json.dumps(stats_value, ensure_ascii=False),
                ))

        conn.commit()
        print(f"基础统计结果导入成功，共 {len(stats_items)} 条")
    except Exception as e:
        print(f"导入基础统计结果出错: {e}")
        conn.rollback()
    finally:
        conn.close()


def import_comments():
    """
    从CSV文件导入评论数据
    从ctrip_scenic_all.csv的comments_json字段解析并导入到comments表
    """
    print("\n开始导入评论数据...")

    csv_file = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'ctrip_scenic_all.csv')
    if not os.path.exists(csv_file):
        print(f"CSV文件不存在: {csv_file}")
        return

    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            count = 0
            batch_size = 1000
            batch_data = []

            with open(csv_file, 'r', encoding='utf-8-sig') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    poi_id = row.get('poi_id')
                    comments_json = row.get('comments_json', '')

                    if not poi_id or not comments_json:
                        continue

                    try:
                        comments = json.loads(comments_json)
                    except json.JSONDecodeError:
                        continue

                    for comment in comments:
                        # 解析评论时间
                        publish_time = None
                        pt = comment.get('publish_time', '')
                        if pt:
                            try:
                                publish_time = datetime.strptime(pt, '%Y-%m-%d %H:%M:%S')
                            except:
                                pass

                        batch_data.append((
                            poi_id,
                            str(comment.get('comment_id', '')),
                            comment.get('user_name', ''),
                            comment.get('rating'),
                            comment.get('content', ''),
                            publish_time,
                            comment.get('like_count', 0),
                            comment.get('useful_count', 0),
                            comment.get('reply_count', 0),
                        ))

                        # 批量插入
                        if len(batch_data) >= batch_size:
                            cursor.executemany("""
                                INSERT IGNORE INTO comments (
                                    poi_id, comment_id, user_name, user_rating,
                                    content, publish_time, like_count, useful_count, reply_count
                                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                            """, batch_data)
                            conn.commit()
                            count += len(batch_data)
                            print(f"  已导入 {count} 条评论...")
                            batch_data = []

            # 插入剩余数据
            if batch_data:
                cursor.executemany("""
                    INSERT IGNORE INTO comments (
                        poi_id, comment_id, user_name, user_rating,
                        content, publish_time, like_count, useful_count, reply_count
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                """, batch_data)
                conn.commit()
                count += len(batch_data)

        print(f"评论数据导入成功，共 {count} 条")

    except Exception as e:
        print(f"导入评论数据出错: {e}")
        import traceback
        traceback.print_exc()
        conn.rollback()
    finally:
        conn.close()


def verify_data():
    """验证导入结果"""
    print("\n========== 数据验证 ==========")

    conn = get_connection()
    try:
        with conn.cursor() as cursor:

            tables = [
                ("scenic_spots",     "景点数量"),
                ("comments",         "评论数量"),
                ("sentiment_results","情感分析结果"),
                ("spatial_results",  "空间分析结果"),
                ("temporal_results", "时间分析结果"),
                ("basic_stats",      "基础统计记录"),
                ("spot_analysis_results", "单景点深度分析"),
            ]
            for table, label in tables:
                try:
                    cursor.execute(f"SELECT COUNT(*) FROM {table}")
                    print(f"{label}: {cursor.fetchone()[0]}")
                except:
                    print(f"{label}: 表不存在")

            print("\n========== 示例数据 ==========")

            print("\n景点列表（前5条）:")
            cursor.execute("SELECT name, city, rating, price FROM scenic_spots LIMIT 5")
            for row in cursor.fetchall():
                print(f"  - {row[0]}: {row[1]}, 评分: {row[2]}, 价格: {row[3]}")

            print("\n情感分析结果（前5条）:")
            cursor.execute(
                "SELECT name, avg_sentiment, positive_ratio FROM sentiment_results LIMIT 5"
            )
            for row in cursor.fetchall():
                print(f"  - {row[0]}: 情感={float(row[1]):.3f}, 正面={float(row[2]):.1f}%")

            print("\n时间分析（年度）:")
            cursor.execute(
                "SELECT time_value, comment_count, avg_rating "
                "FROM temporal_results WHERE time_type='year' ORDER BY time_value"
            )
            for row in cursor.fetchall():
                print(f"  - {row[0]}年: {row[1]}条评论, 均分{row[2]}")

    finally:
        conn.close()


def import_spot_analysis_results():
    """
    导入单景点深度分析结果（从 sentiment_analysis_spots.json）
    """
    print("\n开始导入单景点深度分析结果...")

    json_file = os.path.join(DATA_DIR, 'sentiment_analysis_spots.json')
    if not os.path.exists(json_file):
        print(f"[WARNING] 文件不存在: {json_file}")
        print("[INFO] 请先运行分析模块生成 sentiment_analysis_spots.json")
        return

    with open(json_file, 'r', encoding='utf-8') as f:
        data = json.load(f)

    spots_analysis = data.get('spot_analysis', [])

    if not spots_analysis:
        print("[WARNING] 没有单景点分析数据")
        return

    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            count = 0

            for spot in spots_analysis:
                poi_id = spot.get('poi_id')
                if not poi_id:
                    continue

                stats = spot.get('statistics', {})
                sentiment = spot.get('sentiment', {})
                temporal = spot.get('temporal', {})

                # 评分分布
                rating_dist = stats.get('rating_distribution', {})

                sql = """
                INSERT INTO spot_analysis_results
                    (poi_id, name, city, total_comments, avg_rating,
                     rating_5_count, rating_4_count, rating_3_count, rating_2_count, rating_1_count,
                     avg_sentiment, positive_ratio, negative_ratio, neutral_ratio,
                     positive_keywords, negative_keywords, keywords,
                     yearly_distribution, monthly_distribution,
                     aspect_scores, user_personas, core_complaints, highlight_quotes)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE
                    name=VALUES(name),
                    city=VALUES(city),
                    total_comments=VALUES(total_comments),
                    avg_rating=VALUES(avg_rating),
                    rating_5_count=VALUES(rating_5_count),
                    rating_4_count=VALUES(rating_4_count),
                    rating_3_count=VALUES(rating_3_count),
                    rating_2_count=VALUES(rating_2_count),
                    rating_1_count=VALUES(rating_1_count),
                    avg_sentiment=VALUES(avg_sentiment),
                    positive_ratio=VALUES(positive_ratio),
                    negative_ratio=VALUES(negative_ratio),
                    neutral_ratio=VALUES(neutral_ratio),
                    positive_keywords=VALUES(positive_keywords),
                    negative_keywords=VALUES(negative_keywords),
                    keywords=VALUES(keywords),
                    yearly_distribution=VALUES(yearly_distribution),
                    monthly_distribution=VALUES(monthly_distribution),
                    aspect_scores=VALUES(aspect_scores),
                    user_personas=VALUES(user_personas),
                    core_complaints=VALUES(core_complaints),
                    highlight_quotes=VALUES(highlight_quotes)
                """

                cursor.execute(sql, (
                    poi_id,
                    spot.get('name'),
                    spot.get('city'),
                    stats.get('total_comments'),
                    stats.get('avg_rating'),
                    rating_dist.get('5星', 0),
                    rating_dist.get('4星', 0),
                    rating_dist.get('3星', 0),
                    rating_dist.get('2星', 0),
                    rating_dist.get('1星', 0),
                    sentiment.get('avg_sentiment'),
                    sentiment.get('positive_ratio'),
                    sentiment.get('negative_ratio'),
                    sentiment.get('neutral_ratio'),
                    json.dumps(sentiment.get('positive_keywords', []), ensure_ascii=False),
                    json.dumps(sentiment.get('negative_keywords', []), ensure_ascii=False),
                    json.dumps([], ensure_ascii=False),  # keywords预留
                    json.dumps(temporal.get('yearly', []), ensure_ascii=False),
                    json.dumps(temporal.get('monthly', []), ensure_ascii=False),
                    # 新增字段
                    json.dumps(spot.get('aspect_scores', {}), ensure_ascii=False),
                    json.dumps(spot.get('user_personas', []), ensure_ascii=False),
                    json.dumps(spot.get('core_complaints', []), ensure_ascii=False),
                    json.dumps(spot.get('highlight_quotes', []), ensure_ascii=False),
                ))
                count += 1

        conn.commit()
        print(f"[OK] 单景点深度分析结果导入成功，共 {count} 条")
    except Exception as e:
        print(f"[ERROR] 导入单景点分析结果出错: {e}")
        import traceback
        traceback.print_exc()
        conn.rollback()
    finally:
        conn.close()


def main():
    print("=" * 50)
    print("开始导入数据到MySQL数据库")
    print("=" * 50)

    print("\n[1/8] 初始化数据库...")
    init_database()

    print("\n[2/8] 创建表结构...")
    sql_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'init_db.sql')
    execute_sql_file(sql_file)

    print("\n[3/8] 导入景点数据...")
    import_scenic_spots()

    print("\n[4/8] 导入评论数据...")
    import_comments()

    print("\n[5/8] 导入情感分析结果...")
    import_sentiment_results()

    print("\n[6/8] 导入空间分析结果...")
    import_spatial_results()

    print("\n[7/8] 导入时间分析结果...")
    import_temporal_results()

    print("\n[8/8] 导入单景点深度分析结果...")
    import_spot_analysis_results()

    print("\n[补充] 导入基础统计结果...")
    import_basic_stats()

    verify_data()

    print("\n" + "=" * 50)
    print("数据导入完成！")
    print("=" * 50)


if __name__ == '__main__':
    main()