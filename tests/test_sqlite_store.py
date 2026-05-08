"""Tests for tradingagents.dataflows.sqlite_store"""

import pytest
from datetime import datetime
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from tradingagents.dataflows.db_models import (
    DataCollectionBase,
    StockOHLCV,
    StockFundamentals,
    StockBalanceSheet,
    StockCashflow,
    StockIncomeStatement,
    StockNews,
    StockInsiderTransactions,
)
from tradingagents.dataflows.sqlite_store import DataNotFoundError, SQLiteStore


@pytest.fixture
def db_url(tmp_path):
    """Create a temporary SQLite database URL."""
    # Use forward slashes for cross-platform SQLite URL compatibility
    path = str(tmp_path / "test.db").replace("\\", "/")
    return f"sqlite:///{path}"


@pytest.fixture
def empty_store(db_url):
    """SQLiteStore with empty DB (tables created, no data)."""
    engine = create_engine(db_url)
    DataCollectionBase.metadata.create_all(engine)
    engine.dispose()
    return SQLiteStore(db_url=db_url)


@pytest.fixture
def populated_store(db_url):
    """SQLiteStore with sample data loaded."""
    engine = create_engine(db_url)
    DataCollectionBase.metadata.create_all(engine)

    with Session(engine) as session:
        # OHLCV data for 600519
        for i, day in enumerate(range(1, 11)):
            session.add(StockOHLCV(
                symbol="600519",
                date=f"2026-04-{day:02d}",
                open=100.0 + i,
                high=105.0 + i,
                low=98.0 + i,
                close=102.0 + i,
                volume=1000000 + i * 10000,
                turnover_rate=1.5,
            ))

        # Fundamentals
        session.add(StockFundamentals(
            symbol="600519", date="2026-03-31",
            pe_ttm=30.5, pb=10.2, ps_ttm=15.0,
            roe=25.0, eps=10.5, market_cap=2000000000,
            book_value_per_share=50.0, dividend_yield=1.5,
            revenue_yoy=10.0, net_profit_yoy=12.0,
            gross_margin=90.0, net_margin=50.0,
        ))

        # Balance sheet
        session.add(StockBalanceSheet(
            symbol="600519", date="2026-03-31",
            total_assets=10000000, total_liabilities=3000000,
            total_equity=7000000, current_assets=5000000,
            current_liabilities=2000000, goodwill=0,
            debt_ratio=30.0, current_ratio=2.5,
        ))

        # Cashflow
        session.add(StockCashflow(
            symbol="600519", date="2026-03-31",
            operating_cashflow=500000, investing_cashflow=-200000,
            financing_cashflow=-100000, free_cashflow=300000,
        ))

        # Income statement
        session.add(StockIncomeStatement(
            symbol="600519", date="2026-03-31",
            revenue=3000000, net_profit=1500000,
            deducted_net_profit=1400000, gross_margin=90.0,
            net_margin=50.0, eps=10.5,
        ))

        # News
        session.add(StockNews(
            symbol="600519", title="茅台Q1业绩超预期",
            content="贵州茅台一季度营收增长10%", source="东方财富",
            publish_time="2026-04-01 10:00:00", url="https://example.com/1",
        ))
        session.add(StockNews(
            symbol="600519", title="白酒板块集体走强",
            content="白酒板块今日涨幅居前", source="同花顺",
            publish_time="2026-04-02 14:00:00", url="https://example.com/2",
        ))

        # Global news (symbol is null)
        session.add(StockNews(
            symbol=None, title="央行降准0.5个百分点",
            content="中国人民银行决定降准", source="新华社",
            publish_time="2026-04-01 08:00:00", url="https://example.com/3",
        ))

        # Insider transactions
        session.add(StockInsiderTransactions(
            symbol="600519", insider_name="张三",
            role="董事", transaction_type="增持",
            quantity=10000, price=100.5,
            transaction_date="2026-03-15", holding_after=50000,
        ))

        session.flush()
        session.commit()

    engine.dispose()
    store = SQLiteStore(db_url=db_url)
    store._stale_hours = 999999  # Disable stale check for tests with historical data
    return store


# ---------- Test class structure ----------

def test_sqlite_store_has_all_9_methods():
    """SQLiteStore must expose all 9 vendor interface methods."""
    methods = [
        "get_stock_data",
        "get_indicators",
        "get_fundamentals",
        "get_balance_sheet",
        "get_cashflow",
        "get_income_statement",
        "get_news",
        "get_global_news",
        "get_insider_transactions",
    ]
    for m in methods:
        assert hasattr(SQLiteStore, m), f"Missing method: {m}"
        assert callable(getattr(SQLiteStore, m)), f"Method not callable: {m}"


