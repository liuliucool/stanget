"""分红历史数据采集器."""

from __future__ import annotations

import asyncio

import pandas as pd

from tradingagents.collectors.base import BaseCollector, ValidationResult
from tradingagents.collectors.field_maps import AKSHARE_FIELD_MAPS, TABLE_SCHEMAS
from tradingagents.collectors.registry import registry
from tradingagents.collectors.validators import BaseValidator


class DividendCollector(BaseCollector):
    """Collects dividend history (分红历史) data from AKShare."""

    name = "stock_fhps_em"
    display_name = "分红历史"
    description = "获取分红历史数据，包括每股派息/股息率/除权除息日等，来源东方财富"
    fields = ["symbol", "year", "dividend_per_share", "dividend_yield", "ex_dividend_date"]
    category = "a_share_special"
    target_table = "stock_dividend"
    params_schema = {
        "date": {
            "type": "string",
            "required": True,
            "description": "报告期如20231231",
        },
    }

    async def collect(self, params: dict) -> pd.DataFrame:
        import akshare as ak

        def _fetch():
            return ak.stock_fhps_em(date=params["date"])

        return await asyncio.to_thread(_fetch)

    def map_fields(self, raw_df: pd.DataFrame) -> pd.DataFrame:
        field_map = AKSHARE_FIELD_MAPS.get("stock_fhps_em", {})
        df = raw_df.rename(columns=field_map)
        schema = TABLE_SCHEMAS.get("stock_dividend", {})
        cols = [c for c in schema if c in df.columns]
        return df[cols]

    def validate(self, df: pd.DataFrame) -> ValidationResult:
        v = BaseValidator()
        return v.check_required_fields(df, ["symbol", "year"])


registry.register(DividendCollector)
