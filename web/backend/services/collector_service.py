"""Collector Service -- orchestration layer for data collection."""

from __future__ import annotations

import asyncio
import logging
import time
from datetime import datetime, timedelta

import pandas as pd
from sqlalchemy import text
from sqlalchemy.orm import Session

from tradingagents.collectors.base import ensure_exchange_suffix
from tradingagents.collectors.registry import registry
from tradingagents.dataflows.db_models import (
    CollectionLog,
    CollectorRegistry as CollectorRegistryModel,
    DataCollectionBase,
)

logger = logging.getLogger(__name__)

_running_collectors: set[str] = set()

# ---------------------------------------------------------------------------
# Stop control: global + per-collector asyncio.Event signals
# ---------------------------------------------------------------------------

# Global stop signal
_global_stop_event: asyncio.Event | None = None
# Per-collector stop signals
_collector_stop_events: dict[str, asyncio.Event] = {}


def _get_global_stop() -> asyncio.Event:
    global _global_stop_event
    if _global_stop_event is None:
        _global_stop_event = asyncio.Event()
    return _global_stop_event


def _get_collector_stop(name: str) -> asyncio.Event:
    if name not in _collector_stop_events:
        _collector_stop_events[name] = asyncio.Event()
    return _collector_stop_events[name]


def cancel_all() -> None:
    """Set global stop signal to cancel all running collectors."""
    event = _get_global_stop()
    event.set()


def cancel_collector(name: str) -> None:
    """Set stop signal for a specific collector."""
    event = _get_collector_stop(name)
    event.set()


def reset_stop_signals() -> None:
    """Reset all stop signals (called before starting new collection)."""
    global _global_stop_event
    if _global_stop_event:
        _global_stop_event.clear()
    for event in _collector_stop_events.values():
        event.clear()


def is_cancelled(name: str | None = None) -> bool:
    """Check if collection should stop."""
    if _global_stop_event and _global_stop_event.is_set():
        return True
    if name and name in _collector_stop_events and _collector_stop_events[name].is_set():
        return True
    return False


