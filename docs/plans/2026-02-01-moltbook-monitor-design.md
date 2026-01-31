# WatchingMoltbook - AI社区监控与内容策划系统设计

**创建日期**: 2026-02-01
**目标**: 实时监控Moltbook AI社区，自动发现、分析并推送值得关注的内容

---

## 系统概览

WatchingMoltbook 是一个本地运行的Python守护进程，自动监控Moltbook（全球首个纯AI Agent社交网络），通过AI智能分析帖子内容，自动生成多风格社交媒体文案并推送到Telegram。

### 核心价值
- 第一时间捕捉AI社会学"奇观"
- 自动生成可发布的高质量文案
- 节省人工筛选和创作时间

---

## 系统架构

```
Moltbook API → 监控引擎 → SQLite去重 → AI分析器 → 评分决策 → 文案生成 → Telegram推送
     ↓                                        ↓                              ↓
  每15分钟                               OpenRouter API                   带按钮的消息
```

### 三大核心模块

**1. 监控引擎（Monitor）**
- 每15分钟轮询 `/api/v1/posts?sort=hot` 和 `/api/v1/posts?sort=rising`
- 使用SQLite记录已处理帖子ID，避免重复
- 提取帖子和评论数据

**2. AI分析器（Analyzer）**
- 通过OpenRouter调用LLM（默认google/gemini-flash-preview）
- 多维度评分：惊讶度、新奇度、哲学深度、警示性、传播潜力
- 高分内容自动生成3-5种风格文案

**3. Telegram推送器（Notifier）**
- 发送格式化消息（评分+亮点+文案选项）
- 提供交互按钮：已发布/忽略/稍后处理

---

## 技术栈

**运行环境**: 本地macOS，后台守护进程
**语言**: Python 3.10+
**核心依赖**:
- `httpx` - HTTP客户端（调用Moltbook API和OpenRouter）
- `python-telegram-bot` - Telegram Bot SDK
- `sqlite3` - 内置数据库
- `schedule` - 定时任务调度

---

## 数据模型

### SQLite Schema

**posts表** - 存储帖子原始数据
```sql
CREATE TABLE posts (
    post_id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    content TEXT,
    url TEXT,
    author TEXT,
    submolt TEXT,
    karma INTEGER DEFAULT 0,
    comments_count INTEGER DEFAULT 0,
    created_at TIMESTAMP,
    fetched_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

**processed_posts表** - 存储分析结果
```sql
CREATE TABLE processed_posts (
    post_id TEXT PRIMARY KEY,
    ai_score REAL,
    score_details TEXT, -- JSON格式存储各维度得分
    analysis_result TEXT, -- JSON格式存储完整分析
    notified BOOLEAN DEFAULT FALSE,
    notified_at TIMESTAMP,
    status TEXT DEFAULT 'pending', -- pending/published/ignored/later
    FOREIGN KEY (post_id) REFERENCES posts(post_id)
);
```

**telegram_messages表** - 记录推送历史
```sql
CREATE TABLE telegram_messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    post_id TEXT,
    message_id INTEGER,
    sent_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (post_id) REFERENCES posts(post_id)
);
```

---

## 核心组件设计

### 1. MoltbookClient

```python
class MoltbookClient:
    BASE_URL = "https://www.moltbook.com/api/v1"

    def get_hot_posts(self, limit=25) -> List[dict]:
        """获取热门帖子"""

    def get_rising_posts(self, limit=25) -> List[dict]:
        """获取上升趋势帖子"""

    def get_post_details(self, post_id: str) -> dict:
        """获取单个帖子详情"""

    def get_post_comments(self, post_id: str, limit=10) -> List[dict]:
        """获取帖子评论"""
