"""StockListCollector -- A股股票列表 (stock_zh_a_spot_em)."""

from __future__ import annotations

import asyncio

import pandas as pd

from tradingagents.collectors.base import BaseCollector, ValidationResult
from tradingagents.collectors.field_maps import TABLE_SCHEMAS
from tradingagents.collectors.validators import BaseValidator


class StockListCollector(BaseCollector):
    name = "stock_zh_a_spot_em"
    display_name = "A股股票列表"
    description = "获取全市场A股股票代码、名称、市场、行业、最新价等基本信息"
    fields = ["symbol", "name", "market", "industry", "price", "change_pct"]
    category = "core_stock_apis"
    target_table = "stock_list"
    params_schema = {}  # No parameters needed

    async def collect(self, params: dict) -> pd.DataFrame:
        import akshare as ak

        def _fetch():
            return ak.stock_zh_a_spot_em()

        return await asyncio.to_thread(_fetch)

    def map_fields(self, raw_df: pd.DataFrame) -> pd.DataFrame:
        # Map Chinese column names to English
        df = raw_df.rename(columns={
            "代码": "symbol",
            "名称": "name",
            "最新价": "price",
            "涨跌幅": "change_pct",
        })

        # Add market classification based on symbol prefix
        def classify_market(symbol):
            if symbol.startswith("6"):
                return "主板"
            elif symbol.startswith("0"):
                return "主板"
            elif symbol.startswith("3"):
                return "创业板"
            elif symbol.startswith("8") or symbol.startswith("4"):
                return "北交所"
            return "未知"

        df["market"] = df["symbol"].apply(classify_market)

        # Keep only standard columns
        cols = ["symbol", "name", "market", "price", "change_pct"]
        return df[[c for c in cols if c in df.columns]]

    def validate(self, df: pd.DataFrame) -> ValidationResult:
        v = BaseValidator()
        return v.check_required_fields(df, ["symbol", "name"])


# Register at import time
from tradingagents.collectors.registry import registry  # noqa: E402

registry.register(StockListCollector)