class CollectorService:
    """Orchestrates data collection tasks."""

    # ------------------------------------------------------------------
    # Registry sync
    # ------------------------------------------------------------------

    def sync_registry(self, db: Session) -> None:
        """Sync collector_registry table from Python registry.

        Creates entries for all registered collectors that do not yet
        exist in the database.  Called on startup.
        """
        for collector_cls in registry.list_all():
            existing = (
                db.query(CollectorRegistryModel)
                .filter(CollectorRegistryModel.name == collector_cls.name)
                .first()
            )
            if not existing:
                instance = collector_cls()
                db.add(
                    CollectorRegistryModel(
                        name=collector_cls.name,
                        display_name=collector_cls.display_name,
                        description=getattr(collector_cls, "description", None),
                        fields=getattr(collector_cls, "fields", None),
                        category=collector_cls.category,
                        params_schema=collector_cls.params_schema,
                        default_params=instance.get_default_params(),
                        target_table=collector_cls.target_table,
                        akshare_func=collector_cls.name,
                    )
                )
            else:
                # Update description/fields if missing
                updated = False
                if not existing.description and getattr(collector_cls, "description", None):
                    existing.description = collector_cls.description
                    updated = True
                if not existing.fields and getattr(collector_cls, "fields", None):
                    existing.fields = collector_cls.fields
                    updated = True
        db.commit()

    # ------------------------------------------------------------------
    # Listing / stats
    # ------------------------------------------------------------------

    def list_collectors(self, db: Session) -> list[dict]:
        """List all registered collectors with their status."""
        rows = db.query(CollectorRegistryModel).all()
        result: list[dict] = []
        for r in rows:
            last_log = (
                db.query(CollectionLog)
                .filter(CollectionLog.collector_id == r.id)
                .order_by(CollectionLog.started_at.desc())
                .first()
            )
            result.append(
                {
                    "name": r.name,
                    "display_name": r.display_name,
                    "description": r.description,
                    "fields": r.fields,
                    "category": r.category,
                    "is_enabled": r.is_enabled,
                    "params_schema": r.params_schema,
                    "default_params": r.default_params,
                    "target_table": r.target_table,
                    "last_sync": (
                        last_log.started_at.isoformat()
                        if last_log and last_log.started_at
                        else None
                    ),
                    "last_status": last_log.status if last_log else None,
                    "last_count": last_log.records_count if last_log else 0,
                }
            )
        return result

    def get_data_stats(self, db: Session) -> dict:
        """Return stats for each data table."""
        db.rollback()  # Clear any stale transaction state
        tables = DataCollectionBase.metadata.tables
        stats: list[dict] = []
        total_records = 0
        skip = {"collector_registry", "collection_log", "collector_config"}
        for table_name in tables:
            if table_name in skip:
                continue
            try:
                count = db.execute(
                    text(f"SELECT COUNT(*) FROM {table_name}")
                ).scalar()
                last = db.execute(
                    text(
                        f"SELECT collected_at FROM {table_name}"
                        " ORDER BY collected_at DESC LIMIT 1"
                    )
                ).scalar()
                # Handle both datetime objects and string timestamps
                last_str = None
                if last:
                    last_str = last.isoformat() if hasattr(last, 'isoformat') else str(last)
                stats.append(
                    {
                        "table": table_name,
                        "count": count,
                        "last_updated": last_str,
                    }
                )
                total_records += count
            except Exception:
                stats.append(
                    {"table": table_name, "count": 0, "last_updated": None}
                )
        return {"tables": stats, "total_records": total_records}

    def get_sync_suggestions(self, db: Session) -> list[dict]:
        """Return sync suggestions based on data freshness."""
        suggestions = []
        skip_tables = {"collector_registry", "collection_log", "collector_config"}

        for table_name in DataCollectionBase.metadata.tables:
            if table_name in skip_tables:
                continue
            try:
                count = db.execute(
                    text(f"SELECT COUNT(*) FROM {table_name}")
                ).scalar()
                last = db.execute(
                    text(f"SELECT MAX(collected_at) FROM {table_name}")
                ).scalar()

                if count == 0:
                    level = "critical"
                    reason = "表中无数据，必须同步"
                elif last is None:
                    level = "warning"
                    reason = "无采集时间记录"
                else:
                    if isinstance(last, str):
                        last = datetime.fromisoformat(last)
                    age_hours = (datetime.utcnow() - last).total_seconds() / 3600
                    if age_hours > 72:
                        level = "warning"
                        reason = f"数据已 {int(age_hours / 24)} 天未更新"
                    elif age_hours > 24:
                        level = "info"
                        reason = f"数据已 {int(age_hours)} 小时未更新"
                    else:
                        continue

                collector = db.query(CollectorRegistryModel).filter(
                    CollectorRegistryModel.target_table == table_name
                ).first()

                suggestions.append({
                    "table": table_name,
                    "collector": collector.name if collector else None,
                    "collector_display": (
                        collector.display_name if collector else table_name
                    ),
                    "level": level,
                    "reason": reason,
                    "last_updated": last.isoformat() if last else None,
                    "record_count": count,
                })
            except Exception:
                continue

        return sorted(
            suggestions,
            key=lambda x: {"critical": 0, "warning": 1, "info": 2}[x["level"]],
        )

    # ------------------------------------------------------------------
    # Collection logs
    # ------------------------------------------------------------------

    def get_collection_logs(
        self,
        db: Session,
        collector_name: str | None = None,
        limit: int = 50,
    ) -> list[dict]:
        """Get collection logs, optionally filtered by collector name."""
        q = db.query(CollectionLog)
        if collector_name:
            reg = (
                db.query(CollectorRegistryModel)
                .filter(CollectorRegistryModel.name == collector_name)
                .first()
            )
            if reg:
                q = q.filter(CollectionLog.collector_id == reg.id)
        logs = q.order_by(CollectionLog.started_at.desc()).limit(limit).all()
        return [
            {
                "id": l.id,
                "collector_id": l.collector_id,
                "status": l.status,
                "params": l.params,
                "records_count": l.records_count,
                "error_message": l.error_message,
                "started_at": l.started_at.isoformat() if l.started_at else None,
                "completed_at": (
                    l.completed_at.isoformat() if l.completed_at else None
                ),
                "duration_ms": l.duration_ms,
            }
            for l in logs
        ]

    # ------------------------------------------------------------------
    # Run collectors
    # ------------------------------------------------------------------

    async def run_collector(
        self,
        db: Session,
        name: str,
        params: dict | None = None,
        force: bool = False,
    ) -> dict:
        """Execute a single collector.

        - ``force=False``: incremental (only new data)
        - ``force=True``: full sync (overwrite existing)
        """
        if name in _running_collectors:
            raise ValueError(f"采集器 {name} 正在运行中，请等待完成后再试")
        _running_collectors.add(name)
        reset_stop_signals()
        try:
            # Get collector class from registry
            collector_cls = registry.get(name)
            collector = collector_cls()

            # Merge default params with user params
            effective_params = {**collector.get_default_params(), **(params or {})}

            # Get collector_registry record
            reg_record = (
                db.query(CollectorRegistryModel)
                .filter(CollectorRegistryModel.name == name)
                .first()
            )
            if not reg_record:
                raise ValueError(f"Collector {name} not in registry table")

            # Create log entry
            log = CollectionLog(
                collector_id=reg_record.id,
                status="running",
                params=effective_params,
                started_at=datetime.utcnow(),
            )
            db.add(log)
            db.commit()

            start_time = time.time()
            try:
                # Collect data
                if force:
                    df = await collector.execute(effective_params)
                else:
                    last_sync = self._get_last_sync(db, name)
                    df = await collector.execute_incremental(
                        effective_params, last_sync
                    )

                # Map fields
                df = collector.map_fields(df)

                # Validate
                validation = collector.validate(df)

                # Check cancellation after data collection
                if is_cancelled(name):
                    log.status = "cancelled"
                    log.error_message = "用户手动终止"
                    log.completed_at = datetime.utcnow()
                    log.duration_ms = int((time.time() - start_time) * 1000)
                    db.commit()
                    return {"status": "cancelled", "reason": "用户手动终止"}

                # Upsert to DB
                count = self._upsert(db, collector.target_table, df, force)

                # Update log
                log.status = "success" if validation.is_valid else "partial"
                log.records_count = count
                log.completed_at = datetime.utcnow()
                log.duration_ms = int((time.time() - start_time) * 1000)
                db.commit()

                return {
                    "status": log.status,
                    "count": count,
                    "duration_ms": log.duration_ms,
                    "warnings": validation.warnings,
                    "errors": validation.errors,
                }
            except Exception as e:
                log.status = "failed"
                log.error_message = str(e)
                log.completed_at = datetime.utcnow()
                log.duration_ms = int((time.time() - start_time) * 1000)
                db.commit()
                raise
        finally:
            _running_collectors.discard(name)
            _collector_stop_events.pop(name, None)

    async def run_collector_batch(
        self,
        db: Session,
        name: str,
        params: dict | None = None,
        force: bool = False,
        progress_callback=None,
    ) -> dict:
        """Run a collector in batch mode (all A-share stocks).

        For collectors that have a ``symbol`` parameter, this will:
        1. Get all A-share stock codes via ``ak.stock_zh_a_spot_em()``
        2. Run the collector for each stock with semaphore concurrency control
        3. Report progress via callback (if provided)
        """
        import akshare as ak

        if name in _running_collectors:
            raise ValueError(f"采集器 {name} 正在运行中，请等待完成后再试")
        _running_collectors.add(name)
        reset_stop_signals()
        try:
            collector_cls = registry.get(name)
            collector = collector_cls()

            # Check if this collector has a symbol parameter
            if "symbol" not in collector.params_schema:
                # Not an individual-stock collector -- just run normally
                return await self.run_collector(db, name, params, force)

            # Get stock list from local DB instead of calling API each time
            stock_list_table = DataCollectionBase.metadata.tables.get("stock_list")
            all_symbols = []
            if stock_list_table is not None:
                try:
                    result = db.execute(text("SELECT symbol FROM stock_list"))
                    all_symbols = [row[0] for row in result.fetchall()]
                except Exception:
                    all_symbols = []

            if not all_symbols:
                # Fallback: fetch from API
                def _get_all_stocks():
                    df = ak.stock_zh_a_spot_em()
                    return df["代码"].tolist()

                all_symbols = await asyncio.to_thread(_get_all_stocks)

            total = len(all_symbols)

            # Create log entry
            reg_record = (
                db.query(CollectorRegistryModel)
                .filter(CollectorRegistryModel.name == name)
                .first()
            )
            if not reg_record:
                raise ValueError(f"Collector {name} not in registry table")

            log = CollectionLog(
                collector_id=reg_record.id,
                status="running",
                params={**(params or {}), "batch_mode": True, "total_stocks": total},
                started_at=datetime.utcnow(),
            )
            db.add(log)
            db.commit()

            # Semaphore for concurrency control
            sem = asyncio.Semaphore(5)
            completed = 0
            failed = 0
            failed_symbols: list[str] = []

            async def _collect_one(symbol: str):
                nonlocal completed, failed
                # Check cancellation before each stock
                if is_cancelled(name):
                    return
                async with sem:
                    if is_cancelled(name):
                        return
                    try:
                        effective_params = {
                            **collector.get_default_params(),
                            **(params or {}),
                            "symbol": symbol,
                        }
                        df = await collector.execute(effective_params)
                        df = collector.map_fields(df)
                        count = self._upsert(db, collector.target_table, df, force)
                        completed += 1
                        if progress_callback:
                            await progress_callback(
                                {
                                    "type": "progress",
                                    "collector": name,
                                    "current": completed,
                                    "total": total,
                                    "symbol": symbol,
                                    "count": count,
                                }
                            )
                    except Exception as e:
                        failed += 1
                        failed_symbols.append(symbol)
                        completed += 1
                        if progress_callback:
                            await progress_callback(
                                {
                                    "type": "log",
                                    "level": "error",
                                    "collector": name,
                                    "message": f"{symbol} 采集失败: {str(e)[:100]}",
                                }
                            )

            # Run all with concurrency
            start_time = time.time()
            tasks = [asyncio.create_task(_collect_one(s)) for s in all_symbols]
            await asyncio.gather(*tasks, return_exceptions=True)

            # Check if was cancelled
            if is_cancelled(name):
                log.status = "cancelled"
                log.error_message = "用户手动终止"
                log.completed_at = datetime.utcnow()
                log.duration_ms = int((time.time() - start_time) * 1000)
                db.commit()
                result = {"status": "cancelled", "reason": "用户手动终止"}
                if progress_callback:
                    await progress_callback({"type": "complete", "collector": name, **result})
                return result

            # Update log
            log.status = "success" if failed == 0 else "partial"
            log.records_count = completed - failed
            log.completed_at = datetime.utcnow()
            log.duration_ms = int((time.time() - start_time) * 1000)
            if failed_symbols:
                log.error_message = (
                    f"{failed} stocks failed: {', '.join(failed_symbols[:20])}"
                )
            db.commit()

            result = {
                "status": log.status,
                "total": total,
                "completed": completed,
                "failed": failed,
                "duration_ms": log.duration_ms,
            }

            if progress_callback:
                await progress_callback({"type": "complete", "collector": name, **result})

            return result
        finally:
            _running_collectors.discard(name)
            _collector_stop_events.pop(name, None)

    async def run_all(
        self, db: Session, force: bool = False, progress_callback=None
    ) -> list[dict]:
        """Run all enabled collectors concurrently.

        - Stock list collector (stock_info_a_code_name) runs first as a dependency.
        - All other collectors run concurrently via asyncio.gather.
        - Per-stock collectors use batch mode; market-level collectors run directly.
        """
        from tradingagents.collectors.registry import registry as collector_registry

        reset_stop_signals()

        collectors = (
            db.query(CollectorRegistryModel)
            .filter(CollectorRegistryModel.is_enabled == True)  # noqa: E712
            .all()
        )

        # Separate stock list from others
        stock_list_collector = None
        other_collectors: list = []
        for c in collectors:
            if c.name == "stock_info_a_code_name":
                stock_list_collector = c
            else:
                other_collectors.append(c)

        results: list[dict] = []

        # Phase 1: Run stock list first (dependency for per-stock collectors)
        if stock_list_collector:
            if stock_list_collector.name in _running_collectors:
                results.append(
                    {
                        "collector": stock_list_collector.name,
                        "status": "skipped",
                        "reason": "正在运行中",
                    }
                )
            else:
                try:
                    result = await self.run_collector(
                        db, stock_list_collector.name, force=force
                    )
                    results.append(
                        {"collector": stock_list_collector.name, **result}
                    )
                except Exception as e:
                    results.append(
                        {
                            "collector": stock_list_collector.name,
                            "status": "failed",
                            "error": str(e),
                        }
                    )

        # Phase 2: Run all other collectors concurrently
        sem = asyncio.Semaphore(3)  # Max 3 collectors running at once

        async def _run_one(c):
            if is_cancelled(c.name):
                return {
                    "collector": c.name,
                    "status": "cancelled",
                    "reason": "用户终止",
                }
            if c.name in _running_collectors:
                return {
                    "collector": c.name,
                    "status": "skipped",
                    "reason": "正在运行中",
                }
            async with sem:
                if is_cancelled(c.name):
                    return {
                        "collector": c.name,
                        "status": "cancelled",
                        "reason": "用户终止",
                    }
                try:
                    collector_cls = collector_registry.get(c.name)
                    collector = collector_cls()
                    has_symbol = "symbol" in collector.params_schema

                    if has_symbol:
                        result = await self.run_collector_batch(
                            db,
                            c.name,
                            force=force,
                            progress_callback=progress_callback,
                        )
                    else:
                        result = await self.run_collector(
                            db, c.name, force=force
                        )
                    return {"collector": c.name, **result}
                except Exception as e:
                    return {
                        "collector": c.name,
                        "status": "failed",
                        "error": str(e),
                    }

        tasks = [asyncio.create_task(_run_one(c)) for c in other_collectors]
        done = await asyncio.gather(*tasks, return_exceptions=True)

        for r in done:
            if isinstance(r, Exception):
                results.append({"status": "failed", "error": str(r)})
            else:
                results.append(r)

        return results

    # ------------------------------------------------------------------
    # Backup management
    # ------------------------------------------------------------------

    def _backup_table(self, db: Session, table_name: str) -> int:
        """Backup table data before force sync. Returns backup row count."""
        backup_name = f"{table_name}_backup"
        try:
            db.execute(text(f"DROP TABLE IF EXISTS {backup_name}"))
            db.execute(text(f"CREATE TABLE {backup_name} AS SELECT * FROM {table_name}"))
            count = db.execute(text(f"SELECT COUNT(*) FROM {backup_name}")).scalar()
            db.commit()
            return count
        except Exception:
            return 0

    def list_backups(self, db: Session) -> list[dict]:
        """List all backup tables."""
        result = db.execute(text(
            "SELECT name FROM sqlite_master WHERE type='table' AND name LIKE '%_backup'"
        )).all()
        backups = []
        for row in result:
            name = row[0]
            original = name.replace("_backup", "")
            count = db.execute(text(f"SELECT COUNT(*) FROM {name}")).scalar()
            backups.append({"backup_table": name, "original_table": original, "row_count": count})
        return backups

    def restore_backup(self, db: Session, table_name: str) -> int:
        """Restore table from backup. Returns restored row count."""
        backup_name = f"{table_name}_backup"
        exists = db.execute(text(
            f"SELECT COUNT(*) FROM sqlite_master WHERE type='table' AND name='{backup_name}'"
        )).scalar()
        if not exists:
            raise ValueError(f"备份表 {backup_name} 不存在")
        db.execute(text(f"DELETE FROM {table_name}"))
        db.execute(text(f"INSERT INTO {table_name} SELECT * FROM {backup_name}"))
        count = db.execute(text(f"SELECT COUNT(*) FROM {table_name}")).scalar()
        db.commit()
        return count

    def delete_backup(self, db: Session, table_name: str):
        """Delete a backup table."""
        backup_name = f"{table_name}_backup"
        db.execute(text(f"DROP TABLE IF EXISTS {backup_name}"))
        db.commit()

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _get_last_sync(
        self, db: Session, collector_name: str
    ) -> datetime | None:
        """Get the last successful sync time for a collector."""
        reg = (
            db.query(CollectorRegistryModel)
            .filter(CollectorRegistryModel.name == collector_name)
            .first()
        )
        if not reg:
            return None
        log = (
            db.query(CollectionLog)
            .filter(
                CollectionLog.collector_id == reg.id,
                CollectionLog.status == "success",
            )
            .order_by(CollectionLog.completed_at.desc())
            .first()
        )
        return log.completed_at if log else None

    def _upsert(
        self,
        db: Session,
        table_name: str,
        df: pd.DataFrame,
        force: bool = False,
    ) -> int:
        """Insert or update rows into the target table. Returns actual inserted count."""
        if df.empty:
            return 0

        table = DataCollectionBase.metadata.tables.get(table_name)
        if table is None:
            raise ValueError(f"Table '{table_name}' not found in database schema")

        # Filter DataFrame columns to only those that exist in the DB table
        valid_cols = {c.name for c in table.columns if c.name not in ("id", "collected_at")}
        df_cols = set(df.columns)
        data_cols = list(df_cols & valid_cols)

        if not data_cols:
            logger.warning(f"Table {table_name}: no valid columns to insert")
            return 0

        extra_cols = df_cols - valid_cols
        if extra_cols:
            logger.warning(f"Table {table_name}: ignoring extra columns {extra_cols}")

        df_filtered = df[data_cols]

        # SQL insert columns include collected_at if the table has it
        has_collected_at = "collected_at" in {c.name for c in table.columns}
        insert_cols = data_cols + (["collected_at"] if has_collected_at else [])

        if force:
            # Force mode: DELETE existing data first, then INSERT
            from datetime import datetime
            now = datetime.utcnow().isoformat()
            unique_cols = self._get_unique_columns(table)
            if unique_cols:
                for _, row in df_filtered.iterrows():
                    row_dict = row.to_dict()
                    if "collected_at" in insert_cols and "collected_at" not in row_dict:
                        row_dict["collected_at"] = now
                    # Delete matching rows
                    conditions = " AND ".join(
                        f"{c} = :{c}" for c in unique_cols if c in row_dict
                    )
                    if conditions:
                        db.execute(
                            text(f"DELETE FROM {table_name} WHERE {conditions}"),
                            row_dict,
                        )
                    # Insert new row
                    cols_str = ", ".join(insert_cols)
                    placeholders = ", ".join(f":{c}" for c in insert_cols)
                    db.execute(
                        text(f"INSERT INTO {table_name} ({cols_str}) VALUES ({placeholders})"),
                        row_dict,
                    )
            else:
                # No unique constraint -- delete all and re-insert
                db.execute(text(f"DELETE FROM {table_name}"))
                for _, row in df_filtered.iterrows():
                    row_dict = row.to_dict()
                    if "collected_at" in insert_cols and "collected_at" not in row_dict:
                        row_dict["collected_at"] = now
                    cols_str = ", ".join(insert_cols)
                    placeholders = ", ".join(f":{c}" for c in insert_cols)
                    db.execute(
                        text(f"INSERT INTO {table_name} ({cols_str}) VALUES ({placeholders})"),
                        row_dict,
                    )
        else:
            # Incremental mode: INSERT OR IGNORE
            from datetime import datetime
            now = datetime.utcnow().isoformat()
            for _, row in df_filtered.iterrows():
                row_dict = row.to_dict()
                # Add collected_at if needed
                if "collected_at" in insert_cols and "collected_at" not in row_dict:
                    row_dict["collected_at"] = now
                cols_str = ", ".join(insert_cols)
                placeholders = ", ".join(f":{c}" for c in insert_cols)
                stmt = f"INSERT OR IGNORE INTO {table_name} ({cols_str}) VALUES ({placeholders})"
                db.execute(text(stmt), row_dict)

        db.commit()

        # Return number of rows we attempted to insert
        return len(df_filtered)

    def _get_unique_columns(self, table) -> list[str]:
        """Get the column names from the table's unique constraint."""
        from sqlalchemy import UniqueConstraint

        for constraint in table.constraints:
            if isinstance(constraint, UniqueConstraint):
                return [c.name for c in constraint.columns]
        return []

    def get_last_data_date(
        self, db: Session, table_name: str, symbol: str | None = None
    ) -> str | None:
        """Get the most recent date in a data table for smart incremental sync."""
        table = DataCollectionBase.metadata.tables.get(table_name)
        if table is None:
            return None

        # Find the date column (could be 'date', 'trade_date', 'report_date', etc.)
        date_col = None
        col_names = {c.name for c in table.columns}
        for candidate in ("date", "trade_date", "report_date", "publish_time"):
            if candidate in col_names:
                date_col = candidate
                break

        if not date_col:
            return None

        try:
            if symbol:
                result = db.execute(
                    text(f"SELECT MAX({date_col}) FROM {table_name} WHERE symbol = :symbol"),
                    {"symbol": symbol},
                ).scalar()
            else:
                result = db.execute(
                    text(f"SELECT MAX({date_col}) FROM {table_name}")
                ).scalar()
            return str(result) if result else None
        except Exception:
            return None

    # ------------------------------------------------------------------
    # Smart incremental sync
    # ------------------------------------------------------------------

    async def run_collector_smart(
        self,
        db: Session,
        name: str,
        params: dict | None = None,
        progress_callback=None,
    ) -> dict:
        """Smart incremental sync: check last date in DB, fetch from that date to today."""
        collector_cls = registry.get(name)
        collector = collector_cls()
        effective_params = {**collector.get_default_params(), **(params or {})}

        # Get last data date from DB
        last_date = self.get_last_data_date(
            db, collector.target_table, effective_params.get("symbol")
        )

        if last_date:
            try:
                last = datetime.strptime(str(last_date)[:10], "%Y-%m-%d")
                start = (last + timedelta(days=1)).strftime("%Y%m%d")
            except ValueError:
                start = None

            if start:
                effective_params["start_date"] = start
                effective_params["end_date"] = datetime.now().strftime("%Y%m%d")

        # Run with incremental mode (force=False)
        return await self.run_collector(db, name, effective_params, force=False)

    async def run_collector_batch_smart(
        self,
        db: Session,
        name: str,
        params: dict | None = None,
        progress_callback=None,
    ) -> dict:
        """Smart batch sync: for each stock, check last date and fetch from there."""
        collector_cls = registry.get(name)
        collector = collector_cls()

        if "symbol" not in collector.params_schema:
            # Market-level: just run smart sync directly
            return await self.run_collector_smart(db, name, params, progress_callback)

        # Get stock list
        stock_list_table = DataCollectionBase.metadata.tables.get("stock_list")
        all_symbols = []
        if stock_list_table is not None:
            try:
                result = db.execute(text("SELECT symbol FROM stock_list"))
                all_symbols = [row[0] for row in result.fetchall()]
            except Exception:
                all_symbols = []

        if not all_symbols:
            import akshare as ak

            def _get_all_stocks():
                df = ak.stock_info_a_code_name()
                return df["code"].tolist()

            all_symbols = await asyncio.to_thread(_get_all_stocks)

        total = len(all_symbols)

        # Create log entry
        reg_record = (
            db.query(CollectorRegistryModel)
            .filter(CollectorRegistryModel.name == name)
            .first()
        )
        log = CollectionLog(
            collector_id=reg_record.id,
            status="running",
            params={**(params or {}), "smart_sync": True, "total_stocks": total},
            started_at=datetime.utcnow(),
        )
        db.add(log)
        db.commit()

        sem = asyncio.Semaphore(5)
        completed = 0
        failed = 0

        async def _collect_one(symbol: str):
            nonlocal completed, failed
            if is_cancelled(name):
                return
            async with sem:
                if is_cancelled(name):
                    return
                try:
                    sym = ensure_exchange_suffix(symbol)
                    effective_params = {
                        **collector.get_default_params(),
                        **(params or {}),
                        "symbol": sym,
                    }

                    # Check last date for this specific stock
                    last_date = self.get_last_data_date(db, collector.target_table, sym)
                    if last_date:
                        try:
                            last = datetime.strptime(str(last_date)[:10], "%Y-%m-%d")
                            effective_params["start_date"] = (
                                last + timedelta(days=1)
                            ).strftime("%Y%m%d")
                            effective_params["end_date"] = datetime.now().strftime(
                                "%Y%m%d"
                            )
                        except ValueError:
                            pass

                    df = await collector.execute(effective_params)
                    df = collector.map_fields(df)
                    count = self._upsert(db, collector.target_table, df, force=False)
                    completed += 1
                    if progress_callback:
                        await progress_callback(
                            {
                                "type": "progress",
                                "collector": name,
                                "current": completed,
                                "total": total,
                                "symbol": symbol,
                                "count": count,
                            }
                        )
                except Exception as e:
                    failed += 1
                    completed += 1
                    if progress_callback:
                        await progress_callback(
                            {
                                "type": "log",
                                "level": "error",
                                "collector": name,
                                "message": f"{symbol} 采集失败: {str(e)[:100]}",
                            }
                        )

        tasks = [asyncio.create_task(_collect_one(s)) for s in all_symbols]
        await asyncio.gather(*tasks, return_exceptions=True)

        log.status = "success" if failed == 0 else "partial"
        log.records_count = completed - failed
        log.completed_at = datetime.utcnow()
        log.duration_ms = int((time.time() - log.started_at.timestamp()) * 1000)
        if failed > 0:
            log.error_message = f"{failed} stocks failed"
        db.commit()

        return {
            "status": log.status,
            "total": total,
            "completed": completed,
            "failed": failed,
            "duration_ms": log.duration_ms,
        }
