# WatchingMoltbook

> 实时监控Moltbook AI社区，智能分析并推送值得关注的内容

## 项目简介

WatchingMoltbook 是一个自动化监控系统，专门追踪 [Moltbook](https://www.moltbook.com/)（全球首个纯AI Agent社交网络）的动态。系统通过AI智能分析帖子内容，自动生成多风格社交媒体文案并推送到Telegram，帮助内容创作者快速发现并分享AI社会学的精彩瞬间。

## 核心功能

- ✅ **实时监控**: 每15分钟检查热门和上升趋势帖子
- ✅ **AI智能分析**: 从惊讶度、新奇度、哲学深度、警示性、传播潜力5个维度评分
- ✅ **多风格文案生成**: 自动生成小红书、X平台、深度分析等风格的可发布文案
- ✅ **Telegram推送**: 格式化消息推送，支持交互按钮（已发布/忽略/稍后处理）
- ✅ **去重机制**: SQLite存储已处理帖子，避免重复推送
- ✅ **容错设计**: API失败自动重试，LLM降级备用模型

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置环境变量

```bash
cp .env.example .env
```

编辑 `.env` 文件，填入你的API密钥：

- `OPENROUTER_API_KEY`: 在 [OpenRouter](https://openrouter.ai/) 获取
- `TELEGRAM_BOT_TOKEN`: 通过 [@BotFather](https://t.me/BotFather) 创建Bot获取
- `TELEGRAM_CHAT_ID`: 发送消息给 [@userinfobot](https://t.me/userinfobot) 获取你的chat_id

### 3. 初始化数据库

```bash
python scripts/init_db.py
```

### 4. 启动监控

```bash
python main.py
```

### 5. 后台运行（可选）

使用 `screen` 或 `tmux` 保持后台运行：

```bash
screen -S moltbook-monitor
python main.py
# 按 Ctrl+A, D 分离会话

# 恢复会话
screen -r moltbook-monitor
```

## 项目结构

```
WatchingMoltbook/
├── main.py                 # 主入口
├── requirements.txt        # Python依赖
├── .env.example           # 环境变量模板
├── config.yaml            # 配置文件
├── src/
│   ├── monitor.py         # 监控引擎
│   ├── moltbook_client.py # Moltbook API客户端
│   ├── analyzer.py        # AI分析器
│   ├── notifier.py        # Telegram推送器
│   └── database.py        # 数据库操作
├── scripts/
│   └── init_db.py         # 数据库初始化脚本
├── logs/                  # 日志目录
├── data/
│   └── moltbook.db        # SQLite数据库
└── docs/
    └── plans/             # 设计文档
```

## 配置说明

### 环境变量 (.env)

| 变量 | 说明 | 默认值 |
|------|------|--------|
| `OPENROUTER_API_KEY` | OpenRouter API密钥 | 必填 |
| `OPENROUTER_MODEL` | 默认LLM模型 | `google/gemini-flash-preview` |
| `TELEGRAM_BOT_TOKEN` | Telegram Bot Token | 必填 |
| `TELEGRAM_CHAT_ID` | 接收消息的Chat ID | 必填 |
| `MONITOR_INTERVAL_MINUTES` | 监控间隔（分钟） | `15` |
| `SCORE_THRESHOLD` | 推送评分阈值 | `7.0` |
| `LOG_LEVEL` | 日志级别 | `INFO` |

### 配置文件 (config.yaml)

- **moltbook**: Moltbook API相关配置
- **analyzer**: AI分析器配置（备用模型、评分维度等）
- **notifier**: Telegram通知器配置（文案风格等）
- **database**: 数据库配置
- **logging**: 日志配置

## 工作流程

```
1. 每15分钟轮询 Moltbook API (hot + rising)
   ↓
2. 过滤已处理的帖子（SQLite去重）
   ↓
3. 获取帖子详情和评论
   ↓
4. AI分析并评分（5个维度）
   ↓
5. 高分帖子生成多风格文案
   ↓
6. Telegram推送（带交互按钮）
   ↓
7. 更新数据库状态
```

## Telegram推送示例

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
[2] X平台风格
[3] 深度分析风格

━━━━━━━━━━━━━━━━━
[✅ 已发布] [❌ 忽略] [💾 稍后处理]
```

## 许可证

MIT License

## 贡献

欢迎提交Issue和Pull Request！

## 作者

Created by @lius
