#!/bin/bash

echo "启动法务台账管理系统..."

echo "启动后端服务..."
cd backend
source venv/bin/activate 2>/dev/null || echo "虚拟环境不存在，请先创建"
uvicorn app.main:app --reload --port 8000 &
BACKEND_PID=$!

echo "启动前端服务..."
cd ../frontend
npm run dev &
FRONTEND_PID=$!

echo "系统已启动！"
echo "后端服务: http://localhost:8000"
echo "前端服务: http://localhost:3000"
echo "API文档: http://localhost:8000/docs"
echo ""
echo "按 Ctrl+C 停止所有服务"

trap "kill $BACKEND_PID $FRONTEND_PID; exit" INT TERM

wait
