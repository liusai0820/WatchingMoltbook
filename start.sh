#!/bin/bash
# 快速启动脚本

echo "🚀 正在启动 WatchingMoltbook 监控系统..."

# 检查.env文件
if [ ! -f .env ]; then
    echo "❌ 错误: 未找到 .env 文件"
    echo "请先复制 .env.example 为 .env 并填入你的API密钥："
    echo ""
    echo "  cp .env.example .env"
    echo "  # 然后编辑 .env 文件"
    echo ""
    exit 1
fi

# 检查依赖
if ! python3 -c "import httpx" 2>/dev/null; then
    echo "📦 正在安装依赖..."
    pip3 install -r requirements.txt
fi

# 启动监控
echo ""
echo "✅ 准备就绪，启动监控..."
python3 main.py
