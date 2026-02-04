#!/bin/bash

echo "🛠  准备高并发压测环境..."

# 检查 venv 是否存在，不存在则创建
if [ ! -d "venv" ]; then
    echo "📦 创建 Python 虚拟环境..."
    python3 -m venv venv
fi

# 激活环境
source venv/bin/activate

# 安装高性能依赖
# aiohttp: 异步HTTP客户端
# uvloop: 替代标准 asyncio 循环，性能接近 Go/Node.js
echo "⬇️  安装/更新依赖 (aiohttp, uvloop)..."
pip install aiohttp uvloop > /dev/null 2>&1

echo "🚀 准备发射! (按 Ctrl+C 停止)"
echo "---------------------------------"

# 启动压测脚本
python3 load_gen.py
