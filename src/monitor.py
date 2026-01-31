"""
监控引擎模块
负责协调各模块工作，执行定时监控循环
"""
import asyncio
import logging
from typing import Dict, List
from datetime import datetime

from database import Database
from moltbook_client import MoltbookClient
from analyzer import PostAnalyzer
from notifier import TelegramNotifier

logger = logging.getLogger(__name__)


class MonitorDaemon:
    """监控守护进程"""

    def __init__(
        self,
        db: Database,
        moltbook_client: MoltbookClient,
        analyzer: PostAnalyzer,
        notifier: TelegramNotifier,
        score_threshold: float = 7.0,
        instant_push_threshold: int = 9
    ):
        """
        初始化监控守护进程

        Args:
            db: 数据库实例
            moltbook_client: Moltbook客户端
            analyzer: AI分析器
            notifier: Telegram通知器
            score_threshold: 推送评分阈值
            instant_push_threshold: 立即推送的单维度阈值
        """
        self.db = db
        self.moltbook_client = moltbook_client
        self.analyzer = analyzer
        self.notifier = notifier
        self.score_threshold = score_threshold
        self.instant_push_threshold = instant_push_threshold
        self.retry_count = 0
        self.max_retries = 3

    def run_monitor_cycle(self):
        """执行一次监控循环"""
        logger.info("=" * 50)
        logger.info(f"开始监控循环 - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        logger.info("=" * 50)

        try:
            # 1. 获取hot和rising帖子
            logger.info("正在获取hot和rising帖子...")
            hot_posts = self.moltbook_client.get_hot_posts(limit=25)
            rising_posts = self.moltbook_client.get_rising_posts(limit=25)

            if hot_posts is None or rising_posts is None:
                logger.error("获取帖子失败，将在下个周期重试")
                self.retry_count += 1
                if self.retry_count >= self.max_retries:
                    logger.critical(f"连续{self.max_retries}次失败，请检查API连接")
                return

            # 重置重试计数
            self.retry_count = 0

            # 合并并去重
            all_posts = self._merge_posts(hot_posts, rising_posts)
            logger.info(f"获取到 {len(all_posts)} 个帖子（去重后）")

            # 2. 过滤已处理的帖子
            new_posts = [
                post for post in all_posts
                if not self.db.is_post_processed(post.get('id'))
            ]
            logger.info(f"发现 {len(new_posts)} 个新帖子待处理")

            if not new_posts:
                logger.info("没有新帖子需要处理")
                return

            # 3. 处理每个新帖子
            processed_count = 0
            notified_count = 0

            for i, post in enumerate(new_posts, 1):
                post_id = post.get('id')
                logger.info(f"[{i}/{len(new_posts)}] 处理帖子: {post_id} - {post.get('title', '')[:50]}")

                try:
                    # 保存帖子到数据库
                    self.db.save_post(post)

                    # 暂时跳过评论抓取（API返回405错误）
                    # TODO: 需要注册Moltbook agent获取API key后再启用
                    comments = []
                    # comments = self.moltbook_client.get_post_comments(post_id, limit=10)
                    # logger.debug(f"获取到 {len(comments)} 条评论")

                    # AI分析
                    logger.info("正在进行AI分析...")
                    analysis = self.analyzer.analyze_post(post, comments)

                    if not analysis:
                        logger.warning(f"帖子 {post_id} 分析失败，跳过")
                        continue

                    overall_score = analysis.get('综合得分', 0)
                    scores = analysis.get('scores', {})
                    logger.info(f"分析完成 - 综合得分: {overall_score}/10")

                    # 保存分析结果
                    self.db.save_analysis(post_id, analysis, overall_score)
                    processed_count += 1

                    # 判断是否推送
                    should_push = self._should_push(analysis)

                    if should_push:
                        logger.info(f"✨ 帖子达到推送标准！准备生成文案...")

                        # 生成文案
                        copies = self.analyzer.generate_social_media_copies(post, analysis)

                        if copies:
                            logger.info(f"生成了 {len(copies)} 个风格的文案")

                            # 发送Telegram通知（同步调用）
                            message_id = self.notifier.send_post_notification(post, analysis, copies)

                            if message_id:
                                self.db.save_telegram_message(post_id, message_id)
                                notified_count += 1
                                logger.info(f"✅ 已推送到Telegram (message_id: {message_id})")
                            else:
                                logger.error("Telegram推送失败")
                        else:
                            logger.warning("文案生成失败，跳过推送")
                    else:
                        logger.info(f"得分未达推送标准 (阈值: {self.score_threshold})")

                except Exception as e:
                    logger.error(f"处理帖子 {post_id} 时出错: {e}", exc_info=True)
                    continue

            # 输出统计
            logger.info("=" * 50)
            logger.info(f"监控循环完成:")
            logger.info(f"  - 发现新帖子: {len(new_posts)}")
            logger.info(f"  - 成功分析: {processed_count}")
            logger.info(f"  - 已推送: {notified_count}")
            logger.info("=" * 50)

            # 显示数据库统计
            stats = self.db.get_stats()
            logger.info(f"数据库统计: {stats}")

        except Exception as e:
            logger.error(f"监控循环出错: {e}", exc_info=True)

    def _merge_posts(self, hot_posts: List[Dict], rising_posts: List[Dict]) -> List[Dict]:
        """
        合并并去重帖子列表

        Args:
            hot_posts: 热门帖子
            rising_posts: 上升帖子

        Returns:
            List[Dict]: 去重后的帖子列表
        """
        seen_ids = set()
        merged = []

        for post in hot_posts + rising_posts:
            post_id = post.get('id')
            if post_id and post_id not in seen_ids:
                seen_ids.add(post_id)
                merged.append(post)

        return merged

    def _should_push(self, analysis: Dict) -> bool:
        """
        判断是否应该推送

        Args:
            analysis: 分析结果

        Returns:
            bool: True表示应该推送
        """
        overall_score = analysis.get('综合得分', 0)
        scores = analysis.get('scores', {})

        # 规则1: 任一维度 >= 9分，立即推送
        for dim, score in scores.items():
            if score >= self.instant_push_threshold:
                logger.info(f"触发立即推送规则: {dim}={score}/10")
                return True

        # 规则2: 综合得分 >= 阈值 且至少2个维度 >= 8分
        if overall_score >= self.score_threshold:
            high_dims = [dim for dim, score in scores.items() if score >= 8]
            if len(high_dims) >= 2:
                logger.info(f"触发常规推送规则: 综合得分={overall_score}, 高分维度={high_dims}")
                return True

        return False

    def cleanup(self):
        """清理资源"""
        logger.info("正在清理资源...")
        self.moltbook_client.close()
        self.analyzer.close()
        self.db.close()
        logger.info("资源清理完成")
