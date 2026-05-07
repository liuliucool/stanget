import asyncio
import logging

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..auth import get_current_user
from ..database import get_db
from ..models import User
from ..schemas import AnalysisCreate, AnalysisResponse, AnalysisDetail
from ..services.analysis_service import create_task, get_user_tasks, get_all_tasks, get_task, delete_task
from ..services.runner import run_analysis

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post("", response_model=AnalysisResponse, status_code=201)
async def create_analysis(
    data: AnalysisCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    task = create_task(db, current_user.id, data)
    bg = asyncio.create_task(run_analysis(task.id))
    bg.add_done_callback(
        lambda t: logger.exception("Analysis task failed", exc_info=t.exception())
        if not t.cancelled() and t.exception() else None
    )
    return task


@router.get("", response_model=list[AnalysisResponse])
def list_analyses(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if current_user.role == "admin":
        return get_all_tasks(db)
    return get_user_tasks(db, current_user.id)


@router.get("/{task_id}", response_model=AnalysisDetail)
def get_analysis(
    task_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    task = get_task(db, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="分析任务不存在")
    if current_user.role != "admin" and task.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="无权访问此任务")
    return task


@router.delete("/{task_id}")
def delete_analysis(
    task_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    task = get_task(db, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="分析任务不存在")
    if current_user.role != "admin" and task.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="无权删除此任务")
    if task.status == "running":
        raise HTTPException(status_code=400, detail="不能删除运行中的任务")
    delete_task(db, task_id)
    return {"message": "删除成功"}
