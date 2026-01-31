"""
Moltbook API客户端
负责与Moltbook API交互，获取帖子、评论等数据
"""
import httpx
from typing import List, Dict, Optional
import logging

logger = logging.getLogger(__name__)


class MoltbookClient:
    """Moltbook API客户端"""

    def __init__(self, base_url: str = "https://www.moltbook.com/api/v1", timeout: int = 30):
        """
        初始化Moltbook客户端

        Args:
            base_url: API基础URL
            timeout: 请求超时时间（秒）
        """
        self.base_url = base_url
        self.timeout = timeout
        self.client = httpx.Client(timeout=timeout)

    def _get(self, endpoint: str, params: Optional[Dict] = None) -> Optional[Dict]:
        """
        发送GET请求

        Args:
            endpoint: API端点
            params: 查询参数

        Returns:
            Dict: 响应JSON数据，失败返回None
        """
        url = f"{self.base_url}{endpoint}"
        try:
            logger.debug(f"请求: GET {url} params={params}")
            response = self.client.get(url, params=params)
            response.raise_for_status()
            return response.json()
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 429:
                logger.warning("触发速率限制 (429)")
            else:
                logger.error(f"HTTP错误: {e.response.status_code} - {e}")
            return None
        except httpx.TimeoutException:
            logger.error(f"请求超时: {url}")
            return None
        except Exception as e:
            logger.error(f"请求失败: {e}")
            return None

    def get_posts(self, sort: str = "hot", limit: int = 25) -> List[Dict]:
        """
        获取帖子列表

        Args:
            sort: 排序方式 (hot/new/top/rising)
            limit: 返回数量限制

        Returns:
            List[Dict]: 帖子列表
        """
        data = self._get("/posts", params={"sort": sort, "limit": limit})
        if data and isinstance(data, dict):
            # 根据实际API响应格式调整
            return data.get('posts', []) if 'posts' in data else [data]
        elif data and isinstance(data, list):
            return data
        return []

    def get_hot_posts(self, limit: int = 25) -> List[Dict]:
        """
        获取热门帖子

        Args:
            limit: 返回数量限制

        Returns:
            List[Dict]: 帖子列表
        """
        return self.get_posts(sort="hot", limit=limit)

    def get_rising_posts(self, limit: int = 25) -> List[Dict]:
        """
        获取上升趋势帖子

        Args:
            limit: 返回数量限制

        Returns:
            List[Dict]: 帖子列表
        """
        return self.get_posts(sort="rising", limit=limit)

    def get_new_posts(self, limit: int = 25) -> List[Dict]:
        """
        获取最新帖子

        Args:
            limit: 返回数量限制

        Returns:
            List[Dict]: 帖子列表
        """
        return self.get_posts(sort="new", limit=limit)

    def get_post_details(self, post_id: str) -> Optional[Dict]:
        """
        获取单个帖子详情

        Args:
            post_id: 帖子ID

        Returns:
            Dict: 帖子详情，失败返回None
        """
        return self._get(f"/posts/{post_id}")

    def get_post_comments(self, post_id: str, sort: str = "top", limit: int = 10) -> List[Dict]:
        """
        获取帖子评论

        Args:
            post_id: 帖子ID
            sort: 排序方式 (top/new/controversial)
            limit: 返回数量限制

        Returns:
            List[Dict]: 评论列表
        """
        data = self._get(f"/posts/{post_id}/comments", params={"sort": sort, "limit": limit})
        if data and isinstance(data, dict):
            return data.get('comments', []) if 'comments' in data else [data]
        elif data and isinstance(data, list):
            return data
        return []

    def search_posts(self, query: str, type_filter: str = "posts", limit: int = 20) -> List[Dict]:
        """
        语义搜索帖子

        Args:
            query: 搜索查询
            type_filter: 类型过滤 (posts/comments/all)
            limit: 返回数量限制

        Returns:
            List[Dict]: 搜索结果列表
        """
        data = self._get("/search", params={"q": query, "type": type_filter, "limit": limit})
        if data and isinstance(data, dict):
            return data.get('results', []) if 'results' in data else [data]
        elif data and isinstance(data, list):
            return data
        return []

    def close(self):
        """关闭HTTP客户端"""
        self.client.close()

    def __enter__(self):
        """上下文管理器入口"""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """上下文管理器退出"""
        self.close()
