"""Tests for the 10 new A-share specific collectors.

Each test verifies:
1. The collector has all required class attributes.
2. The collector has callable collect/map_fields/validate methods.
3. The collector is registered in the registry.
4. map_fields works correctly with mock data.
5. validate returns correct results.
"""

from __future__ import annotations

import pandas as pd
import pytest

from tradingagents.collectors.base import BaseCollector, ValidationResult
from tradingagents.collectors.registry import registry

# Import to trigger registration
import tradingagents.collectors.implementations  # noqa: F401


# ---------------------------------------------------------------------------
# Collectors under test: (class_name, name, display_name, category, target_table)
# ---------------------------------------------------------------------------

COLLECTOR_META = [
    ("stock_lhb_detail_em", "龙虎榜", "a_share_special", "stock_lhb"),
    ("stock_margin_sse", "沪市融资融券", "a_share_special", "stock_margin"),
    ("stock_margin_szse", "深市融资融券", "a_share_special", "stock_margin"),
    ("stock_hsgt_hist_em", "北向资金", "a_share_special", "stock_northbound"),
    ("stock_dzjy_mrmx", "大宗交易", "a_share_special", "stock_block_trades"),
    ("stock_gpzy_pledge_ratio_em", "股权质押", "a_share_special", "stock_pledge"),
    ("stock_institute_hold", "机构持仓", "a_share_special", "stock_institutional_holdings"),
    ("stock_board_industry_name_em", "行业板块", "a_share_special", "stock_industry"),
    ("stock_fhps_em", "分红历史", "a_share_special", "stock_dividend"),
    ("stock_js_weibo_report", "微博情绪", "sentiment_data", "stock_weibo_sentiment"),
]


# ---------------------------------------------------------------------------
# Attribute / interface tests
# ---------------------------------------------------------------------------


class TestCollectorAttributes:
    """Verify each collector has the required class attributes and methods."""

    @pytest.mark.parametrize(
        "name,display_name,category,target_table",
        COLLECTOR_META,
        ids=[m[0] for m in COLLECTOR_META],
    )
    def test_has_required_attributes(self, name, display_name, category, target_table):
        cls = registry.get(name)
        assert issubclass(cls, BaseCollector)
        assert cls.name == name
        assert cls.display_name == display_name
        assert cls.category == category
        assert cls.target_table == target_table
        assert hasattr(cls, "params_schema")

    @pytest.mark.parametrize(
        "name",
        [m[0] for m in COLLECTOR_META],
        ids=[m[0] for m in COLLECTOR_META],
    )
    def test_has_callable_methods(self, name):
        cls = registry.get(name)
        instance = cls()
        assert callable(instance.collect)
        assert callable(instance.map_fields)
        assert callable(instance.validate)
        assert callable(instance.collect_incremental)
        assert callable(instance.get_default_params)


# ---------------------------------------------------------------------------
# Registration tests
# ---------------------------------------------------------------------------


class TestRegistration:
    """Verify all 10 collectors are registered."""

    def test_all_ten_registered(self):
        names = [m[0] for m in COLLECTOR_META]
        for n in names:
            cls = registry.get(n)
            assert cls is not None

    def test_registry_count_at_least_ten(self):
        all_collectors = registry.list_all()
        registered_names = {c.name for c in all_collectors}
        for n, _, _, _ in COLLECTOR_META:
            assert n in registered_names


# ---------------------------------------------------------------------------
# map_fields tests with mock data
# ---------------------------------------------------------------------------


