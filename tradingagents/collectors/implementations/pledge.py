"""股权质押数据采集器."""

from __future__ import annotations

import asyncio

import pandas as pd

from tradingagents.collectors.base import BaseCollector, ValidationResult
from tradingagents.collectors.field_maps import AKSHARE_FIELD_MAPS, TABLE_SCHEMAS
from tradingagents.collectors.registry import registry
from tradingagents.collectors.validators import BaseValidator


class PledgeCollector(BaseCollector):
    """Collects equity pledge (股权质押) data from AKShare."""

    name = "stock_gpzy_pledge_ratio_em"
    display_name = "股权质押"
    description = "获取股权质押数据，包括质押比例/质押股数等，来源东方财富"
    fields = ["symbol", "pledge_ratio", "pledge_shares"]
    category = "a_share_special"
    target_table = "stock_pledge"
    params_schema = {
        "date": {
            "type": "string",
            "required": True,
            "description": "日期YYYYMMDD",
        },
    }

    async def collect(self, params: dict) -> pd.DataFrame:
        import akshare as ak

        def _fetch():
            return ak.stock_gpzy_pledge_ratio_em(date=params["date"])

        return await asyncio.to_thread(_fetch)

    def map_fields(self, raw_df: pd.DataFrame) -> pd.DataFrame:
        field_map = AKSHARE_FIELD_MAPS.get("stock_gpzy_pledge_ratio_em", {})
        df = raw_df.rename(columns=field_map)
        schema = TABLE_SCHEMAS.get("stock_pledge", {})
        cols = [c for c in schema if c in df.columns]
        return df[cols]

    def validate(self, df: pd.DataFrame) -> ValidationResult:
        v = BaseValidator()
        return v.check_required_fields(df, ["symbol"])


registry.register(PledgeCollector)
