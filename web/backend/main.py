import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .database import engine, Base
from .routers import auth, analysis, config, users, reports, ws, stock, prompts

app = FastAPI(title="TradingAgents API", version="1.0.0")

cors_origins = os.getenv("CORS_ORIGINS", "http://localhost:5173,http://localhost:3000").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def on_startup():
    # Create all tables
    Base.metadata.create_all(bind=engine)

    # Seed default prompts
    from web.backend.services.prompt_service import seed_default_prompts
    from web.backend.database import SessionLocal

    db = SessionLocal()
    try:
        seed_default_prompts(db)
    finally:
        db.close()

    # Init PromptRegistry with session factory
    from tradingagents.agents.utils.prompt_registry import init_prompt_registry
    init_prompt_registry(SessionLocal)


app.include_router(auth.router, prefix="/api/auth", tags=["认证"])
app.include_router(analysis.router, prefix="/api/analysis", tags=["分析任务"])
app.include_router(reports.router, prefix="/api/reports", tags=["报告"])
app.include_router(config.router, prefix="/api/config", tags=["系统配置"])
app.include_router(users.router, prefix="/api/users", tags=["用户管理"])
app.include_router(ws.router, prefix="/ws", tags=["WebSocket"])
app.include_router(stock.router, prefix="/api/stock", tags=["行情数据"])
app.include_router(prompts.router, prefix="/api/prompts", tags=["Prompt管理"])


@app.get("/api/health")
def health():
    return {"status": "ok"}
