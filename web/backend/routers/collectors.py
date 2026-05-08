"""Collector management API endpoints."""

from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from ..auth import require_admin
from ..database import get_db
from ..models import User
from ..schemas import (
    BatchRunResponse,
    CollectorResponse,
    CollectionLogResponse,
    DataStatsResponse,
    RunAllRequest,
    RunCollectorRequest,
)
from ..services.collector_service import CollectorService
from .ws import broadcast_collection_event
from tradingagents.dataflows.db_models import CollectorRegistry as CollectorRegistryModel

logger = logging.getLogger(__name__)

router = APIRouter()
service = CollectorService()


# ---------------------------------------------------------------------------
# List / detail
# ---------------------------------------------------------------------------


@router.get("", response_model=list[CollectorResponse])
async def list_collectors(
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """List all registered collectors with status."""
    return service.list_collectors(db)


@router.get("/stats", response_model=DataStatsResponse)
async def get_stats(
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Return data table statistics."""
    return service.get_data_stats(db)


@router.get("/logs", response_model=list[CollectionLogResponse])
async def get_logs(
    collector: str | None = Query(None, description="Filter by collector name"),
    limit: int = Query(50, ge=1, le=500),
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Get collection logs, optionally filtered by collector."""
    return service.get_collection_logs(db, collector, limit)


@router.get("/{name}", response_model=CollectorResponse)
async def get_collector(
    name: str,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Get a single collector by name."""
    collectors = service.list_collectors(db)
    for c in collectors:
        if c["name"] == name:
            return c
    raise HTTPException(status_code=404, detail=f"Collector '{name}' not found")


# ---------------------------------------------------------------------------
# Run
# ---------------------------------------------------------------------------


@router.post("/{name}/run")
async def run_collector(
    name: str,
    body: RunCollectorRequest = RunCollectorRequest(),
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Execute a single collector."""
    # Verify collector exists
    reg = (
        db.query(CollectorRegistryModel)
        .filter(CollectorRegistryModel.name == name)
        .first()
    )
    if not reg:
        raise HTTPException(status_code=404, detail=f"Collector '{name}' not found")
    try:
        result = await service.run_collector(db, name, body.params, body.force)
        return result
    except Exception as e:
        logger.exception("Collector '%s' run failed", name)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/category/{category}/run")
async def run_category(
    category: str,
    body: RunAllRequest = RunAllRequest(),
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Run all enabled collectors in a category."""
    collectors = (
        db.query(CollectorRegistryModel)
        .filter(
            CollectorRegistryModel.category == category,
            CollectorRegistryModel.is_enabled == True,  # noqa: E712
        )
        .all()
    )
    if not collectors:
        raise HTTPException(
            status_code=404,
            detail=f"No enabled collectors found for category '{category}'",
        )
    results: list[dict] = []
    for c in collectors:
        try:
            result = await service.run_collector(db, c.name, force=body.force)
            results.append({"collector": c.name, **result})
        except Exception as e:
            results.append(
                {"collector": c.name, "status": "failed", "error": str(e)}
            )
    return results


@router.post("/{name}/run-batch", response_model=BatchRunResponse)
async def run_collector_batch(
    name: str,
    body: RunCollectorRequest = RunCollectorRequest(),
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Run collector in batch mode (all A-share stocks)."""
    reg = (
        db.query(CollectorRegistryModel)
        .filter(CollectorRegistryModel.name == name)
        .first()
    )
    if not reg:
        raise HTTPException(status_code=404, detail=f"Collector '{name}' not found")
    try:
        result = await service.run_collector_batch(
            db, name, body.params, body.force,
            progress_callback=broadcast_collection_event,
        )
        return result
    except Exception as e:
        logger.exception("Collector '%s' batch run failed", name)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/run-all")
async def run_all(
    body: RunAllRequest = RunAllRequest(),
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Run all enabled collectors."""
    return await service.run_all(db, body.force)


# ---------------------------------------------------------------------------
# Config / toggle
# ---------------------------------------------------------------------------


@router.put("/{name}/config")
async def update_config(
    name: str,
    body: dict,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Update a collector's default_params."""
    reg = (
        db.query(CollectorRegistryModel)
        .filter(CollectorRegistryModel.name == name)
        .first()
    )
    if not reg:
        raise HTTPException(status_code=404, detail=f"Collector '{name}' not found")
    reg.default_params = body
    db.commit()
    db.refresh(reg)
    return {
        "name": reg.name,
        "default_params": reg.default_params,
    }


@router.put("/{name}/toggle")
async def toggle_collector(
    name: str,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Toggle a collector's enabled state."""
    reg = (
        db.query(CollectorRegistryModel)
        .filter(CollectorRegistryModel.name == name)
        .first()
    )
    if not reg:
        raise HTTPException(status_code=404, detail=f"Collector '{name}' not found")
    reg.is_enabled = not reg.is_enabled
    db.commit()
    db.refresh(reg)
    return {
        "name": reg.name,
        "is_enabled": reg.is_enabled,
    }