class TestMapFields:
    """Verify map_fields renames columns correctly."""

    def test_lhb_map_fields(self):
        from tradingagents.collectors.implementations.lhb import LHBCollector

        raw = pd.DataFrame(
            {
                "代码": ["000001"],
                "上榜日期": ["20240101"],
                "解读": ["test"],
                "净额(元)": [1000000.0],
                "收盘价": [10.5],
                "涨跌幅": [2.5],
                "换手率": [1.2],
            }
        )
        c = LHBCollector()
        mapped = c.map_fields(raw)
        assert "symbol" in mapped.columns
        assert "trade_date" in mapped.columns
        assert "net_buy_amount" in mapped.columns

    def test_margin_sse_map_fields(self):
        from tradingagents.collectors.implementations.margin_sse import MarginSSECollector

        raw = pd.DataFrame(
            {
                "信用交易日期": ["20240101"],
                "融资买入额(元)": [1e8],
                "融资余额(元)": [2e9],
                "融券卖出量(股)": [50000],
                "融券余额(元)": [1e7],
            }
        )
        c = MarginSSECollector()
        mapped = c.map_fields(raw)
        assert "trade_date" in mapped.columns
        assert "margin_buy" in mapped.columns

    def test_northbound_map_fields(self):
        from tradingagents.collectors.implementations.northbound import NorthboundCollector

        raw = pd.DataFrame(
            {
                "日期": ["20240101"],
                "当日净买入(亿)": [50.5],
                "历史累计净买入(亿)": [1000.0],
                "当日买入成交额(亿)": [80.0],
                "当日卖出成交额(亿)": [29.5],
            }
        )
        c = NorthboundCollector()
        mapped = c.map_fields(raw)
        assert "trade_date" in mapped.columns
        assert "net_buy" in mapped.columns

    def test_sector_map_fields(self):
        from tradingagents.collectors.implementations.sector import SectorCollector

        raw = pd.DataFrame(
            {
                "板块代码": ["BK0001"],
                "板块名称": ["银行"],
                "涨跌幅": [1.5],
                "排名": [1],
                "领涨股票": ["招商银行"],
            }
        )
        c = SectorCollector()
        mapped = c.map_fields(raw)
        assert "sector_code" in mapped.columns
        assert "sector_name" in mapped.columns

    def test_weibo_map_fields(self):
        from tradingagents.collectors.implementations.weibo import WeiboCollector

        raw = pd.DataFrame(
            {
                "股票代码": ["000001"],
                "日期": ["20240101"],
                "热搜排名": [5],
                "热度值": [12345.0],
                "情绪指数": [0.75],
            }
        )
        c = WeiboCollector()
        mapped = c.map_fields(raw)
        assert "symbol" in mapped.columns
        assert "date" in mapped.columns
        assert "hot_rank" in mapped.columns


# ---------------------------------------------------------------------------
# validate tests
# ---------------------------------------------------------------------------


class TestValidate:
    """Verify validate catches missing required fields."""

    def test_lhb_validate_passes(self):
        from tradingagents.collectors.implementations.lhb import LHBCollector

        df = pd.DataFrame({"symbol": ["000001"], "trade_date": ["20240101"]})
        c = LHBCollector()
        result = c.validate(df)
        assert result.is_valid is True

    def test_lhb_validate_fails_missing_symbol(self):
        from tradingagents.collectors.implementations.lhb import LHBCollector

        df = pd.DataFrame({"trade_date": ["20240101"]})
        c = LHBCollector()
        result = c.validate(df)
        assert result.is_valid is False
        assert any("symbol" in e for e in result.errors)

    def test_sector_validate_passes(self):
        from tradingagents.collectors.implementations.sector import SectorCollector

        df = pd.DataFrame({"sector_code": ["BK0001"], "sector_name": ["银行"]})
        c = SectorCollector()
        result = c.validate(df)
        assert result.is_valid is True

    def test_weibo_validate_passes(self):
        from tradingagents.collectors.implementations.weibo import WeiboCollector

        df = pd.DataFrame({"symbol": ["000001"], "date": ["20240101"]})
        c = WeiboCollector()
        result = c.validate(df)
        assert result.is_valid is True


# ---------------------------------------------------------------------------
# params_schema tests
# ---------------------------------------------------------------------------


class TestParamsSchema:
    """Verify params_schema is correctly defined."""

    def test_lhb_requires_dates(self):
        from tradingagents.collectors.implementations.lhb import LHBCollector

        c = LHBCollector()
        assert "start_date" in c.params_schema
        assert "end_date" in c.params_schema
        assert c.params_schema["start_date"]["required"] is True

    def test_northbound_has_default(self):
        from tradingagents.collectors.implementations.northbound import NorthboundCollector

        c = NorthboundCollector()
        assert c.params_schema["symbol"]["default"] == "北向资金"

    def test_sector_no_required_params(self):
        from tradingagents.collectors.implementations.sector import SectorCollector

        c = SectorCollector()
        assert c.params_schema == {}

    def test_weibo_has_default(self):
        from tradingagents.collectors.implementations.weibo import WeiboCollector

        c = WeiboCollector()
        assert c.params_schema["time_period"]["default"] == "CNHOUR12"

    def test_margin_szse_requires_date(self):
        from tradingagents.collectors.implementations.margin_szse import MarginSZSECollector

        c = MarginSZSECollector()
        assert "date" in c.params_schema
        assert c.params_schema["date"]["required"] is True
