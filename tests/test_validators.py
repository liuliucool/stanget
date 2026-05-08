"""Tests for BaseValidator and field_maps."""

from __future__ import annotations

import pandas as pd
import pytest

from tradingagents.collectors.validators import BaseValidator


@pytest.fixture
def validator() -> BaseValidator:
    return BaseValidator()


# ── check_required_fields ────────────────────────────────────────────


class TestCheckRequiredFields:
    def test_passes_with_no_nulls(self, validator: BaseValidator) -> None:
        df = pd.DataFrame({"a": [1, 2, 3], "b": ["x", "y", "z"]})
        result = validator.check_required_fields(df, ["a", "b"])
        assert result.is_valid is True
        assert result.errors == []

    def test_fails_with_nulls(self, validator: BaseValidator) -> None:
        df = pd.DataFrame({"a": [1, None, 3], "b": ["x", "y", "z"]})
        result = validator.check_required_fields(df, ["a", "b"])
        assert result.is_valid is False
        assert len(result.errors) > 0


# ── check_numeric_range ──────────────────────────────────────────────


class TestCheckNumericRange:
    def test_passes_within_range(self, validator: BaseValidator) -> None:
        df = pd.DataFrame({"price": [10.0, 20.0, 30.0]})
        result = validator.check_numeric_range(df, "price", 0, 100)
        assert result.is_valid is True
        assert result.errors == []

    def test_fails_out_of_range(self, validator: BaseValidator) -> None:
        df = pd.DataFrame({"price": [10.0, 200.0, 30.0]})
        result = validator.check_numeric_range(df, "price", 0, 100)
        assert result.is_valid is False
        assert len(result.errors) > 0


# ── check_no_negatives ───────────────────────────────────────────────


class TestCheckNoNegatives:
    def test_passes_with_positive_values(self, validator: BaseValidator) -> None:
        df = pd.DataFrame({"volume": [100, 200, 300], "amount": [1.0, 2.0, 3.0]})
        result = validator.check_no_negatives(df, ["volume", "amount"])
        assert result.is_valid is True
        assert result.errors == []

    def test_fails_with_negative_values(self, validator: BaseValidator) -> None:
        df = pd.DataFrame({"volume": [100, -50, 300], "amount": [1.0, 2.0, 3.0]})
        result = validator.check_no_negatives(df, ["volume", "amount"])
        assert result.is_valid is False
        assert len(result.errors) > 0


# ── check_ohlc_logic ────────────────────────────────────────────────


class TestCheckOhlcLogic:
    def test_passes_with_valid_ohlc(self, validator: BaseValidator) -> None:
        df = pd.DataFrame(
            {
                "open": [10.0, 20.0],
                "high": [12.0, 22.0],
                "low": [9.0, 18.0],
                "close": [11.0, 21.0],
            }
        )
        result = validator.check_ohlc_logic(df)
        assert result.is_valid is True
        assert result.errors == []

    def test_fails_when_high_less_than_open(self, validator: BaseValidator) -> None:
        df = pd.DataFrame(
            {
                "open": [10.0, 20.0],
                "high": [8.0, 22.0],  # high < open on row 0
                "low": [9.0, 18.0],
                "close": [11.0, 21.0],
            }
        )
        result = validator.check_ohlc_logic(df)
        assert result.is_valid is False
        assert len(result.errors) > 0


# ── validate (table-level) ──────────────────────────────────────────


class TestValidate:
    def test_validate_stock_ohlcv_passes(self, validator: BaseValidator) -> None:
        df = pd.DataFrame(
            {
                "symbol": ["600000", "600000"],
                "date": ["2024-01-01", "2024-01-02"],
                "open": [10.0, 10.5],
                "high": [12.0, 11.0],
                "low": [9.0, 10.0],
                "close": [11.0, 10.8],
                "volume": [1_000_000, 1_200_000],
                "amount": [10_000_000, 12_000_000],
                "amplitude": [2.0, 1.5],
                "change_pct": [1.5, -0.5],
                "change": [0.15, -0.05],
                "turnover_rate": [1.5, 2.0],
            }
        )
        result = validator.validate(df, "stock_ohlcv")
        assert result.is_valid is True

    def test_validate_stock_ohlcv_fails_on_nulls(self, validator: BaseValidator) -> None:
        df = pd.DataFrame(
            {
                "symbol": ["600000", None],
                "date": ["2024-01-01", "2024-01-02"],
                "open": [10.0, 10.5],
                "high": [12.0, 11.0],
                "low": [9.0, 10.0],
                "close": [11.0, 10.8],
                "volume": [1_000_000, 1_200_000],
                "amount": [10_000_000, 12_000_000],
                "amplitude": [2.0, 1.5],
                "change_pct": [1.5, -0.5],
                "change": [0.15, -0.05],
                "turnover_rate": [1.5, 2.0],
            }
        )
        result = validator.validate(df, "stock_ohlcv")
        assert result.is_valid is False
