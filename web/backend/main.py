import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .database import engine, Base
from .routers import auth, analysis, config, users, reports, ws, stock, prompts, collectors, data_io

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
    # Create all tables (web backend + data collection)
    Base.metadata.create_all(bind=engine)
    from tradingagents.dataflows.db_models import DataCollectionBase
    DataCollectionBase.metadata.create_all(bind=engine)

    # Auto-migrate: add missing columns to existing tables
    from sqlalchemy import text, inspect as sa_inspect
    inspector = sa_inspect(engine)
    with engine.connect() as conn:
        # collector_registry.fields
        existing_cols = {c["name"] for c in inspector.get_columns("collector_registry")}
        if "fields" not in existing_cols:
            conn.execute(text("ALTER TABLE collector_registry ADD COLUMN fields JSON"))
            conn.commit()

        # stock_ohlcv: amount, amplitude, change_pct, change
        if "stock_ohlcv" in inspector.get_table_names():
            ohlcv_cols = {c["name"] for c in inspector.get_columns("stock_ohlcv")}
            for col in ["amount", "amplitude", "change_pct", "change"]:
                if col not in ohlcv_cols:
                    conn.execute(text(f"ALTER TABLE stock_ohlcv ADD COLUMN {col} REAL"))
                    conn.commit()

        # analysis_tasks: batch_id
        if "analysis_tasks" in inspector.get_table_names():
            task_cols = {c["name"] for c in inspector.get_columns("analysis_tasks")}
            if "batch_id" not in task_cols:
                conn.execute(text("ALTER TABLE analysis_tasks ADD COLUMN batch_id VARCHAR"))
                conn.commit()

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

    # Sync collector registry table from Python registry
    import tradingagents.collectors.implementations  # noqa: F401 — trigger collector registration
    from web.backend.services.collector_service import CollectorService
    collector_service = CollectorService()
    db2 = SessionLocal()
    try:
        collector_service.sync_registry(db2)
    finally:
        db2.close()

    # Seed default collector configs
    from web.backend.services.config_service import ConfigService
    config_service = ConfigService()
    db3 = SessionLocal()
    try:
        config_service.seed_defaults(db3)
    finally:
        db3.close()


app.include_router(auth.router, prefix="/api/auth", tags=["认证"])
app.include_router(analysis.router, prefix="/api/analysis", tags=["分析任务"])
app.include_router(reports.router, prefix="/api/reports", tags=["报告"])
app.include_router(config.router, prefix="/api/config", tags=["系统配置"])
app.include_router(users.router, prefix="/api/users", tags=["用户管理"])
app.include_router(ws.router, prefix="/ws", tags=["WebSocket"])
app.include_router(stock.router, prefix="/api/stock", tags=["行情数据"])
app.include_router(prompts.router, prefix="/api/prompts", tags=["Prompt管理"])
app.include_router(collectors.router, prefix="/api/collectors", tags=["数据采集"])
app.include_router(data_io.router, prefix="/api/data", tags=["数据导入导出"])


@app.get("/api/health")
def health():
    return {"status": "ok"}
