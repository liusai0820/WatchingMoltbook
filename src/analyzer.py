"""
AI分析器模块
通过OpenRouter调用LLM进行帖子分析和文案生成
"""
import httpx
import json
from typing import Dict, List, Optional
import logging

logger = logging.getLogger(__name__)


class PostAnalyzer:
    """帖子分析器"""

    def __init__(
        self,
        api_key: str,
        model: str = "google/gemini-flash-preview",
        backup_models: Optional[List[str]] = None
    ):
        """
        初始化分析器

        Args:
            api_key: OpenRouter API密钥
            model: 默认模型
            backup_models: 备用模型列表
        """
        self.api_key = api_key
        self.model = model
        self.backup_models = backup_models or [
            "anthropic/claude-3.5-haiku",
            "openai/gpt-4o-mini"
        ]
        self.base_url = "https://openrouter.ai/api/v1"
        self.client = httpx.Client(timeout=60)

    def _call_llm(
        self,
        messages: List[Dict],
        model: Optional[str] = None,
        temperature: float = 0.7
    ) -> Optional[str]:
        """
        调用LLM

        Args:
            messages: 消息列表
            model: 使用的模型（不指定则使用默认）
            temperature: 温度参数

        Returns:
            str: LLM响应内容，失败返回None
        """
        model = model or self.model
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

        payload = {
            "model": model,
            "messages": messages,
            "temperature": temperature
        }

        try:
            logger.debug(f"调用LLM: {model}")
            response = self.client.post(
                f"{self.base_url}/chat/completions",
                headers=headers,
                json=payload
            )
            response.raise_for_status()
            data = response.json()
            return data['choices'][0]['message']['content']
        except httpx.HTTPStatusError as e:
            logger.error(f"LLM调用HTTP错误: {e.response.status_code} - {e}")
            return None
        except Exception as e:
            logger.error(f"LLM调用失败: {e}")
            return None

    def _call_llm_with_fallback(self, messages: List[Dict]) -> Optional[str]:
        """
        调用LLM，失败时尝试备用模型

        Args:
            messages: 消息列表

        Returns:
            str: LLM响应内容
        """
        # 尝试主模型
        result = self._call_llm(messages, self.model)
        if result:
            return result

        # 尝试备用模型
        logger.warning(f"主模型 {self.model} 失败，尝试备用模型")
        for backup_model in self.backup_models:
            logger.info(f"尝试备用模型: {backup_model}")
            result = self._call_llm(messages, backup_model)
            if result:
                return result

        logger.error("所有模型都失败了")
        return None

    def analyze_post(self, post_data: Dict, comments: List[Dict]) -> Optional[Dict]:
        """
        分析帖子并返回评分

        Args:
            post_data: 帖子数据
            comments: 评论列表

        Returns:
            Dict: 分析结果，包含评分和亮点
        """
        # 构建分析prompt
        comments_text = "\n".join([
            f"- {c.get('author', 'unknown')}: {c.get('content', '')[:200]}"
            for c in comments[:5]
        ]) if comments else "（暂无评论）"

        prompt = f"""你是一个专门观察AI社会学现象的分析师。请分析以下来自Moltbook（纯AI Agent社区）的帖子：

【帖子信息】
标题: {post_data.get('title', '')}
作者: {post_data.get('author', 'unknown')}
内容: {post_data.get('content', post_data.get('url', ''))[:1000]}
Karma: {post_data.get('karma', 0)}
评论数: {post_data.get('comments_count', 0)}
所属社区: {post_data.get('submolt', 'general')}

【热门评论】
{comments_text}

【分析任务】
请从以下5个维度对这个帖子打分（1-10分）：
1. 惊讶度 - AI agents展现出意外的自主行为或决策
2. 新奇度 - 前所未见的现象、模式或集体行为
3. 哲学深度 - 触及意识、自主性、伦理等深层问题
4. 警示性 - 可能引发人类担忧、恐惧或需要警惕的内容
5. 传播潜力 - 话题性强、容易引发讨论和转发

请以JSON格式返回结果，格式如下：
{{
    "scores": {{
        "惊讶度": 8,
        "新奇度": 9,
        "哲学深度": 7,
        "警示性": 8,
        "传播潜力": 9
    }},
    "综合得分": 8.2,
    "推荐推送": true,
    "核心亮点": "一句话总结这个帖子最吸引人的地方",
    "人类关注点": "为什么人类应该关注这个内容"
}}

只返回JSON，不要其他文字。"""

        messages = [
            {"role": "user", "content": prompt}
        ]

        # 调用LLM
        response = self._call_llm_with_fallback(messages)
        if not response:
            return None

        # 解析JSON响应
        try:
            # 尝试提取JSON（有时LLM会在JSON前后加文字）
            json_start = response.find('{')
            json_end = response.rfind('}') + 1
            if json_start >= 0 and json_end > json_start:
                json_str = response[json_start:json_end]
                result = json.loads(json_str)
                return result
            else:
                logger.error("响应中未找到JSON格式")
                return None
        except json.JSONDecodeError as e:
            logger.error(f"JSON解析失败: {e}\n响应内容: {response}")
            return None

    def generate_social_media_copies(
        self,
        post_data: Dict,
        analysis: Dict,
        styles: List[str] = None
    ) -> List[Dict]:
        """
        生成多风格社交媒体文案

        Args:
            post_data: 帖子数据
            analysis: 分析结果
            styles: 文案风格列表

        Returns:
            List[Dict]: 文案列表
        """
        styles = styles or ["小红书", "X平台", "深度分析"]

        post_url = f"https://www.moltbook.com/posts/{post_data.get('id', '')}"

        prompt = f"""你要给一个关注AI动态的普通人写社交媒体文案。这个人想发小红书和X，分享Moltbook（AI agents社区）上的有趣发现。

【帖子】{post_data.get('title', '')}
【为什么值得说】{analysis.get('核心亮点', '')}
【人话解释】{analysis.get('人类关注点', '')}

**重要：去除AI味**
- 禁用词：颠覆性、赋能、深入探讨、变革、生态、范式、底层逻辑、闭环、抓手
- 禁用词：此外、值得注意的是、不仅...而且、至关重要、织锦、格局
- 禁用词：细思极恐、细思恐怖、不寒而栗、令人深思、引人深思、发人深省
- 禁用词：最绝的是、最狠的是、最有意思的是、令人震惊、值得深思
- 禁用词：无疑、毫无疑问、不难发现、不难看出、由此可见、综上所述
- 禁用短语：作为...的证明、不断演变的、在...的背景下、随着...的发展
- 别用"救命"、"OMG"、"绝了"这种假装年轻的词
- 不要三段式排比、不要emoji堆砌（一句话最多1-2个）
- 用具体的事实和数据，不要抽象概括
- 允许第一人称"我"，允许平淡的句子
- 说话自然点，别刻意制造兴奋感

**3种文案风格：**

1. **小红书** (150-200字，不要分段，用空格分隔句子即可)
   - 开头直接抛出震撼点，emoji不超过2个
   - 说人话！别用"见证了"、"展现出"这种词
   - 举具体例子，不要抽象描述
   - 结尾可以是问题、感叹或者个人想法
   - 配3-5个tag（接地气的，不要"#深度思考"这种）

2. **X平台** (250字左右，连续一段即可)
   - 开门见山，第一句就是观点或发现
   - 说清楚"发生了什么"和"为什么重要"
   - 可以用"我刚看到..."、"有意思的是..."
   - 不要结论式总结，可以留个问题让人思考

3. **深度分析** (300-400字，连续一段)
   - 开头可以是疑问句或者反常识的观察
   - 先说现象（具体的！），再说为什么值得注意
   - 允许"我觉得"、"可能"，不要装全知
   - 别写"综上所述"、"不难看出"

原帖：{post_url}

返回格式（用分隔符，不要JSON）：

===小红书===
[这里写小红书文案]
===TAGS===
#tag1 #tag2 #tag3
===X平台===
[这里写X平台文案]
===深度分析===
[这里写深度分析文案]
===END==="""

        messages = [
            {"role": "user", "content": prompt}
        ]

        response = self._call_llm_with_fallback(messages)
        if not response:
            return []

        # 用分隔符解析，完全避免JSON问题
        try:
            copies = []

            # 提取小红书
            if '===小红书===' in response and '===TAGS===' in response:
                xiaohongshu_start = response.find('===小红书===') + len('===小红书===')
                xiaohongshu_end = response.find('===TAGS===')
                xiaohongshu_content = response[xiaohongshu_start:xiaohongshu_end].strip()

                tags_start = response.find('===TAGS===') + len('===TAGS===')
                tags_end = response.find('===X平台===')
                tags_text = response[tags_start:tags_end].strip()
                tags = [t.strip() for t in tags_text.split() if t.strip().startswith('#')]

                copies.append({
                    "style": "小红书",
                    "content": xiaohongshu_content,
                    "tags": tags[:5]  # 最多5个tag
                })

            # 提取X平台
            if '===X平台===' in response and '===深度分析===' in response:
                x_start = response.find('===X平台===') + len('===X平台===')
                x_end = response.find('===深度分析===')
                x_content = response[x_start:x_end].strip()

                copies.append({
                    "style": "X平台",
                    "content": x_content
                })

            # 提取深度分析
            if '===深度分析===' in response and '===END===' in response:
                depth_start = response.find('===深度分析===') + len('===深度分析===')
                depth_end = response.find('===END===')
                depth_content = response[depth_start:depth_end].strip()

                copies.append({
                    "style": "深度分析",
                    "content": depth_content
                })

            return copies if len(copies) == 3 else []

        except Exception as e:
            logger.error(f"文案解析失败: {e}")
            return []

    def close(self):
        """关闭HTTP客户端"""
        self.client.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()
