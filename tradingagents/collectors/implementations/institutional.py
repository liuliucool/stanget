"""机构持仓数据采集器."""

from __future__ import annotations

import asyncio

import pandas as pd

from tradingagents.collectors.base import BaseCollector, ValidationResult
from tradingagents.collectors.field_maps import AKSHARE_FIELD_MAPS, TABLE_SCHEMAS
from tradingagents.collectors.registry import registry
from tradingagents.collectors.validators import BaseValidator


class InstitutionalCollector(BaseCollector):
    """Collects institutional holding data from AKShare."""

    name = "stock_institute_hold"
    display_name = "机构持仓"
    category = "a_share_special"
    target_table = "stock_institutional_holdings"
    params_schema = {
        "symbol": {
            "type": "string",
            "required": True,
            "description": "报告期代码如20241=2024一季报",
        },
    }

    async def collect(self, params: dict) -> pd.DataFrame:
        import akshare as ak

        def _fetch():
            return ak.stock_institute_hold(symbol=params["symbol"])

        return await asyncio.to_thread(_fetch)

    def map_fields(self, raw_df: pd.DataFrame) -> pd.DataFrame:
        field_map = AKSHARE_FIELD_MAPS.get("stock_institute_hold", {})
        df = raw_df.rename(columns=field_map)
        schema = TABLE_SCHEMAS.get("stock_institutional_holdings", {})
        cols = [c for c in schema if c in df.columns]
        return df[cols]

    def validate(self, df: pd.DataFrame) -> ValidationResult:
        v = BaseValidator()
        return v.check_required_fields(df, ["symbol", "report_date"])


registry.register(InstitutionalCollector)
