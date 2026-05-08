"""Tests for the 7 existing-data collector classes.

Each test verifies:
1. Required class attributes are present
2. collect, map_fields, validate are callable
3. map_fields correctly renames columns from Chinese to English
"""

from __future__ import annotations

import inspect

import pandas as pd
import pytest

from tradingagents.collectors.base import BaseCollector, ValidationResult
from tradingagents.collectors.field_maps import AKSHARE_FIELD_MAPS, TABLE_SCHEMAS
from tradingagents.collectors.implementations.stock_ohlcv import StockOHLCVCollector
from tradingagents.collectors.implementations.fundamentals_ind import FundamentalsIndCollector
from tradingagents.collectors.implementations.balance_sheet import BalanceSheetCollector
from tradingagents.collectors.implementations.cashflow import CashflowCollector
from tradingagents.collectors.implementations.income_statement import IncomeStatementCollector
from tradingagents.collectors.implementations.news import NewsCollector
from tradingagents.collectors.implementations.insider import InsiderCollector


# ---------------------------------------------------------------------------
# Shared helpers
# ---------------------------------------------------------------------------

ALL_COLLECTORS = [
    StockOHLCVCollector,
    FundamentalsIndCollector,
    BalanceSheetCollector,
    CashflowCollector,
    IncomeStatementCollector,
    NewsCollector,
    InsiderCollector,
]


def _make_raw_df(field_map: dict[str, str], n_rows: int = 2) -> pd.DataFrame:
    """Build a DataFrame with *Chinese* column names from a field map."""
    data = {}
    for cn_name in field_map:
        data[cn_name] = [f"val_{i}" for i in range(n_rows)]
    return pd.DataFrame(data)


# ---------------------------------------------------------------------------
# Parametrised attribute / interface checks
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("cls", ALL_COLLECTORS, ids=lambda c: c.name)
class TestCollectorAttributes:
    """Every collector must expose the required class attributes."""

    def test_has_name(self, cls: type) -> None:
        assert isinstance(cls.name, str) and cls.name

    def test_has_display_name(self, cls: type) -> None:
        assert isinstance(cls.display_name, str) and cls.display_name

    def test_has_category(self, cls: type) -> None:
        assert isinstance(cls.category, str) and cls.category

    def test_has_target_table(self, cls: type) -> None:
        assert isinstance(cls.target_table, str) and cls.target_table

    def test_has_params_schema(self, cls: type) -> None:
        assert isinstance(cls.params_schema, dict)

    def test_is_subclass_of_base(self, cls: type) -> None:
        assert issubclass(cls, BaseCollector)

    def test_has_collect(self, cls: type) -> None:
        assert callable(getattr(cls, "collect", None))

    def test_has_map_fields(self, cls: type) -> None:
        assert callable(getattr(cls, "map_fields", None))

    def test_has_validate(self, cls: type) -> None:
        assert callable(getattr(cls, "validate", None))


# ---------------------------------------------------------------------------
# Per-collector map_fields tests
# ---------------------------------------------------------------------------


class TestStockOHLCVCollector:
    def setup_method(self) -> None:
        self.collector = StockOHLCVCollector()

    def test_name(self) -> None:
        assert self.collector.name == "stock_zh_a_hist"

    def test_category(self) -> None:
        assert self.collector.category == "core_stock_apis"

    def test_target_table(self) -> None:
        assert self.collector.target_table == "stock_ohlcv"

    def test_map_fields_renames_columns(self) -> None:
        field_map = AKSHARE_FIELD_MAPS["stock_zh_a_hist"]
        raw = _make_raw_df(field_map)
        mapped = self.collector.map_fields(raw)
        schema_cols = list(TABLE_SCHEMAS["stock_ohlcv"].keys())
        for col in schema_cols:
            if col in field_map.values():
                assert col in mapped.columns, f"Expected column '{col}' after mapping"

    def test_map_fields_only_keeps_schema_columns(self) -> None:
        field_map = AKSHARE_FIELD_MAPS["stock_zh_a_hist"]
        raw = _make_raw_df(field_map)
        mapped = self.collector.map_fields(raw)
        schema_cols = set(TABLE_SCHEMAS["stock_ohlcv"].keys())
        for col in mapped.columns:
            assert col in schema_cols, f"Unexpected column '{col}' in mapped output"

    def test_validate_passes_on_valid_data(self) -> None:
        df = pd.DataFrame(
            {
                "symbol": ["600000", "600000"],
                "date": ["2024-01-01", "2024-01-02"],
                "close": [10.0, 11.0],
                "open": [9.5, 10.5],
                "high": [10.5, 11.5],
                "low": [9.0, 10.0],
                "volume": [1000, 2000],
            }
        )
        result = self.collector.validate(df)
        assert result.is_valid is True

    def test_validate_fails_when_required_field_missing(self) -> None:
        df = pd.DataFrame(
            {
                "symbol": ["600000"],
                "date": ["2024-01-01"],
                # missing "close"
            }
        )
        result = self.collector.validate(df)
        assert result.is_valid is False

    def test_validate_fails_on_negative_volume(self) -> None:
        df = pd.DataFrame(
            {
                "symbol": ["600000"],
                "date": ["2024-01-01"],
                "close": [10.0],
                "volume": [-100],
            }
        )
        result = self.collector.validate(df)
        assert result.is_valid is False

    def test_validate_fails_on_ohlc_logic_violation(self) -> None:
        df = pd.DataFrame(
            {
                "symbol": ["600000"],
                "date": ["2024-01-01"],
                "close": [10.0],
                "open": [10.0],
                "high": [8.0],  # high < open/close
                "low": [9.0],
                "volume": [1000],
            }
        )
        result = self.collector.validate(df)
        assert result.is_valid is False


