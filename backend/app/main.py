from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from app.core.config import settings as app_settings
from app.api import auth, cases, reminders, documents, statistics, chat, users, audit, court_reminders, handlers
from app.api import settings as settings_api
import os

app = FastAPI(
    title=app_settings.PROJECT_NAME,
    version=app_settings.VERSION,
    openapi_url=f"{app_settings.API_V1_STR}/openapi.json"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix=f"{app_settings.API_V1_STR}/auth", tags=["认证"])
app.include_router(cases.router, prefix=f"{app_settings.API_V1_STR}/cases", tags=["案件管理"])
app.include_router(reminders.router, prefix=f"{app_settings.API_V1_STR}/reminders", tags=["提醒通知"])
app.include_router(documents.router, prefix=f"{app_settings.API_V1_STR}/documents", tags=["文档管理"])
app.include_router(statistics.router, prefix=f"{app_settings.API_V1_STR}/statistics", tags=["数据统计"])
app.include_router(chat.router, prefix=f"{app_settings.API_V1_STR}/chat", tags=["AI助手"])
app.include_router(users.router, prefix=f"{app_settings.API_V1_STR}/users", tags=["用户管理"])
app.include_router(audit.router, prefix=f"{app_settings.API_V1_STR}/audit", tags=["操作日志"])
app.include_router(court_reminders.router, prefix=f"{app_settings.API_V1_STR}/court-reminders", tags=["开庭提醒"])
app.include_router(handlers.router, prefix=f"{app_settings.API_V1_STR}/handlers", tags=["承办人管理"])
app.include_router(settings_api.router, prefix=f"{app_settings.API_V1_STR}/settings", tags=["系统设置"])


@app.on_event("startup")
def startup_event():
    from app.services.scheduler import CourtReminderScheduler
    CourtReminderScheduler.start_scheduler()


@app.get("/")
def root():
    return {
        "message": "法务台账管理系统 API",
        "version": app_settings.VERSION,
        "docs": f"{app_settings.API_V1_STR}/docs"
    }


@app.get("/health")
def health_check():
    return {"status": "healthy"}

FRONTEND_DIST = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "..", "frontend", "frontend", "dist")

if os.path.exists(FRONTEND_DIST):
    app.mount("/static", StaticFiles(directory=os.path.join(FRONTEND_DIST, "assets")), name="static")

    @app.get("/{full_path:path}")
    def serve_frontend(full_path: str):
        file_path = os.path.join(FRONTEND_DIST, full_path)
        if os.path.exists(file_path) and os.path.isfile(file_path):
            return FileResponse(file_path)
        return FileResponse(os.path.join(FRONTEND_DIST, "index.html"))
