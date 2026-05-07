import asyncio
import datetime
from pathlib import Path

from ..database import SessionLocal
from ..models import AnalysisTask
from ..routers.ws import broadcast_status
from tradingagents.graph.trading_graph import TradingAgentsGraph


async def run_analysis(task_id: int):
    """Run analysis in background, broadcasting status via WebSocket."""
    db = SessionLocal()
    try:
        task = db.query(AnalysisTask).filter(AnalysisTask.id == task_id).first()
        if not task:
            return

        task.status = "running"
        db.commit()

        try:
            config = task.config
            selected_analysts = config.get("analysts", ["market", "social", "news", "fundamentals"])
            await broadcast_status(task_id, {"type": "agent_status", "agent": "系统", "status": "in_progress"})

            graph = TradingAgentsGraph(
                selected_analysts,
                config=config,
                debug=False,
            )

            loop = asyncio.get_running_loop()
            final_state, decision = await loop.run_in_executor(
                None, lambda: graph.propagate(task.ticker, task.analysis_date)
            )

            task.status = "completed"
            task.signal = decision
            task.completed_at = datetime.datetime.now(datetime.UTC)
            results_dir = config.get("results_dir", "")
            if results_dir:
                task.report_dir = str(Path(results_dir) / task.ticker / task.analysis_date)
            db.commit()

            await broadcast_status(task_id, {"type": "completed", "signal": decision})

        except Exception as e:
            try:
                task.status = "failed"
                db.commit()
            except Exception:
                pass
            try:
                await broadcast_status(task_id, {"type": "error", "message": str(e)})
            except Exception:
                pass

    finally:
        db.close()
