"""CashflowCollector -- 现金流量表 (stock_cash_flow_sheet_by_report_em)."""

from __future__ import annotations

import asyncio

import pandas as pd

from tradingagents.collectors.base import BaseCollector, ValidationResult
from tradingagents.collectors.field_maps import AKSHARE_FIELD_MAPS, TABLE_SCHEMAS
from tradingagents.collectors.validators import BaseValidator


class CashflowCollector(BaseCollector):
    name = "stock_cash_flow_sheet_by_report_em"
    display_name = "现金流量表"
    description = "获取个股现金流量表，包括经营/投资/筹资活动现金流净额，来源东方财富"
    fields = ["symbol", "date", "operating_cashflow", "investing_cashflow", "financing_cashflow"]
    category = "fundamental_data"
    target_table = "stock_cashflow"
    params_schema = {
        "symbol": {"type": "string", "required": True, "description": "股票代码"},
    }

    async def collect(self, params: dict) -> pd.DataFrame:
        import akshare as ak

        def _fetch():
            return ak.stock_cash_flow_sheet_by_report_em(
                symbol=params["symbol"]
            )

        return await asyncio.to_thread(_fetch)

    def map_fields(self, raw_df: pd.DataFrame) -> pd.DataFrame:
        field_map = AKSHARE_FIELD_MAPS.get(
            "stock_cash_flow_sheet_by_report_em", {}
        )
        df = raw_df.rename(columns=field_map)
        schema = TABLE_SCHEMAS.get("stock_cashflow", {})
        cols = [c for c in schema.keys() if c in df.columns]
        return df[cols]

    def validate(self, df: pd.DataFrame) -> ValidationResult:
        v = BaseValidator()
        return v.check_required_fields(df, ["symbol"])


# Register at import time
from tradingagents.collectors.registry import registry  # noqa: E402

registry.register(CashflowCollector)
