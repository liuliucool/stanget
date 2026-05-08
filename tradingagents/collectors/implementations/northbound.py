"""北向资金数据采集器."""

from __future__ import annotations

import asyncio

import pandas as pd

from tradingagents.collectors.base import BaseCollector, ValidationResult
from tradingagents.collectors.field_maps import AKSHARE_FIELD_MAPS, TABLE_SCHEMAS
from tradingagents.collectors.registry import registry
from tradingagents.collectors.validators import BaseValidator


class NorthboundCollector(BaseCollector):
    """Collects northbound capital flow data from AKShare."""

    name = "stock_hsgt_hist_em"
    display_name = "北向资金"
    description = "获取沪深港通北向资金历史数据，包括当日净买入/累计净买入/买卖成交额，来源东方财富"
    fields = ["date", "net_buy", "cumulative_net_buy"]
    category = "a_share_special"
    target_table = "stock_northbound"
    params_schema = {
        "symbol": {
            "type": "string",
            "default": "北向资金",
            "description": "资金方向",
            "choices": ["北向资金", "南向资金", "沪股通", "深股通"],
        },
    }

    async def collect(self, params: dict) -> pd.DataFrame:
        import akshare as ak

        symbol = params.get("symbol", "北向资金")

        def _fetch():
            return ak.stock_hsgt_hist_em(symbol=symbol)

        return await asyncio.to_thread(_fetch)

    def map_fields(self, raw_df: pd.DataFrame) -> pd.DataFrame:
        field_map = AKSHARE_FIELD_MAPS.get("stock_hsgt_hist_em", {})
        df = raw_df.rename(columns=field_map)
        schema = TABLE_SCHEMAS.get("stock_northbound", {})
        cols = [c for c in schema if c in df.columns]
        return df[cols]

    def validate(self, df: pd.DataFrame) -> ValidationResult:
        v = BaseValidator()
        return v.check_required_fields(df, ["date"])


registry.register(NorthboundCollector)