# ---------- DataNotFoundError on empty DB ----------

def test_get_stock_data_raises_on_empty_db(empty_store):
    """get_stock_data raises DataNotFoundError when DB has no data."""
    with pytest.raises(DataNotFoundError):
        empty_store.get_stock_data("600519", "2026-01-01", "2026-04-30")


def test_get_fundamentals_raises_on_empty_db(empty_store):
    with pytest.raises(DataNotFoundError):
        empty_store.get_fundamentals("600519")


def test_get_balance_sheet_raises_on_empty_db(empty_store):
    with pytest.raises(DataNotFoundError):
        empty_store.get_balance_sheet("600519")


def test_get_cashflow_raises_on_empty_db(empty_store):
    with pytest.raises(DataNotFoundError):
        empty_store.get_cashflow("600519")


def test_get_income_statement_raises_on_empty_db(empty_store):
    with pytest.raises(DataNotFoundError):
        empty_store.get_income_statement("600519")


def test_get_news_raises_on_empty_db(empty_store):
    with pytest.raises(DataNotFoundError):
        empty_store.get_news("600519")


def test_get_global_news_raises_on_empty_db(empty_store):
    with pytest.raises(DataNotFoundError):
        empty_store.get_global_news()


def test_get_insider_transactions_raises_on_empty_db(empty_store):
    with pytest.raises(DataNotFoundError):
        empty_store.get_insider_transactions("600519")


def test_get_indicators_raises_on_empty_db(empty_store):
    with pytest.raises(DataNotFoundError):
        empty_store.get_indicators("600519", "close_50_sma", "2026-04-10", 30)


# ---------- Happy path with populated data ----------

def test_get_stock_data_returns_csv(populated_store):
    """get_stock_data returns CSV string with header when data exists."""
    result = populated_store.get_stock_data("600519", "2026-04-01", "2026-04-10")
    assert isinstance(result, str)
    assert "600519" in result
    assert "date" in result.lower() or "open" in result.lower()
    # Should contain data rows
    lines = [l for l in result.strip().split("\n") if l and not l.startswith("#")]
    assert len(lines) >= 2  # header + at least 1 data row


def test_get_stock_data_filters_by_date(populated_store):
    """get_stock_data returns only records in the date range."""
    result = populated_store.get_stock_data("600519", "2026-04-03", "2026-04-05")
    assert "2026-04-03" in result
    assert "2026-04-01" not in result  # Outside range


def test_get_fundamentals_returns_string(populated_store):
    result = populated_store.get_fundamentals("600519")
    assert isinstance(result, str)
    assert "600519" in result
    assert len(result) > 50


def test_get_balance_sheet_returns_string(populated_store):
    result = populated_store.get_balance_sheet("600519")
    assert isinstance(result, str)
    assert "600519" in result


def test_get_cashflow_returns_string(populated_store):
    result = populated_store.get_cashflow("600519")
    assert isinstance(result, str)
    assert "600519" in result


def test_get_income_statement_returns_string(populated_store):
    result = populated_store.get_income_statement("600519")
    assert isinstance(result, str)
    assert "600519" in result


def test_get_news_returns_string(populated_store):
    result = populated_store.get_news("600519")
    assert isinstance(result, str)
    assert "600519" in result
    # Should contain news titles
    assert "茅台" in result or "白酒" in result


def test_get_global_news_returns_string(populated_store):
    result = populated_store.get_global_news()
    assert isinstance(result, str)
    # Should contain the global news
    assert "央行" in result


def test_get_insider_transactions_returns_string(populated_store):
    result = populated_store.get_insider_transactions("600519")
    assert isinstance(result, str)
    assert "600519" in result or "张三" in result


def test_get_indicators_returns_string(populated_store):
    result = populated_store.get_indicators("600519", "close_50_sma", "2026-04-10", 5)
    assert isinstance(result, str)
    assert "close_50_sma" in result.lower() or "50" in result


def test_get_indicators_invalid_indicator_raises(populated_store):
    """Invalid indicator name should raise ValueError."""
    with pytest.raises(ValueError):
        populated_store.get_indicators("600519", "invalid_indicator", "2026-04-10", 30)
