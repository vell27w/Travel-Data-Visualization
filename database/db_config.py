"""
数据库连接配置模块
"""
import pymysql
from dbutils.pooled_db import PooledDB
import json
import os

# 数据库配置
DB_CONFIG = {
    'host': 'localhost',
    'port': 3306,
    'user': 'root',
    'password': 'root',
    'charset': 'utf8mb4',
    'database': 'tourism_db'
}

# 创建连接池
pool = None


def get_pool():
    """获取数据库连接池"""
    global pool
    if pool is None:
        pool = PooledDB(
            creator=pymysql,
            maxconnections=10,
            mincached=2,
            maxcached=5,
            blocking=True,
            **DB_CONFIG
        )
    return pool


def get_connection():
    """获取数据库连接"""
    pool = get_pool()
    return pool.connection()


def init_database():
    """初始化数据库（创建数据库）"""
    # 先连接到MySQL服务器（不指定数据库）
    config = DB_CONFIG.copy()
    config.pop('database')

    conn = pymysql.connect(**config)
    try:
        with conn.cursor() as cursor:
            cursor.execute("CREATE DATABASE IF NOT EXISTS tourism_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
        conn.commit()
        print("数据库创建成功/已存在")
    finally:
        conn.close()


def test_connection():
    """测试数据库连接"""
    try:
        conn = get_connection()
        with conn.cursor() as cursor:
            cursor.execute("SELECT VERSION()")
            version = cursor.fetchone()
        conn.close()
        print(f"MySQL连接成功，版本: {version[0]}")
        return True
    except Exception as e:
        print(f"MySQL连接失败: {e}")
        return False


if __name__ == '__main__':
    init_database()
    test_connection()
