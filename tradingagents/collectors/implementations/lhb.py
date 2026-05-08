"""龙虎榜数据采集器."""

from __future__ import annotations

import asyncio

import pandas as pd

from tradingagents.collectors.base import BaseCollector, ValidationResult
from tradingagents.collectors.field_maps import AKSHARE_FIELD_MAPS, TABLE_SCHEMAS
from tradingagents.collectors.registry import registry
from tradingagents.collectors.validators import BaseValidator


class LHBCollector(BaseCollector):
    """Collects Dragon-Tiger list (龙虎榜) data from AKShare."""

    name = "stock_lhb_detail_em"
    display_name = "龙虎榜"
    rate_limit = 0.5
    description = "获取龙虎榜交易详情，包括净买入额、买卖席位、上榜原因等，来源东方财富"
    fields = ["symbol", "trade_date", "reason", "buy_amount", "sell_amount", "net_buy_amount", "close", "change_pct", "turnover_rate"]
    category = "a_share_special"
    target_table = "stock_lhb"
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
            return ak.stock_lhb_detail_em(
                start_date=params["start_date"],
                end_date=params["end_date"],
            )

        return await asyncio.to_thread(_fetch)

    def map_fields(self, raw_df: pd.DataFrame) -> pd.DataFrame:
        field_map = AKSHARE_FIELD_MAPS.get("stock_lhb_detail_em", {})
        df = raw_df.rename(columns=field_map)
        schema = TABLE_SCHEMAS.get("stock_lhb", {})
        cols = [c for c in schema if c in df.columns]
        return df[cols]

    def validate(self, df: pd.DataFrame) -> ValidationResult:
        v = BaseValidator()
        return v.check_required_fields(df, ["symbol", "trade_date"])


registry.register(LHBCollector)
