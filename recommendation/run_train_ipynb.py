import os
import sys
os.environ["PYSPARK_PYTHON"] = r"C:\ProgramData\anaconda3\python.exe"
os.environ["PYSPARK_DRIVER_PYTHON"] = r"C:\ProgramData\anaconda3\python.exe"
os.environ["PYSPARK_HOME"] = r"C:\ProgramData\anaconda3\Lib\site-packages\pyspark"

import logging
import pymysql
from pyspark.sql import SparkSession
from pyspark.ml.recommendation import ALS

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

MYSQL_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "root",
    "database": "tourism_db",
}

# 创建Spark，设置Python路径
spark = SparkSession.builder \
    .appName("TouristRecommendation") \
    .master("local[*]") \
    .config("spark.driver.memory", "2g") \
    .config("spark.python.driver.reuse", "true") \
    .getOrCreate()

logger.info("Spark启动成功")

# 加载数据
logger.info("加载用户行为数据...")
conn = pymysql.connect(**MYSQL_CONFIG)
cur = conn.cursor()

# 收藏 5分
cur.execute("SELECT user_id, poi_id, 5.0 FROM favorites")
favorites = [(row[0], row[1], float(row[2])) for row in cur.fetchall()]

# 浏览 1分
cur.execute("SELECT user_id, poi_id, 1.0 FROM history WHERE action_type = 'view'")
history = [(row[0], row[1], float(row[2])) for row in cur.fetchall()]
conn.close()

all_data = favorites + history
print(f"总记录数: {len(all_data)}")

# 创建DataFrame
df = spark.sparkContext.parallelize(all_data).toDF(["userId", "poiId", "rating"])
df = df.groupBy("userId", "poiId").agg({"rating": "sum"}).withColumnRenamed("sum(rating)", "rating")
df = df.withColumn("rating", df["rating"].cast("float"))

print("评分数据:")
df.show(10)

# 训练ALS
logger.info("训练ALS模型...")
als = ALS(
    maxIter=10,
    regParam=0.01,
    rank=10,
    nonnegative=True,
    userCol="userId",
    itemCol="poiId",
    ratingCol="rating",
    coldStartStrategy="nan"
)

model = als.fit(df)
logger.info("模型训练完成")

# 为用户生成推荐
logger.info("生成推荐...")

# 获取所有用户
conn = pymysql.connect(**MYSQL_CONFIG)
cur = conn.cursor()
cur.execute("SELECT DISTINCT user_id FROM favorites UNION SELECT DISTINCT user_id FROM history")
users = [row[0] for row in cur.fetchall()]
conn.close()

all_recs = []
for user_id in users:
    user_df = spark.sparkContext.parallelize([(user_id,)]).toDF(["userId"])
    recs = model.recommendForUserSubset(user_df, 10)

    row = recs.collect()
    if row and row[0]["recommendations"]:
        for rec in row[0]["recommendations"]:
            all_recs.append((user_id, rec["poiId"], rec["rating"]))

print(f"推荐数: {len(all_recs)}")

# 保存到数据库
conn = pymysql.connect(**MYSQL_CONFIG)
cur = conn.cursor()
cur.execute("DELETE FROM user_recommendations")

for user_id, poi_id, score in all_recs:
    cur.execute("""
        INSERT INTO user_recommendations (user_id, poi_id, score, rank_order)
        VALUES (%s, %s, %s, 0)
    """, (user_id, poi_id, float(score)))

conn.commit()
conn.close()

logger.info(f"完成! 共生成 {len(all_recs)} 条推荐")
spark.stop()