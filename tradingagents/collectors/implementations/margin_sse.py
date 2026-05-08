"""沪市融资融券数据采集器."""

from __future__ import annotations

import asyncio

import pandas as pd

from tradingagents.collectors.base import BaseCollector, ValidationResult
from tradingagents.collectors.field_maps import AKSHARE_FIELD_MAPS, TABLE_SCHEMAS
from tradingagents.collectors.registry import registry
from tradingagents.collectors.validators import BaseValidator


class MarginSSECollector(BaseCollector):
    """Collects Shanghai margin trading data from AKShare."""

    name = "stock_margin_sse"
    display_name = "沪市融资融券"
    rate_limit = 1.0  # 交易所API敏感，降低请求频率
    description = "获取沪市融资融券数据，包括融资买入额/融资余额/融券卖出量/融券余额，来源上交所"
    fields = ["trade_date", "margin_buy", "margin_balance", "short_sell", "short_balance"]
    category = "a_share_special"
    target_table = "stock_margin"
    params_schema = {
        "start_date": {
            "type": "string",
            "required": True,
            "description": "开始日期YYYYMMDD",
        },
        "end_date": {
            "type": "string",
            "required": True,
            "description": "结束日期YYYYMMDD",
        },
    }

    async def collect(self, params: dict) -> pd.DataFrame:
        import akshare as ak

        def _fetch():
            return ak.stock_margin_sse(
                start_date=params["start_date"],
                end_date=params["end_date"],
            )

        df = await asyncio.to_thread(_fetch)
        df["market"] = "SSE"
        return df

    def map_fields(self, raw_df: pd.DataFrame) -> pd.DataFrame:
        field_map = AKSHARE_FIELD_MAPS.get("stock_margin_sse", {})
        df = raw_df.rename(columns=field_map)
        schema = TABLE_SCHEMAS.get("stock_margin", {})
        cols = [c for c in schema if c in df.columns]
        # Keep market column if present
        if "market" in df.columns and "market" not in cols:
            cols.append("market")
        return df[cols]

    def validate(self, df: pd.DataFrame) -> ValidationResult:
        v = BaseValidator()
        return v.check_required_fields(df, ["trade_date"])


registry.register(MarginSSECollector)
