import pymysql

conn = pymysql.connect(host='localhost', user='root', password='root', database='tourism_db')
cur = conn.cursor()

# 查看现有用户和景点
cur.execute('SELECT id, username FROM users')
users = cur.fetchall()
print('现有用户:')
for u in users:
    print(f'  id={u[0]}, username={u[1]}')

cur.execute('SELECT poi_id, name, city FROM scenic_spots ORDER BY review_count DESC LIMIT 15')
spots = cur.fetchall()
print('\n现有景点:')
for s in spots:
    print(f'  poi_id={s[0]}, name={s[1]}, city={s[2]}')

cur.execute('SELECT COUNT(*) FROM favorites')
print(f'\n收藏数: {cur.fetchone()[0]}')
cur.execute('SELECT COUNT(*) FROM history')
print(f'历史数: {cur.fetchone()[0]}')

# 添加测试收藏记录
print('\n添加测试收藏...')

# 给每个用户添加一些收藏（随机选景点）
test_favorites = [
    (1, 13412802),  # 用户1 -> 上海迪士尼
    (1, 75595),    # 用户1 -> 故宫
    (1, 27130629), # 用户1 -> 野生动物园
    (2, 13412802), # 用户2 -> 上海迪士尼
    (2, 188269),   # 用户2 -> 大理古城
    (2, 205882),   # 用户2 -> 玉龙雪山
    (3, 75627),    # 用户3 -> 东方明珠
    (3, 75595),    # 用户3 -> 故宫
    (3, 197523),   # 用户3 -> 西湖
    (4, 13412802), # 用户4 -> 上海迪士尼
    (4, 197523),   # 用户4 -> 西湖
    (4, 75627),    # 用户4 -> 东方明珠
    (5, 205882),   # 用户5 -> 玉龙雪山
    (5, 188269),   # 用户5 -> 大理古城
]

for user_id, poi_id in test_favorites:
    try:
        cur.execute('''
            INSERT INTO favorites (user_id, poi_id)
            VALUES (%s, %s)
        ''', (user_id, poi_id))
    except:
        pass  # 已存在则跳过

conn.commit()

# 添加测试浏览历史
test_history = [
    (1, 75627, 'view'),
    (1, 189181, 'view'),
    (1, 109619, 'view'),
    (2, 75627, 'view'),
    (2, 189181, 'view'),
    (3, 13412802, 'view'),
    (3, 75595, 'view'),
    (4, 27130629, 'view'),
    (5, 197523, 'view'),
    (5, 109619, 'view'),
]

for user_id, poi_id, action in test_history:
    try:
        cur.execute('''
            INSERT INTO history (user_id, poi_id, action_type)
            VALUES (%s, %s, %s)
        ''', (user_id, poi_id, action))
    except:
        pass

conn.commit()

# 验证
cur.execute('SELECT user_id, poi_id FROM favorites ORDER BY user_id')
print('\n收藏记录:')
for f in cur.fetchall():
    print(f'  user_id={f[0]}, poi_id={f[1]}')

cur.execute('SELECT COUNT(*) FROM favorites')
print(f'\n总收藏数: {cur.fetchone()[0]}')
cur.execute('SELECT COUNT(*) FROM history')
print(f'总历史数: {cur.fetchone()[0]}')

conn.close()
print('\n测试数据添加完成!')