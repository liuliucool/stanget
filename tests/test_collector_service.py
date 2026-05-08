"""Tests for CollectorService -- the data collection orchestration layer."""

from __future__ import annotations

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from tradingagents.dataflows.db_models import (
    CollectionLog,
    CollectorRegistry as CollectorRegistryModel,
    DataCollectionBase,
)

# Trigger collector registration before importing the service
import tradingagents.collectors.implementations  # noqa: F401

from web.backend.services.collector_service import CollectorService


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture()
def db_session():
    """In-memory SQLite session with all data-collection tables created."""
    engine = create_engine("sqlite:///:memory:")
    DataCollectionBase.metadata.create_all(engine)
    SessionLocal = sessionmaker(bind=engine)
    session = SessionLocal()
    yield session
    session.close()


@pytest.fixture()
def service():
    return CollectorService()


# ---------------------------------------------------------------------------
# list_collectors
# ---------------------------------------------------------------------------


class TestListCollectors:
    def test_empty_when_no_collectors(self, db_session: Session, service: CollectorService):
        """list_collectors returns empty list when no collectors in DB."""
        result = service.list_collectors(db_session)
        assert result == []

    def test_returns_registered_collectors(self, db_session: Session, service: CollectorService):
        """After sync_registry, list_collectors returns all registered collectors."""
        service.sync_registry(db_session)
        result = service.list_collectors(db_session)
        assert len(result) > 0
        # Check structure of first entry
        first = result[0]
        assert "name" in first
        assert "display_name" in first
        assert "category" in first
        assert "is_enabled" in first
        assert "target_table" in first
        assert "last_sync" in first
        assert "last_status" in first
        assert "last_count" in first


# ---------------------------------------------------------------------------
# get_data_stats
# ---------------------------------------------------------------------------


class TestGetDataStats:
    def test_returns_dict_with_tables(self, db_session: Session, service: CollectorService):
        """get_data_stats returns dict with tables list and total_records."""
        result = service.get_data_stats(db_session)
        assert "tables" in result
        assert "total_records" in result
        assert isinstance(result["tables"], list)
        assert result["total_records"] == 0
        # Should have entries for data tables (not metadata tables)
        table_names = [t["table"] for t in result["tables"]]
        assert "collector_registry" not in table_names
        assert "collection_log" not in table_names


# ---------------------------------------------------------------------------
# get_collection_logs
# ---------------------------------------------------------------------------


class TestGetCollectionLogs:
    def test_empty_when_no_logs(self, db_session: Session, service: CollectorService):
        """get_collection_logs returns empty list when no logs exist."""
        result = service.get_collection_logs(db_session)
        assert result == []

    def test_empty_with_unknown_collector_name(self, db_session: Session, service: CollectorService):
        """Filtering by non-existent collector name returns empty list."""
        result = service.get_collection_logs(db_session, collector_name="nonexistent")
        assert result == []


# ---------------------------------------------------------------------------
# sync_registry
# ---------------------------------------------------------------------------


class TestSyncRegistry:
    def test_creates_entries(self, db_session: Session, service: CollectorService):
        """sync_registry creates entries for all registered collectors."""
        # Pre-condition: no entries
        assert db_session.query(CollectorRegistryModel).count() == 0

        service.sync_registry(db_session)

        count = db_session.query(CollectorRegistryModel).count()
        assert count > 0
        # We know there are 18 collectors registered (from implementations/__init__.py)
        assert count == 18

    def test_idempotent(self, db_session: Session, service: CollectorService):
        """Calling sync_registry twice does not duplicate entries."""
        service.sync_registry(db_session)
        first_count = db_session.query(CollectorRegistryModel).count()

        service.sync_registry(db_session)
        second_count = db_session.query(CollectorRegistryModel).count()

        assert first_count == second_count

    def test_stores_correct_fields(self, db_session: Session, service: CollectorService):
        """Synced entries have correct name, display_name, category, target_table."""
        service.sync_registry(db_session)

        entry = (
            db_session.query(CollectorRegistryModel)
            .filter(CollectorRegistryModel.name == "stock_zh_a_hist")
            .first()
        )
        assert entry is not None
        assert entry.display_name == "A股日线行情"
        assert entry.description == "获取A股日线OHLCV行情数据，支持前复权/后复权，来源东方财富"
        assert entry.fields is not None
        assert "date" in entry.fields
        assert "close" in entry.fields
        assert entry.category == "core_stock_apis"
        assert entry.target_table == "stock_ohlcv"
        assert entry.is_enabled is True
