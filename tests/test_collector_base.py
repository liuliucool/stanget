"""Tests for BaseCollector ABC and ValidationResult."""

from abc import ABC
from datetime import datetime

import pandas as pd
import pytest

from tradingagents.collectors.base import BaseCollector, ValidationResult


# ---------------------------------------------------------------------------
# ValidationResult tests
# ---------------------------------------------------------------------------


class TestValidationResult:
    def test_default_is_valid(self):
        vr = ValidationResult()
        assert vr.is_valid is True
        assert vr.errors == []
        assert vr.warnings == []

    def test_add_error_sets_is_valid_false(self):
        vr = ValidationResult()
        vr.add_error("something broke")
        assert vr.is_valid is False
        assert "something broke" in vr.errors

    def test_add_warning_keeps_is_valid_true(self):
        vr = ValidationResult()
        vr.add_warning("minor issue")
        assert vr.is_valid is True
        assert "minor issue" in vr.warnings

    def test_merge_combines_errors_and_warnings(self):
        vr1 = ValidationResult()
        vr1.add_error("err1")
        vr1.add_warning("warn1")

        vr2 = ValidationResult()
        vr2.add_error("err2")
        vr2.add_warning("warn2")

        vr1.merge(vr2)

        assert vr1.is_valid is False
        assert "err1" in vr1.errors
        assert "err2" in vr1.errors
        assert "warn1" in vr1.warnings
        assert "warn2" in vr1.warnings

    def test_to_dict(self):
        vr = ValidationResult()
        vr.add_error("bad")
        vr.add_warning("fyi")

        d = vr.to_dict()
        assert d == {
            "is_valid": False,
            "errors": ["bad"],
            "warnings": ["fyi"],
        }


# ---------------------------------------------------------------------------
# BaseCollector tests
# ---------------------------------------------------------------------------


class TestBaseCollector:
    def test_cannot_instantiate_directly(self):
        """BaseCollector is abstract and must not be instantiated."""
        with pytest.raises(TypeError):
            BaseCollector()  # type: ignore[abstract]

    def test_concrete_subclass_works(self):
        """A fully-implemented subclass can be instantiated and used."""

        class DummyCollector(BaseCollector):
            name = "dummy"
            display_name = "Dummy"
            category = "test"
            target_table = "dummy_table"
            params_schema = {
                "type": "object",
                "properties": {
                    "symbol": {"type": "string", "default": "000001"},
                },
            }

            async def collect(self, params: dict) -> pd.DataFrame:
                return pd.DataFrame({"col": [1, 2, 3]})

            def map_fields(self, raw_df: pd.DataFrame) -> pd.DataFrame:
                return raw_df.rename(columns={"col": "value"})

        collector = DummyCollector()
        assert collector.name == "dummy"
        assert collector.display_name == "Dummy"
        assert collector.category == "test"
        assert collector.target_table == "dummy_table"

    def test_concrete_subclass_has_all_required_attributes(self):
        class DummyCollector(BaseCollector):
            name = "test_api"
            display_name = "Test API"
            description = "Test description"
            fields = ["field1", "field2"]
            category = "test_cat"
            target_table = "test_table"
            params_schema = {"type": "object", "properties": {}}

            async def collect(self, params: dict) -> pd.DataFrame:
                return pd.DataFrame()

            def map_fields(self, raw_df: pd.DataFrame) -> pd.DataFrame:
                return raw_df

        c = DummyCollector()
        # All class attributes present
        assert hasattr(c, "name")
        assert hasattr(c, "display_name")
        assert hasattr(c, "description")
        assert hasattr(c, "fields")
        assert hasattr(c, "category")
        assert hasattr(c, "target_table")
        assert hasattr(c, "params_schema")
        # All methods present
        assert callable(c.collect)
        assert callable(c.collect_incremental)
        assert callable(c.map_fields)
        assert callable(c.validate)
        assert callable(c.get_default_params)

    @pytest.mark.asyncio
    async def test_collect_incremental_default_uses_collect(self):
        """Default collect_incremental delegates to collect."""

        class DummyCollector(BaseCollector):
            name = "dummy"
            display_name = "Dummy"
            category = "test"
            target_table = "dummy_table"
            params_schema = {
                "type": "object",
                "properties": {
                    "start_date": {"type": "string", "default": "20200101"},
                },
            }

            async def collect(self, params: dict) -> pd.DataFrame:
                return pd.DataFrame({"x": [params.get("start_date")]})

            def map_fields(self, raw_df: pd.DataFrame) -> pd.DataFrame:
                return raw_df

        c = DummyCollector()
        last_sync = datetime(2024, 6, 15)
        df = await c.collect_incremental({}, last_sync)
        # The default implementation should adjust start_date
        assert not df.empty

    def test_validate_default_returns_valid(self):
        class DummyCollector(BaseCollector):
            name = "dummy"
            display_name = "Dummy"
            category = "test"
            target_table = "dummy_table"
            params_schema = {"type": "object", "properties": {}}

            async def collect(self, params: dict) -> pd.DataFrame:
                return pd.DataFrame()

            def map_fields(self, raw_df: pd.DataFrame) -> pd.DataFrame:
                return raw_df

        c = DummyCollector()
        result = c.validate(pd.DataFrame())
        assert result.is_valid is True

    def test_get_default_params(self):
        class DummyCollector(BaseCollector):
            name = "dummy"
            display_name = "Dummy"
            category = "test"
            target_table = "dummy_table"
            params_schema = {
                "type": "object",
                "properties": {
                    "symbol": {"type": "string", "default": "000001"},
                    "period": {"type": "string", "default": "daily"},
                    "adjust": {"type": "string"},  # no default
                },
            }

            async def collect(self, params: dict) -> pd.DataFrame:
                return pd.DataFrame()

            def map_fields(self, raw_df: pd.DataFrame) -> pd.DataFrame:
                return raw_df

        c = DummyCollector()
        defaults = c.get_default_params()
        assert defaults["symbol"] == "000001"
        assert defaults["period"] == "daily"
        assert "adjust" not in defaults  # no default value