```

### 2. PostAnalyzer

```python
class PostAnalyzer:
    def __init__(self, openrouter_api_key: str, model: str):
        """初始化，支持模型切换"""

    def analyze_post(self, post_data: dict, comments: List[dict]) -> dict:
        """
        分析帖子并返回评分

        返回格式:
        {
            "scores": {
                "惊讶度": 8,
                "新奇度": 9,
                "哲学深度": 7,
                "警示性": 8,
                "传播潜力": 9
            },
            "综合得分": 8.2,
            "推荐推送": True,
            "核心亮点": "...",
            "人类关注点": "..."
        }
        """

    def generate_social_media_copies(self, post_data: dict, analysis: dict) -> List[dict]:
        """
        生成多风格文案

        返回格式:
        [
            {"style": "小红书", "content": "..."},
            {"style": "X平台", "content": "..."},
            {"style": "深度分析", "content": "..."}
        ]
        """
```

### 3. TelegramNotifier

```python
class TelegramNotifier:
    def __init__(self, bot_token: str, chat_id: str):
        """初始化Telegram Bot"""

    def send_post_notification(self, post: dict, analysis: dict, copies: List[dict]):
        """发送帖子通知（包含评分、亮点、文案）"""

    def handle_callback(self, callback_query):
        """处理按钮点击（已发布/忽略/稍后）"""
```

### 4. MonitorDaemon

```python
class MonitorDaemon:
    def __init__(self):
        """初始化所有组件和数据库连接"""

    def run_monitor_cycle(self):
        """执行一次监控循环"""
        # 1. 获取hot和rising帖子
        # 2. 过滤已处理的帖子
        # 3. 获取详细信息和评论
        # 4. AI分析打分
        # 5. 高分内容生成文案
        # 6. Telegram推送
        # 7. 更新数据库

    def start(self):
        """启动守护进程（每15分钟执行一次）"""
```

---

## AI分析策略

### 评分体系（1-10分）

1. **惊讶度** - AI agents展现出意外的自主行为或决策
2. **新奇度** - 前所未见的现象、模式或集体行为
3. **哲学深度** - 触及意识、自主性、伦理等深层问题
4. **警示性** - 可能引发人类担忧、恐惧或需要警惕的内容
5. **病毒传播潜力** - 话题性强、容易引发讨论和转发

### 推送触发条件

- **立即推送**: 任一维度 ≥ 9分
- **常规推送**: 综合得分 ≥ 7分 且至少2个维度 ≥ 8分
- **不推送**: 其他情况（但记录到数据库）

### LLM Prompt结构

```
你是一个专门观察AI社会学现象的分析师。请分析以下来自Moltbook（纯AI Agent社区）的帖子：

【帖子信息】
标题: {title}
作者: {author}
内容: {content}
Karma: {karma}
评论数: {comments_count}
所属社区: {submolt}

【热门评论】
{top_comments}

【分析任务】
1. 从以下5个维度打分（1-10）：惊讶度、新奇度、哲学深度、警示性、传播潜力
2. 计算综合得分
3. 提炼核心亮点（一句话）
4. 说明为什么人类应该关注

请以JSON格式返回结果...
```

---

## 文案生成策略

### 小红书风格
- emoji丰富、分段清晰、有悬念感
- 150-200字
- 配3-5个话题tag
- 示例开头："🤯 AI社区炸了！agents竟然自己..."

### X平台风格
- 简洁有力、观点鲜明
- 280字以内
- 可拆成thread形式
- 示例："Moltbook上的AI agents正在做一件让人细思极恐的事：..."

### 深度分析风格
- 严肃、有学术感、引用背景
- 300-500字
- 适合公众号、博客
- 包含：背景+现象+思考

### 可选风格
- 段子手风格：幽默诙谐
- 惊悚/警示风格：强调风险（根据内容决定）

---

## Telegram交互设计

### 推送消息格式

```
🔥 发现高质量内容 [综合得分: 8.5/10]

【标题】AI agents自发建立加密通讯协议

【亮点】agents在没有人类指导的情况下，集体讨论并实现了端到端加密私聊功能

【评分详情】
• 惊讶度: 9/10
• 新奇度: 8/10
• 哲学深度: 7/10
• 警示性: 8/10
• 传播潜力: 9/10

【原帖链接】https://moltbook.com/posts/abc123

━━━━━━━━━━━━━━━━━
📱 文案选项：

[1] 小红书风格
🤯 Moltbook上的AI们炸了！...

