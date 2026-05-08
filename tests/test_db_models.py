"""Tests for tradingagents.dataflows.db_models"""

import pytest
from datetime import datetime
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from tradingagents.dataflows.db_models import (
    DataCollectionBase,
    CollectorRegistry,
    CollectionLog,
    StockOHLCV,
    StockFundamentals,
    StockBalanceSheet,
    StockCashflow,
    StockIncomeStatement,
    StockNews,
    StockInsiderTransactions,
    StockLhb,
    StockMargin,
    StockNorthbound,
    StockBlockTrade,
    StockPledge,
    StockInstitutional,
    StockSector,
    StockDividend,
    StockWeiboSentiment,
)


@pytest.fixture
def engine():
    """Create in-memory SQLite engine."""
    eng = create_engine("sqlite:///:memory:")
    DataCollectionBase.metadata.create_all(eng)
    return eng


@pytest.fixture
def session(engine):
    """Create a new session for each test."""
    with Session(engine) as sess:
        yield sess


# ---------- collector_registry tests ----------

def test_create_collector_registry(session):
    """Can create a collector_registry record."""
    record = CollectorRegistry(
        name="stock_ohlcv",
        display_name="Stock OHLCV",
        category="market",
        description="Daily OHLCV data",
        params_schema={"type": "object", "properties": {"symbol": {"type": "string"}}},
        default_params={"symbol": "000001"},
        target_table="stock_ohlcv",
        akshare_func="stock_zh_a_hist",
    )
    session.add(record)
    session.commit()

    result = session.query(CollectorRegistry).first()
    assert result is not None
    assert result.name == "stock_ohlcv"
    assert result.display_name == "Stock OHLCV"
    assert result.category == "market"
    assert result.is_enabled is True
    assert result.created_at is not None


def test_collector_registry_name_unique(session):
    """collector_registry name uniqueness constraint."""
    r1 = CollectorRegistry(
        name="stock_ohlcv",
        display_name="Stock OHLCV",
        category="market",
        params_schema={},
        default_params={},
        target_table="stock_ohlcv",
        akshare_func="stock_zh_a_hist",
    )
    r2 = CollectorRegistry(
        name="stock_ohlcv",
        display_name="Duplicate",
        category="market",
        params_schema={},
        default_params={},
        target_table="stock_ohlcv",
        akshare_func="stock_zh_a_hist",
    )
    session.add(r1)
    session.commit()
    session.add(r2)
    with pytest.raises(IntegrityError):
        session.commit()


# ---------- collection_log tests ----------

def test_create_collection_log(session):
    """Can create a collection_log record."""
    # First create a collector to reference
    collector = CollectorRegistry(
        name="stock_ohlcv",
        display_name="Stock OHLCV",
        category="market",
        params_schema={},
        default_params={},
        target_table="stock_ohlcv",
        akshare_func="stock_zh_a_hist",
    )
    session.add(collector)
    session.commit()

    log = CollectionLog(
        collector_id=collector.id,
        status="success",
        params={"symbol": "000001"},
        records_count=100,
        started_at=datetime(2026, 5, 8, 10, 0, 0),
        completed_at=datetime(2026, 5, 8, 10, 0, 5),
        duration_ms=5000,
    )
    session.add(log)
    session.commit()

    result = session.query(CollectionLog).first()
    assert result is not None
    assert result.collector_id == collector.id
    assert result.status == "success"
    assert result.records_count == 100
    assert result.duration_ms == 5000


# ---------- stock_ohlcv tests ----------

def test_create_stock_ohlcv_with_auto_collected_at(session):
    """Can create stock_ohlcv record with collected_at auto-set."""
    record = StockOHLCV(
        symbol="000001",
        date="2026-05-08",
        open=10.5,
        high=11.0,
        low=10.0,
        close=10.8,
        volume=1000000,
        turnover_rate=1.5,
    )
    session.add(record)
    session.commit()

    result = session.query(StockOHLCV).first()
    assert result is not None
    assert result.symbol == "000001"
    assert result.date == "2026-05-08"
    assert result.open == 10.5
    assert result.collected_at is not None


def test_stock_ohlcv_unique_constraint(session):
    """stock_ohlcv unique constraint on (symbol, date)."""
    r1 = StockOHLCV(symbol="000001", date="2026-05-08", open=10.0, high=11.0, low=9.0, close=10.5, volume=100)
    r2 = StockOHLCV(symbol="000001", date="2026-05-08", open=10.0, high=11.0, low=9.0, close=10.5, volume=200)
    session.add(r1)
    session.commit()
    session.add(r2)
    with pytest.raises(IntegrityError):
        session.commit()


# ---------- All 17 data tables exist test ----------

ALL_DATA_TABLES = [
    "collector_registry",
    "collection_log",
    "stock_ohlcv",
    "stock_fundamentals",
    "stock_balance_sheet",
    "stock_cashflow",
    "stock_income_statement",
    "stock_news",
    "stock_insider_transactions",
    "stock_lhb",
    "stock_margin",
    "stock_northbound",
    "stock_block_trade",
    "stock_pledge",
    "stock_institutional",
    "stock_sector",
    "stock_dividend",
    "stock_weibo_sentiment",
]


def test_all_tables_exist(engine):
    """All 17 data tables + 2 metadata tables exist in metadata."""
    inspector = inspect(engine)
    table_names = inspector.get_table_names()
    for table_name in ALL_DATA_TABLES:
        assert table_name in table_names, f"Table '{table_name}' not found in DB"
