"""Reusable data validators for the collector system.

Provides ``BaseValidator`` with rule-based checks (required fields, numeric
ranges, negative-value guards, OHLC logic) and a ``validate()`` dispatcher
that applies table-specific rules.
"""

from __future__ import annotations

import pandas as pd

from tradingagents.collectors.base import ValidationResult
from tradingagents.collectors.field_maps import TABLE_SCHEMAS


class BaseValidator:
    """Reusable validation rules for collected data.

    Each ``check_*`` method returns a :class:`ValidationResult` that
    accumulates errors/warnings.  The top-level :meth:`validate` method
    dispatches to the appropriate checks for a given table name.
    """

    # ------------------------------------------------------------------
    # Individual checks
    # ------------------------------------------------------------------

    def check_required_fields(
        self, df: pd.DataFrame, required_cols: list[str]
    ) -> ValidationResult:
        """Check that *required_cols* have no null values.

        An error is recorded for every column that contains at least one null.
        """
        result = ValidationResult()
        for col in required_cols:
            if col not in df.columns:
                result.add_error(f"Missing required column: {col}")
            elif df[col].isnull().any():
                null_count = int(df[col].isnull().sum())
                result.add_error(
                    f"Column '{col}' has {null_count} null value(s)"
                )
        return result

    def check_numeric_range(
        self,
        df: pd.DataFrame,
        col: str,
        min_val: float,
        max_val: float,
    ) -> ValidationResult:
        """Check that numeric values in *col* are within [min_val, max_val]."""
        result = ValidationResult()
        if col not in df.columns:
            result.add_error(f"Column '{col}' not found")
            return result

        numeric = pd.to_numeric(df[col], errors="coerce")
        out_of_range = numeric[(numeric < min_val) | (numeric > max_val)]
        if len(out_of_range) > 0:
            result.add_error(
                f"Column '{col}' has {len(out_of_range)} value(s) "
                f"outside [{min_val}, {max_val}]"
            )
        return result

    def check_no_negatives(
        self, df: pd.DataFrame, cols: list[str]
    ) -> ValidationResult:
        """Check that specified columns have no negative values."""
        result = ValidationResult()
        for col in cols:
            if col not in df.columns:
                result.add_error(f"Column '{col}' not found")
                continue

            numeric = pd.to_numeric(df[col], errors="coerce")
            negatives = numeric[numeric < 0]
            if len(negatives) > 0:
                result.add_error(
                    f"Column '{col}' has {len(negatives)} negative value(s)"
                )
        return result

    def check_ohlc_logic(self, df: pd.DataFrame) -> ValidationResult:
        """Check OHLC invariants: high >= max(open, close) and low <= min(open, close)."""
        result = ValidationResult()
        required = ["open", "high", "low", "close"]
        missing = [c for c in required if c not in df.columns]
        if missing:
            result.add_error(f"Missing OHLC columns: {missing}")
            return result

        # high must be >= open and >= close
        bad_high = df[(df["high"] < df["open"]) | (df["high"] < df["close"])]
        if len(bad_high) > 0:
            result.add_error(
                f"OHLC logic violation: high < open/close in {len(bad_high)} row(s)"
            )

        # low must be <= open and <= close
        bad_low = df[(df["low"] > df["open"]) | (df["low"] > df["close"])]
        if len(bad_low) > 0:
            result.add_error(
                f"OHLC logic violation: low > open/close in {len(bad_low)} row(s)"
            )

        return result

    # ------------------------------------------------------------------
    # Table-level dispatcher
    # ------------------------------------------------------------------

    def validate(self, df: pd.DataFrame, table_name: str) -> ValidationResult:
        """Run all applicable checks for *table_name*.

        Looks up the schema in ``TABLE_SCHEMAS`` and applies:
        1. Required-field (null) checks for all schema columns.
        2. OHLC logic checks when the table contains open/high/low/close.
        """
        result = ValidationResult()

        schema = TABLE_SCHEMAS.get(table_name)
        if schema is None:
            result.add_warning(f"Unknown table '{table_name}'; skipping validation")
            return result

        # 1. Required-field check
        required = list(schema.keys())
        result.merge(self.check_required_fields(df, required))

        # 2. OHLC logic check (if applicable)
        ohlc_cols = {"open", "high", "low", "close"}
        if ohlc_cols.issubset(set(schema.keys())):
            result.merge(self.check_ohlc_logic(df))

        return result
