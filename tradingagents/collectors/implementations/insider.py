"""InsiderCollector -- 内部人交易 (stock_hold_management_detail_em)."""

from __future__ import annotations

import asyncio

import pandas as pd

from tradingagents.collectors.base import BaseCollector, ValidationResult
from tradingagents.collectors.field_maps import AKSHARE_FIELD_MAPS, TABLE_SCHEMAS
from tradingagents.collectors.validators import BaseValidator


class InsiderCollector(BaseCollector):
    name = "stock_hold_management_detail_em"
    display_name = "内部人交易"
    description = "获取董监高持股变动明细，包括变动股数/成交均价/变动后持股等，来源东方财富"
    fields = ["symbol", "insider_name", "role", "transaction_type", "quantity", "price", "transaction_date", "holding_after"]
    category = "news_data"
    target_table = "stock_insider_transactions"
    params_schema = {
        "symbol": {"type": "string", "required": True, "description": "股票代码"},
    }

    async def collect(self, params: dict) -> pd.DataFrame:
        import akshare as ak

        def _fetch():
            return ak.stock_hold_management_detail_em(
                symbol=params["symbol"]
            )

        return await asyncio.to_thread(_fetch)

    def map_fields(self, raw_df: pd.DataFrame) -> pd.DataFrame:
        field_map = AKSHARE_FIELD_MAPS.get(
            "stock_hold_management_detail_em", {}
        )
        df = raw_df.rename(columns=field_map)
        schema = TABLE_SCHEMAS.get("stock_insider_transactions", {})
        cols = [c for c in schema.keys() if c in df.columns]
        return df[cols]

    def validate(self, df: pd.DataFrame) -> ValidationResult:
        v = BaseValidator()
        return v.check_required_fields(df, ["symbol"])


# Register at import time
from tradingagents.collectors.registry import registry  # noqa: E402

registry.register(InsiderCollector)
