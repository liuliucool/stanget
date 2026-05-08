"""BalanceSheetCollector -- 资产负债表 (stock_balance_sheet_by_report_em)."""

from __future__ import annotations

import asyncio

import pandas as pd

from tradingagents.collectors.base import BaseCollector, ValidationResult
from tradingagents.collectors.field_maps import AKSHARE_FIELD_MAPS, TABLE_SCHEMAS
from tradingagents.collectors.validators import BaseValidator


class BalanceSheetCollector(BaseCollector):
    name = "stock_balance_sheet_by_report_em"
    display_name = "资产负债表"
    description = "获取个股资产负债表，包括总资产/总负债/所有者权益/商誉等，来源东方财富"
    fields = ["symbol", "date", "total_assets", "total_liabilities", "total_equity", "current_assets", "current_liabilities", "goodwill", "debt_ratio", "current_ratio"]
    category = "fundamental_data"
    target_table = "stock_balance_sheet"
    params_schema = {
        "symbol": {"type": "string", "required": True, "description": "股票代码"},
    }

    async def collect(self, params: dict) -> pd.DataFrame:
        import akshare as ak

        def _fetch():
            return ak.stock_balance_sheet_by_report_em(
                symbol=params["symbol"]
            )

        return await asyncio.to_thread(_fetch)

    def map_fields(self, raw_df: pd.DataFrame) -> pd.DataFrame:
        field_map = AKSHARE_FIELD_MAPS.get(
            "stock_balance_sheet_by_report_em", {}
        )
        df = raw_df.rename(columns=field_map)
        schema = TABLE_SCHEMAS.get("stock_balance_sheet", {})
        cols = [c for c in schema.keys() if c in df.columns]
        return df[cols]

    def validate(self, df: pd.DataFrame) -> ValidationResult:
        v = BaseValidator()
        return v.check_required_fields(df, ["symbol"])


# Register at import time
from tradingagents.collectors.registry import registry  # noqa: E402

registry.register(BalanceSheetCollector)
