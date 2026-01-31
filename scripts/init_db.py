#!/usr/bin/env python3
"""
数据库初始化脚本
"""
import sys
from pathlib import Path

# 添加src目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

from database import Database


def main():
    """初始化数据库"""
    print("正在初始化数据库...")

    db = Database()
    print(f"✅ 数据库已创建: {db.db_path}")

    # 显示表结构
    cursor = db.conn.cursor()
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = cursor.fetchall()

    print("\n已创建的表:")
    for table in tables:
        print(f"  - {table[0]}")

    # 显示统计信息
    stats = db.get_stats()
    print("\n当前统计:")
    print(f"  总帖子数: {stats['total_posts']}")
    print(f"  已处理: {stats['processed_posts']}")
    print(f"  已推送: {stats['notified_posts']}")

    db.close()
    print("\n✅ 数据库初始化完成!")


if __name__ == "__main__":
    main()
