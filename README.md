# 法务台账管理系统

一个完整的法务部门台账管理系统，支持案件管理、期限提醒、多人协作等功能。

## 技术栈

### 后端
- FastAPI - 现代、快速的 Web 框架
- SQLAlchemy - ORM
- PostgreSQL - 数据库
- Redis - 缓存和任务队列
- Celery - 异步任务处理

### 前端
- React 18
- TypeScript
- Ant Design - UI 组件库
- React Query - 数据获取
- Zustand - 状态管理

## 功能特性

### 核心功能
1. **分级分类管理**
   - 按案件类型分类：诉讼（非经销商/经销商/劳动/非诉）、仲裁、执行、知识产权等
   - 按风险等级分级：重大、普通、小额
   - 按阶段分类：立案、一审、二审、再审、执行、已结案

2. **自动计算期限和提醒**
   - 自动计算举证期限、上诉期、再审期限
   - 期限届满前7天、3天、1天多级提醒
   - 支持邮件/企业微信/微信多渠道推送

3. **多人同时可视化**
   - 案件看板：列表视图
   - 权限分级：部门负责人看全部、承办人看自己的、管理层看重大案件
   - 实时更新

4. **新进展自动对比**
   - 每次更新进展时，系统自动高亮显示变更内容
   - 生成案件动态时间轴

## 快速开始

### 后端设置

1. 安装依赖：
```bash
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

2. 配置环境变量：
```bash
cp .env.example .env
# 编辑 .env 文件，配置数据库连接等
```

3. 初始化数据库：
```bash
python -c "from app.init_db import init_db; init_db()"
```

4. 启动后端服务：
```bash
uvicorn app.main:app --reload --port 8000
```

### 前端设置

1. 安装依赖：
```bash
cd frontend
npm install
```

2. 启动开发服务器：
```bash
npm run dev
```

3. 访问 http://localhost:3000

## API 文档

启动后端服务后，访问以下地址查看 API 文档：
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## 项目结构

```
.
├── backend/
│   ├── app/
│   │   ├── api/          # API 路由
│   │   ├── core/         # 核心配置
│   │   ├── models/       # 数据库模型
│   │   ├── schemas/      # Pydantic 模型
│   │   ├── services/     # 业务逻辑
│   │   └── main.py       # 应用入口
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── api/          # API 调用
│   │   ├── components/   # React 组件
│   │   ├── layouts/      # 布局组件
│   │   ├── pages/        # 页面组件
│   │   ├── store/        # 状态管理
│   │   ├── types/        # TypeScript 类型
│   │   └── App.tsx       # 应用入口
│   └── package.json
└── README.md
```

## 许可证

MIT
