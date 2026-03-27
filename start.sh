#!/bin/bash
# PetStore 一键启动脚本

echo "🐾 PetStore 智能宠物商店启动器"
echo "================================"

# 检查是否已在运行
if pgrep -f "python3 app_simple.py" > /dev/null; then
    echo "✅ 应用已在运行!"
    echo ""
    echo "访问地址:"
    echo "  - Web 界面: http://localhost:5000"
    echo "  - API 状态: http://localhost:5000/api/stats"
    echo ""
    exit 0
fi

cd /root/.openclaw/workspace/petstore-app

echo "📦 检查依赖..."
python3 -c "import flask, mysql.connector, PIL, numpy" 2>/dev/null || pip3 install --break-system-packages Flask mysql-connector-python Pillow numpy 2>&1 | tail -3

echo ""
echo "🚀 启动应用..."
nohup python3 app_simple.py > /tmp/petstore.log 2>&1 &

sleep 3

# 检查是否成功启动
if curl -s http://localhost:5000/api/stats > /dev/null; then
    echo "✅ 启动成功!"
    echo ""
    echo "访问地址:"
    echo "  - Web 界面: http://localhost:5000"
    echo "  - API 状态: http://localhost:5000/api/stats"
    echo ""
    echo "查看日志: tail -f /tmp/petstore.log"
else
    echo "❌ 启动可能失败，查看日志:"
    tail -20 /tmp/petstore.log
fi
