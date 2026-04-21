from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.api import auth, cases, reminders, documents, statistics, chat, users, audit

app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    openapi_url=f"{settings.API_V1_STR}/openapi.json"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix=f"{settings.API_V1_STR}/auth", tags=["认证"])
app.include_router(cases.router, prefix=f"{settings.API_V1_STR}/cases", tags=["案件管理"])
app.include_router(reminders.router, prefix=f"{settings.API_V1_STR}/reminders", tags=["提醒通知"])
app.include_router(documents.router, prefix=f"{settings.API_V1_STR}/documents", tags=["文档管理"])
app.include_router(statistics.router, prefix=f"{settings.API_V1_STR}/statistics", tags=["数据统计"])
app.include_router(chat.router, prefix=f"{settings.API_V1_STR}/chat", tags=["AI助手"])
app.include_router(users.router, prefix=f"{settings.API_V1_STR}/users", tags=["用户管理"])
app.include_router(audit.router, prefix=f"{settings.API_V1_STR}/audit", tags=["操作日志"])


@app.get("/")
def root():
    return {
        "message": "法务台账管理系统 API",
        "version": settings.VERSION,
        "docs": f"{settings.API_V1_STR}/docs"
    }


@app.get("/health")
def health_check():
    return {"status": "healthy"}
