import datetime
from pathlib import Path
from typing import Optional
from sqlalchemy.orm import Session

from ..models import AnalysisTask
from ..schemas import AnalysisCreate
from tradingagents.default_config import DEFAULT_CONFIG


def build_config(data: AnalysisCreate) -> dict:
    config = DEFAULT_CONFIG.copy()
    config["llm_provider"] = data.llm_provider
    config["deep_think_llm"] = data.deep_think_llm
    config["quick_think_llm"] = data.quick_think_llm
    config["max_debate_rounds"] = data.max_debate_rounds
    config["max_risk_discuss_rounds"] = data.max_risk_discuss_rounds
    config["output_language"] = data.output_language
    config["checkpoint_enabled"] = data.checkpoint_enabled
    config["backend_url"] = data.backend_url
    config["google_thinking_level"] = data.google_thinking_level
    config["openai_reasoning_effort"] = data.openai_reasoning_effort
    config["anthropic_effort"] = data.anthropic_effort
    config["agent_prompt_language"] = data.agent_prompt_language
    if data.data_vendors:
        config["data_vendors"] = data.data_vendors
    return config


def create_task(db: Session, user_id: int, data: AnalysisCreate) -> AnalysisTask:
    config = build_config(data)
    task = AnalysisTask(
        user_id=user_id,
        ticker=data.ticker.upper(),
        analysis_date=data.analysis_date,
        status="pending",
        config=config,
    )
    db.add(task)
    db.commit()
    db.refresh(task)
    return task


def get_user_tasks(db: Session, user_id: int, limit: int = 50) -> list[AnalysisTask]:
    return (
        db.query(AnalysisTask)
        .filter(AnalysisTask.user_id == user_id)
        .order_by(AnalysisTask.created_at.desc())
        .limit(limit)
        .all()
    )


def get_all_tasks(db: Session, limit: int = 100) -> list[AnalysisTask]:
    return db.query(AnalysisTask).order_by(AnalysisTask.created_at.desc()).limit(limit).all()


def get_task(db: Session, task_id: int) -> Optional[AnalysisTask]:
    return db.query(AnalysisTask).filter(AnalysisTask.id == task_id).first()


def delete_task(db: Session, task_id: int) -> bool:
    task = db.query(AnalysisTask).filter(AnalysisTask.id == task_id).first()
    if not task:
        return False
    db.delete(task)
    db.commit()
    return True
