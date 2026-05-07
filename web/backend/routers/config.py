from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import User, SystemConfig
from ..schemas import ConfigUpdate
from ..auth import require_admin
from tradingagents.llm_clients.model_catalog import MODEL_OPTIONS

router = APIRouter()


@router.get("")
def get_config(current_user: User = Depends(require_admin), db: Session = Depends(get_db)):
    configs = db.query(SystemConfig).all()
    return {c.key: c.value for c in configs}


@router.put("")
def update_config(
    data: ConfigUpdate,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    config = db.query(SystemConfig).filter(SystemConfig.key == data.key).first()
    if config:
        config.value = data.value
        config.updated_by = current_user.id
    else:
        config = SystemConfig(key=data.key, value=data.value, updated_by=current_user.id)
        db.add(config)
    db.commit()
    return {"message": "配置已更新", "key": data.key}


@router.get("/models/{provider}")
def get_models(provider: str):
    if provider not in MODEL_OPTIONS:
        raise HTTPException(status_code=404, detail="不支持的提供商")
    return MODEL_OPTIONS[provider]
