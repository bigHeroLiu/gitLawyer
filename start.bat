@echo off
echo 启动法务台账管理系统...

echo 启动后端服务...
cd backend
call venv\Scripts\activate 2>nul || echo 虚拟环境不存在，请先创建
start /b uvicorn app.main:app --reload --port 8000

echo 启动前端服务...
cd ..\frontend
start /b npm run dev

echo 系统已启动！
echo 后端服务: http://localhost:8000
echo 前端服务: http://localhost:3000
echo API文档: http://localhost:8000/docs
echo ""
echo 按任意键停止所有服务
pause >nul
