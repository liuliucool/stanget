import datetime
import uuid
from pathlib import Path
from typing import Optional
from sqlalchemy.orm import Session

from ..models import AnalysisTask
from ..schemas import AnalysisCreate, BatchAnalysisCreate
from tradingagents.default_config import DEFAULT_CONFIG


def build_config(data: AnalysisCreate, user_id: int = None) -> dict:
    config = DEFAULT_CONFIG.copy()
    config["user_id"] = user_id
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
    config["max_recur_limit"] = data.max_recur_limit
    if data.data_vendors:
        config["data_vendors"] = data.data_vendors
    return config


def create_task(db: Session, user_id: int, data: AnalysisCreate) -> AnalysisTask:
    config = build_config(data, user_id=user_id)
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


def create_batch_tasks(db: Session, user_id: int, data: BatchAnalysisCreate) -> dict:
    """Create multiple analysis tasks from a batch submission."""
    batch_id = str(uuid.uuid4())
    task_ids = []
    for ticker in data.tickers:
        single = AnalysisCreate(
            ticker=ticker,
            analysis_date=data.analysis_date,
            output_language=data.output_language,
            analysts=data.analysts,
            llm_provider=data.llm_provider,
            deep_think_llm=data.deep_think_llm,
            quick_think_llm=data.quick_think_llm,
            max_debate_rounds=data.max_debate_rounds,
            max_risk_discuss_rounds=data.max_risk_discuss_rounds,
            data_vendors=data.data_vendors,
            checkpoint_enabled=data.checkpoint_enabled,
            backend_url=data.backend_url,
            google_thinking_level=data.google_thinking_level,
            openai_reasoning_effort=data.openai_reasoning_effort,
            anthropic_effort=data.anthropic_effort,
            agent_prompt_language=data.agent_prompt_language,
            max_recur_limit=data.max_recur_limit,
        )
        task = create_task(db, user_id, single)
        task.batch_id = batch_id
        db.commit()
        task_ids.append(task.id)
    return {"batch_id": batch_id, "task_ids": task_ids, "tickers": list(data.tickers)}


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
