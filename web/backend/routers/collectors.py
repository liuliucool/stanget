"""Collector management API endpoints."""

from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from tradingagents.dataflows.db_models import StockList

from ..auth import require_admin
from ..database import get_db
from ..models import User
from ..schemas import (
    BatchRunResponse,
    CollectorResponse,
    CollectorConfigItem,
    CollectorConfigUpdate,
    CollectionLogResponse,
    DataStatsResponse,
    RunAllRequest,
    RunCollectorRequest,
    SyncSuggestion,
)
from ..services.collector_service import (
    CollectorService,
    cancel_all,
    cancel_collector,
    _running_collectors,
)
from ..services.config_service import ConfigService
from .ws import broadcast_collection_event
from tradingagents.dataflows.db_models import CollectorRegistry as CollectorRegistryModel
from tradingagents.collectors.registry import registry

logger = logging.getLogger(__name__)

router = APIRouter()
service = CollectorService()
config_service = ConfigService()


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


@router.get("/suggestions", response_model=list[SyncSuggestion])
async def get_suggestions(
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Return sync suggestions based on data freshness."""
    return service.get_sync_suggestions(db)


@router.get("/stats", response_model=DataStatsResponse)
async def get_stats(
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Return data table statistics."""
    return service.get_data_stats(db)


@router.get("/stock-search")
async def stock_search(
    q: str = Query(..., min_length=1, description="搜索关键词（代码或名称）"),
    limit: int = Query(20, ge=1, le=100),
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Fuzzy search stock list by code or name."""
    results = db.query(StockList).filter(
        (StockList.symbol.contains(q)) | (StockList.name.contains(q))
    ).limit(limit).all()
    return [{"symbol": r.symbol, "name": r.name, "market": r.market} for r in results]


@router.get("/logs", response_model=list[CollectionLogResponse])
async def get_logs(
    collector: str | None = Query(None, description="Filter by collector name"),
    limit: int = Query(50, ge=1, le=500),
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Get collection logs, optionally filtered by collector."""
    return service.get_collection_logs(db, collector, limit)


# ---------------------------------------------------------------------------
# Configuration management
# ---------------------------------------------------------------------------


@router.get("/config", response_model=list[CollectorConfigItem])
async def get_all_config(
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Return all collector configuration entries."""
    return config_service.get_all(db)


@router.get("/config/{key}")
async def get_config(
    key: str,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Get a single config value by key."""
    val = config_service.get(db, key)
    if val is None:
        raise HTTPException(status_code=404, detail=f"Config key '{key}' not found")
    return {"key": key, "value": val}


@router.put("/config/{key}")
async def update_config_value(
    key: str,
    body: CollectorConfigUpdate,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Create or update a config value."""
    config_service.set(db, key, body.value)
    return {"key": key, "value": body.value}


@router.post("/config/reset")
async def reset_config(
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Reset all configs to default values."""
    config_service.reset_all(db)
    return {"message": "配置已重置为默认值"}


# ---------------------------------------------------------------------------
# Backup management (must be before /{name} to avoid route conflict)
# ---------------------------------------------------------------------------


@router.get("/backups")
async def list_backups(
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """List all backup tables."""
    return service.list_backups(db)


@router.post("/{table}/restore")
async def restore_backup(
    table: str,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Restore a table from its backup."""
    try:
        count = service.restore_backup(db, table)
        return {"restored": count}
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.delete("/backups/{table}")
async def delete_backup(
    table: str,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Delete a backup table."""
    service.delete_backup(db, table)
    return {"deleted": table}


# ---------------------------------------------------------------------------
# Collector detail
# ---------------------------------------------------------------------------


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
    """Run all enabled collectors. Per-stock collectors use batch mode."""
    return await service.run_all(db, body.force, progress_callback=broadcast_collection_event)


@router.post("/{name}/smart-sync")
async def smart_sync_collector(
    name: str,
    body: RunCollectorRequest = RunCollectorRequest(),
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Smart incremental sync: fetch only data newer than what's in the DB."""
    reg = (
        db.query(CollectorRegistryModel)
        .filter(CollectorRegistryModel.name == name)
        .first()
    )
    if not reg:
        raise HTTPException(status_code=404, detail=f"Collector '{name}' not found")
    try:
        collector_cls = registry.get(name)
        collector = collector_cls()
        has_symbol = "symbol" in collector.params_schema

        if has_symbol:
            result = await service.run_collector_batch_smart(
                db, name, body.params, progress_callback=broadcast_collection_event
            )
        else:
            result = await service.run_collector_smart(db, name, body.params)
        return result
    except Exception as e:
        logger.exception("Smart sync failed for '%s'", name)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/cancel-all")
async def cancel_all_collections(
    current_user: User = Depends(require_admin),
):
    """Cancel all running collection tasks."""
    cancel_all()
    return {"message": "已发送终止信号", "running": list(_running_collectors)}


@router.post("/{name}/cancel")
async def cancel_collection(
    name: str,
    current_user: User = Depends(require_admin),
):
    """Cancel a specific collector."""
    cancel_collector(name)
    return {"message": f"已发送终止信号: {name}"}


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
