"""
数据库操作模块
负责SQLite数据库的初始化、表创建和CRUD操作
"""
import sqlite3
import json
from datetime import datetime
from typing import List, Dict, Optional
from pathlib import Path


class Database:
    """SQLite数据库管理类"""

    def __init__(self, db_path: str = "data/moltbook.db"):
        """
        初始化数据库连接

        Args:
            db_path: 数据库文件路径
        """
        self.db_path = db_path
        # 确保数据目录存在
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self.conn = None
        self.connect()
        self.init_tables()

    def connect(self):
        """建立数据库连接"""
        self.conn = sqlite3.connect(self.db_path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row  # 返回字典格式

    def close(self):
        """关闭数据库连接"""
        if self.conn:
            self.conn.close()

    def init_tables(self):
        """初始化数据库表"""
        cursor = self.conn.cursor()

        # 创建posts表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS posts (
                post_id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                content TEXT,
                url TEXT,
                author TEXT,
                submolt TEXT,
                karma INTEGER DEFAULT 0,
                comments_count INTEGER DEFAULT 0,
                created_at TEXT,
                fetched_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # 创建processed_posts表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS processed_posts (
                post_id TEXT PRIMARY KEY,
                ai_score REAL,
                score_details TEXT,
                analysis_result TEXT,
                notified INTEGER DEFAULT 0,
                notified_at TEXT,
                status TEXT DEFAULT 'pending',
                FOREIGN KEY (post_id) REFERENCES posts(post_id)
            )
        """)

        # 创建telegram_messages表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS telegram_messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                post_id TEXT,
                message_id INTEGER,
                sent_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (post_id) REFERENCES posts(post_id)
            )
        """)

        # 创建索引
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_posts_fetched_at
            ON posts(fetched_at)
        """)

        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_processed_status
            ON processed_posts(status)
        """)

        self.conn.commit()

    def is_post_processed(self, post_id: str) -> bool:
        """
        检查帖子是否已处理

        Args:
            post_id: 帖子ID

        Returns:
            bool: True表示已处理
        """
        cursor = self.conn.cursor()
        cursor.execute(
            "SELECT 1 FROM processed_posts WHERE post_id = ?",
            (post_id,)
        )
        return cursor.fetchone() is not None

    def save_post(self, post_data: Dict) -> bool:
        """
        保存帖子数据

        Args:
            post_data: 帖子数据字典

        Returns:
            bool: 保存成功返回True
        """
        try:
            cursor = self.conn.cursor()

            # 处理API返回的嵌套对象结构
            author_name = post_data.get('author')
            if isinstance(author_name, dict):
                author_name = author_name.get('name', 'unknown')

            submolt_name = post_data.get('submolt')
            if isinstance(submolt_name, dict):
                submolt_name = submolt_name.get('name', 'general')

            # upvotes对应karma，comment_count对应comments_count
            karma = post_data.get('upvotes', post_data.get('karma', 0))
            comments_count = post_data.get('comment_count', post_data.get('comments_count', 0))

            cursor.execute("""
                INSERT OR REPLACE INTO posts
                (post_id, title, content, url, author, submolt, karma, comments_count, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                post_data.get('id'),
                post_data.get('title'),
                post_data.get('content'),
                post_data.get('url'),
                author_name,
                submolt_name,
                karma,
                comments_count,
                post_data.get('created_at')
            ))
            self.conn.commit()
            return True
        except Exception as e:
            print(f"保存帖子失败: {e}")
            return False

    def save_analysis(self, post_id: str, analysis: Dict, score: float) -> bool:
        """
        保存分析结果

        Args:
            post_id: 帖子ID
            analysis: 分析结果字典
            score: 综合得分

        Returns:
            bool: 保存成功返回True
        """
        try:
            cursor = self.conn.cursor()
            cursor.execute("""
                INSERT OR REPLACE INTO processed_posts
                (post_id, ai_score, score_details, analysis_result, status)
                VALUES (?, ?, ?, ?, 'pending')
            """, (
                post_id,
                score,
                json.dumps(analysis.get('scores', {}), ensure_ascii=False),
                json.dumps(analysis, ensure_ascii=False)
            ))
            self.conn.commit()
            return True
        except Exception as e:
            print(f"保存分析结果失败: {e}")
            return False

    def update_notification_status(self, post_id: str, status: str = 'published') -> bool:
        """
        更新通知状态

        Args:
            post_id: 帖子ID
            status: 状态 (published/ignored/later)

        Returns:
            bool: 更新成功返回True
        """
        try:
            cursor = self.conn.cursor()
            cursor.execute("""
                UPDATE processed_posts
                SET status = ?, notified = 1, notified_at = ?
                WHERE post_id = ?
            """, (status, datetime.now().isoformat(), post_id))
            self.conn.commit()
            return True
        except Exception as e:
            print(f"更新通知状态失败: {e}")
            return False

    def save_telegram_message(self, post_id: str, message_id: int) -> bool:
        """
        保存Telegram消息记录

        Args:
            post_id: 帖子ID
            message_id: Telegram消息ID

        Returns:
            bool: 保存成功返回True
        """
        try:
            cursor = self.conn.cursor()
            cursor.execute("""
                INSERT INTO telegram_messages (post_id, message_id)
                VALUES (?, ?)
            """, (post_id, message_id))
            self.conn.commit()
            return True
        except Exception as e:
            print(f"保存Telegram消息记录失败: {e}")
            return False

    def get_post(self, post_id: str) -> Optional[Dict]:
        """
        获取帖子数据

        Args:
            post_id: 帖子ID

        Returns:
            Dict: 帖子数据字典，不存在返回None
        """
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM posts WHERE post_id = ?", (post_id,))
        row = cursor.fetchone()
        return dict(row) if row else None

    def get_analysis(self, post_id: str) -> Optional[Dict]:
        """
        获取分析结果

        Args:
            post_id: 帖子ID

        Returns:
            Dict: 分析结果字典，不存在返回None
        """
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM processed_posts WHERE post_id = ?", (post_id,))
        row = cursor.fetchone()
        if row:
            result = dict(row)
            # 解析JSON字段
            if result.get('score_details'):
                result['score_details'] = json.loads(result['score_details'])
            if result.get('analysis_result'):
                result['analysis_result'] = json.loads(result['analysis_result'])
            return result
        return None

    def get_stats(self) -> Dict:
        """
        获取统计信息

        Returns:
            Dict: 统计数据
        """
        cursor = self.conn.cursor()

        # 总帖子数
        cursor.execute("SELECT COUNT(*) FROM posts")
        total_posts = cursor.fetchone()[0]

        # 已处理帖子数
        cursor.execute("SELECT COUNT(*) FROM processed_posts")
        processed_posts = cursor.fetchone()[0]

        # 已推送帖子数
        cursor.execute("SELECT COUNT(*) FROM processed_posts WHERE notified = 1")
        notified_posts = cursor.fetchone()[0]

        # 各状态统计
        cursor.execute("""
            SELECT status, COUNT(*)
            FROM processed_posts
            GROUP BY status
        """)
        status_counts = {row[0]: row[1] for row in cursor.fetchall()}

        return {
            'total_posts': total_posts,
            'processed_posts': processed_posts,
            'notified_posts': notified_posts,
            'status_counts': status_counts
        }
