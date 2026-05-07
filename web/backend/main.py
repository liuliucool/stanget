from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from web.backend.database import engine, Base
from web.backend.routers import auth, analysis, config, users, reports

# Create tables
Base.metadata.create_all(bind=engine)

app = FastAPI(title="TradingAgents API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix="/api/auth", tags=["认证"])
app.include_router(analysis.router, prefix="/api/analysis", tags=["分析任务"])
app.include_router(reports.router, prefix="/api/reports", tags=["报告"])
app.include_router(config.router, prefix="/api/config", tags=["系统配置"])
app.include_router(users.router, prefix="/api/users", tags=["用户管理"])


@app.get("/api/health")
def health():
    return {"status": "ok"}
