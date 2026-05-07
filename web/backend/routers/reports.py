from pathlib import Path
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import User, AnalysisTask
from ..auth import get_current_user
from ..services.report_service import get_report_content

router = APIRouter()


@router.get("/compare")
def compare_reports(
    task_ids: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ids = [int(x) for x in task_ids.split(",") if x.strip()]
    results = []
    for tid in ids[:5]:
        task = db.query(AnalysisTask).filter(AnalysisTask.id == tid).first()
        if task and (current_user.role == "admin" or task.user_id == current_user.id):
            results.append({
                "task_id": task.id,
                "ticker": task.ticker,
                "analysis_date": task.analysis_date,
                "signal": task.signal,
                "return_pct": task.return_pct,
            })
    return results


@router.get("/{task_id}")
def get_report(
    task_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    task = db.query(AnalysisTask).filter(AnalysisTask.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    if current_user.role != "admin" and task.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="无权访问")
    if task.status != "completed":
        raise HTTPException(status_code=400, detail="报告尚未完成")
    return get_report_content(task)


@router.get("/{task_id}/export/markdown")
def export_markdown(
    task_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    task = db.query(AnalysisTask).filter(AnalysisTask.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    if current_user.role != "admin" and task.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="无权访问")
    report_dir = task.report_dir
    if not report_dir:
        raise HTTPException(status_code=404, detail="报告文件不存在")
    complete = Path(report_dir) / "complete_report.md"
    if not complete.exists():
        raise HTTPException(status_code=404, detail="报告文件不存在")
    return {"content": complete.read_text(encoding="utf-8")}
