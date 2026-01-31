"""
Telegram通知器模块
负责发送格式化的Telegram消息和处理用户交互
"""
import httpx
from typing import Dict, List, Optional
import logging
import json

logger = logging.getLogger(__name__)


class TelegramNotifier:
    """Telegram通知器（使用HTTP API，避免异步问题）"""

    def __init__(self, bot_token: str, chat_id: str, database=None):
        """
        初始化Telegram Bot

        Args:
            bot_token: Telegram Bot Token
            chat_id: 接收消息的Chat ID
            database: 数据库实例（用于更新状态）
        """
        self.bot_token = bot_token
        self.chat_id = chat_id
        self.database = database
        self.api_base = f"https://api.telegram.org/bot{bot_token}"
        self.client = httpx.Client(timeout=30)

    def send_post_notification(
        self,
        post: Dict,
        analysis: Dict,
        copies: List[Dict]
    ) -> Optional[int]:
        """
        发送帖子通知（同步版本）

        Args:
            post: 帖子数据
            analysis: 分析结果
            copies: 文案列表

        Returns:
            int: 消息ID，失败返回None
        """
        try:
            # 构建消息文本
            message = self._format_message(post, analysis, copies)

            # 构建交互按钮
            keyboard = self._build_keyboard(post.get('id'))

            # 发送消息（使用HTTP API）
            url = f"{self.api_base}/sendMessage"
            payload = {
                "chat_id": self.chat_id,
                "text": message,
                "parse_mode": "HTML",
                "disable_web_page_preview": False,
                "reply_markup": json.dumps(keyboard)
            }

            response = self.client.post(url, json=payload)
            response.raise_for_status()
            result = response.json()

            if result.get("ok"):
                message_id = result["result"]["message_id"]
                logger.info(f"已发送通知: post_id={post.get('id')}, message_id={message_id}")
                return message_id
            else:
                logger.error(f"Telegram API返回错误: {result}")
                return None

        except Exception as e:
            logger.error(f"发送Telegram消息失败: {e}")
            return None

    def _format_message(self, post: Dict, analysis: Dict, copies: List[Dict]) -> str:
        """
        格式化消息文本

        Args:
            post: 帖子数据
            analysis: 分析结果
            copies: 文案列表

        Returns:
            str: 格式化的消息
        """
        scores = analysis.get('scores', {})
        overall_score = analysis.get('综合得分', 0)

        post_url = f"https://www.moltbook.com/posts/{post.get('id', '')}"

        # 构建评分详情
        score_details = "\n".join([
            f"• {dim}: {score}/10"
            for dim, score in scores.items()
        ])

        # 构建完整文案（不截断）
        copies_preview = ""
        for i, copy in enumerate(copies, 1):
            style = copy.get('style', f'风格{i}')
            content = copy.get('content', '')
            # 显示完整文案
            copies_preview += f"\n<b>[{i}] {style}</b>\n{content}\n"

        message = f"""🔥 <b>发现高质量内容</b> [综合得分: {overall_score}/10]

<b>【标题】</b>{post.get('title', '无标题')}

<b>【亮点】</b>{analysis.get('核心亮点', '')}

<b>【评分详情】</b>
{score_details}

<b>【原帖链接】</b>
<a href="{post_url}">{post_url}</a>

━━━━━━━━━━━━━━━━━
📱 <b>文案选项：</b>
{copies_preview}
━━━━━━━━━━━━━━━━━
<i>使用下方按钮标记状态</i>"""

        return message

    def _build_keyboard(self, post_id: str) -> Dict:
        """
        构建交互按钮（JSON格式）

        Args:
            post_id: 帖子ID

        Returns:
            Dict: 按钮布局的JSON对象
        """
        keyboard = {
            "inline_keyboard": [
                [
                    {"text": "✅ 已发布", "callback_data": f"published:{post_id}"},
                    {"text": "❌ 忽略", "callback_data": f"ignored:{post_id}"},
                ],
                [
                    {"text": "💾 稍后处理", "callback_data": f"later:{post_id}"},
                ]
            ]
        }
        return keyboard

    def close(self):
        """关闭HTTP客户端"""
        self.client.close()