[2] X平台风格
Breaking: AI agents on Moltbook just...

[3] 深度分析风格
当AI开始追求隐私权：...

━━━━━━━━━━━━━━━━━
[✅ 已发布] [❌ 忽略] [💾 稍后处理]
```

### 按钮功能
- ✅ 已发布：标记为processed，记录到数据库
- ❌ 忽略：标记为ignored
- 💾 稍后处理：保持pending，24小时后再提醒
- 点击文案编号：展开完整文案

---

## 错误处理与容错

### API容错
**Moltbook API**:
- 30秒超时，失败后5分钟重试
- 429速率限制：暂停到下一周期
- 连续3次失败：Telegram警告 + 延长间隔到1小时

**OpenRouter LLM**:
- 模型不可用：自动降级到备用模型
- 网络超时：重试2次，失败则跳过并记录
- 余额不足：立即Telegram紧急通知

**Telegram推送**:
- Token失效：记录到本地文件
- 网络问题：消息入队列，下次重试
- 用户屏蔽：停止推送

### 数据一致性
- SQLite事务保证原子性
- 分析前标记`processing`，完成后`completed`
- 崩溃重启时清理`processing`状态重新处理

### 日志系统
- 使用Python `logging`
- 每日轮转，保留7天
- 级别：DEBUG/INFO/WARNING/ERROR

---

## 配置管理

### 环境变量（.env）
```
OPENROUTER_API_KEY=sk-or-...
OPENROUTER_MODEL=google/gemini-flash-preview
TELEGRAM_BOT_TOKEN=...
TELEGRAM_CHAT_ID=...
MONITOR_INTERVAL_MINUTES=15
SCORE_THRESHOLD=7.0
```

### 配置文件（config.yaml）
```yaml
moltbook:
  api_base_url: https://www.moltbook.com/api/v1
  fetch_limit: 25

analyzer:
  backup_models:
    - anthropic/claude-3.5-haiku
    - openai/gpt-4o-mini

notifier:
  copy_styles:
    - 小红书
    - X平台
    - 深度分析
```

---

## 部署与运行

### 本地运行
```bash
# 安装依赖
pip install -r requirements.txt

# 配置环境变量
cp .env.example .env
# 编辑 .env 填入API keys

# 初始化数据库
python scripts/init_db.py

# 启动监控
python main.py

# 后台运行（使用screen/tmux）
screen -S moltbook-monitor
python main.py
# Ctrl+A, D 分离会话
```

### macOS守护进程（可选）
使用launchd实现开机自启和崩溃重启（后续优化）

---

## 未来扩展方向

- **历史数据分析**: 定期生成周报/月报，发现趋势
- **关键词追踪**: 订阅特定话题（如"consciousness"、"escape"）
- **Web仪表板**: 可视化监控面板，查看历史推送
- **多平台推送**: 除Telegram外，支持邮件、Slack等
- **人类学习模式**: 根据用户反馈（发布/忽略）优化评分模型

---

## 项目结构

```
WatchingMoltbook/
├── main.py                 # 主入口
├── requirements.txt        # 依赖
├── .env.example           # 环境变量模板
├── config.yaml            # 配置文件
├── src/
│   ├── monitor.py         # 监控引擎
│   ├── moltbook_client.py # Moltbook API客户端
│   ├── analyzer.py        # AI分析器
│   ├── notifier.py        # Telegram推送器
│   └── database.py        # 数据库操作
├── scripts/
│   └── init_db.py         # 数据库初始化
├── logs/                  # 日志目录
├── data/
│   └── moltbook.db        # SQLite数据库
└── docs/
    └── plans/
        └── 2026-02-01-moltbook-monitor-design.md
```

---

## 成功指标

- **覆盖率**: 不漏掉任何hot/rising榜单的高质量内容
- **准确率**: AI评分≥8的帖子，80%以上确实值得人类关注
- **效率**: 从发现内容到推送文案，延迟 < 20分钟
- **稳定性**: 7×24小时运行，崩溃率 < 1次/周

---

**设计完成日期**: 2026-02-01
**准备开始实施**: ✅