class TestFundamentalsIndCollector:
    def setup_method(self) -> None:
        self.collector = FundamentalsIndCollector()

    def test_name(self) -> None:
        assert self.collector.name == "stock_financial_analysis_indicator_em"

    def test_category(self) -> None:
        assert self.collector.category == "fundamental_data"

    def test_target_table(self) -> None:
        assert self.collector.target_table == "stock_fundamentals"

    def test_map_fields_renames_columns(self) -> None:
        field_map = AKSHARE_FIELD_MAPS["stock_financial_analysis_indicator_em"]
        raw = _make_raw_df(field_map)
        mapped = self.collector.map_fields(raw)
        schema_cols = set(TABLE_SCHEMAS["stock_fundamentals"].keys())
        for col in mapped.columns:
            assert col in schema_cols, f"Unexpected column '{col}'"
        # At least some schema columns should be present
        assert len(mapped.columns) > 0


class TestBalanceSheetCollector:
    def setup_method(self) -> None:
        self.collector = BalanceSheetCollector()

    def test_name(self) -> None:
        assert self.collector.name == "stock_balance_sheet_by_report_em"

    def test_category(self) -> None:
        assert self.collector.category == "fundamental_data"

    def test_target_table(self) -> None:
        assert self.collector.target_table == "stock_balance_sheet"

    def test_map_fields_renames_columns(self) -> None:
        field_map = AKSHARE_FIELD_MAPS["stock_balance_sheet_by_report_em"]
        raw = _make_raw_df(field_map)
        mapped = self.collector.map_fields(raw)
        schema_cols = set(TABLE_SCHEMAS["stock_balance_sheet"].keys())
        for col in mapped.columns:
            assert col in schema_cols, f"Unexpected column '{col}'"


class TestCashflowCollector:
    def setup_method(self) -> None:
        self.collector = CashflowCollector()

    def test_name(self) -> None:
        assert self.collector.name == "stock_cash_flow_sheet_by_report_em"

    def test_category(self) -> None:
        assert self.collector.category == "fundamental_data"

    def test_target_table(self) -> None:
        assert self.collector.target_table == "stock_cashflow"

    def test_map_fields_renames_columns(self) -> None:
        field_map = AKSHARE_FIELD_MAPS["stock_cash_flow_sheet_by_report_em"]
        raw = _make_raw_df(field_map)
        mapped = self.collector.map_fields(raw)
        schema_cols = set(TABLE_SCHEMAS["stock_cashflow"].keys())
        for col in mapped.columns:
            assert col in schema_cols, f"Unexpected column '{col}'"


class TestIncomeStatementCollector:
    def setup_method(self) -> None:
        self.collector = IncomeStatementCollector()

    def test_name(self) -> None:
        assert self.collector.name == "stock_profit_sheet_by_report_em"

    def test_category(self) -> None:
        assert self.collector.category == "fundamental_data"

    def test_target_table(self) -> None:
        assert self.collector.target_table == "stock_income_statement"

    def test_map_fields_renames_columns(self) -> None:
        field_map = AKSHARE_FIELD_MAPS["stock_profit_sheet_by_report_em"]
        raw = _make_raw_df(field_map)
        mapped = self.collector.map_fields(raw)
        schema_cols = set(TABLE_SCHEMAS["stock_income_statement"].keys())
        for col in mapped.columns:
            assert col in schema_cols, f"Unexpected column '{col}'"


class TestNewsCollector:
    def setup_method(self) -> None:
        self.collector = NewsCollector()

    def test_name(self) -> None:
        assert self.collector.name == "stock_news_em"

    def test_category(self) -> None:
        assert self.collector.category == "news_data"

    def test_target_table(self) -> None:
        assert self.collector.target_table == "stock_news"

    def test_map_fields_renames_columns(self) -> None:
        field_map = AKSHARE_FIELD_MAPS["stock_news_em"]
        raw = _make_raw_df(field_map)
        mapped = self.collector.map_fields(raw)
        schema_cols = set(TABLE_SCHEMAS["stock_news"].keys())
        for col in mapped.columns:
            assert col in schema_cols, f"Unexpected column '{col}'"


class TestInsiderCollector:
    def setup_method(self) -> None:
        self.collector = InsiderCollector()

    def test_name(self) -> None:
        assert self.collector.name == "stock_hold_management_detail_em"

    def test_category(self) -> None:
        assert self.collector.category == "news_data"

    def test_target_table(self) -> None:
        assert self.collector.target_table == "stock_insider_transactions"

    def test_map_fields_renames_columns(self) -> None:
        field_map = AKSHARE_FIELD_MAPS["stock_hold_management_detail_em"]
        raw = _make_raw_df(field_map)
        mapped = self.collector.map_fields(raw)
        schema_cols = set(TABLE_SCHEMAS["stock_insider_transactions"].keys())
        for col in mapped.columns:
            assert col in schema_cols, f"Unexpected column '{col}'"
