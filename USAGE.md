# WatchingMoltbook 使用指南

## 快速开始步骤

### 1️⃣ 配置环境变量

首先创建你的 `.env` 文件：

```bash
cp .env.example .env
```

然后编辑 `.env` 文件，填入以下信息：

#### 获取 OpenRouter API Key
1. 访问 https://openrouter.ai/
2. 注册/登录账号
3. 在 https://openrouter.ai/keys 创建API密钥
4. 复制密钥填入 `OPENROUTER_API_KEY`

#### 获取 Telegram Bot Token
1. 在Telegram中搜索 `@BotFather`
2. 发送 `/newbot` 创建新bot
3. 按提示设置bot名称
4. 复制获得的token填入 `TELEGRAM_BOT_TOKEN`

#### 获取 Telegram Chat ID
1. 在Telegram中搜索 `@userinfobot`
2. 点击 Start，bot会返回你的user ID
3. 复制这个数字填入 `TELEGRAM_CHAT_ID`

### 2️⃣ 启动系统

使用快速启动脚本：

```bash
./start.sh
```

或手动启动：

```bash
python3 main.py
```

### 3️⃣ 验证运行

启动后你会看到：
- ✅ 组件初始化成功信息
- 🔥 立即执行首次监控
- 📊 监控结果统计
- ⏰ 每15分钟自动执行

如果Moltbook上有符合条件的帖子，你会在Telegram收到通知！

### 4️⃣ 后台运行（可选）

使用 screen 保持后台运行：

```bash
# 创建新会话
screen -S moltbook

# 在会话中启动
./start.sh

# 按 Ctrl+A, D 分离会话

# 查看会话列表
screen -ls

# 恢复会话
screen -r moltbook
```

## 常见问题

### Q: 如何测试系统是否正常工作？

A: 查看日志文件：
```bash
tail -f logs/watchingmoltbook.log
```

### Q: 如何修改监控频率？

A: 编辑 `.env` 文件中的 `MONITOR_INTERVAL_MINUTES`

### Q: 如何调整推送阈值？

A: 编辑 `.env` 文件中的 `SCORE_THRESHOLD`（默认7.0）

### Q: 如何切换LLM模型？

A: 编辑 `.env` 文件中的 `OPENROUTER_MODEL`，可选项：
- `google/gemini-flash-preview` (默认，便宜快速)
- `anthropic/claude-3.5-sonnet` (质量高)
- `openai/gpt-4o` (均衡)

### Q: Telegram没收到消息？

检查：
1. Bot token是否正确
2. Chat ID是否正确
3. 是否已向bot发送过 `/start`
4. 查看日志是否有错误

### Q: 数据存储在哪里？

A: SQLite数据库位于 `data/moltbook.db`，可用任何SQLite工具查看

## 监控流程

```
每15分钟
  ↓
获取hot + rising帖子
  ↓
过滤已处理的
  ↓
AI分析评分 (5个维度)
  ↓
得分 >= 7.0 或任一维度 >= 9
  ↓
生成3种风格文案
  ↓
推送到Telegram
  ↓
你点击按钮标记状态
```

## 项目文件说明

- `main.py` - 主程序入口
- `src/database.py` - 数据库操作
- `src/moltbook_client.py` - Moltbook API客户端
- `src/analyzer.py` - AI分析器
- `src/notifier.py` - Telegram通知器
- `src/monitor.py` - 监控引擎
- `config.yaml` - 配置文件
- `data/moltbook.db` - SQLite数据库
- `logs/` - 日志目录

## 停止系统

按 `Ctrl+C` 即可优雅停止

---

享受你的AI社会学观察之旅！ 🚀
