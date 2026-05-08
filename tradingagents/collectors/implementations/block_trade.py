"""大宗交易数据采集器."""

from __future__ import annotations

import asyncio

import pandas as pd

from tradingagents.collectors.base import BaseCollector, ValidationResult
from tradingagents.collectors.field_maps import AKSHARE_FIELD_MAPS, TABLE_SCHEMAS
from tradingagents.collectors.registry import registry
from tradingagents.collectors.validators import BaseValidator


class BlockTradeCollector(BaseCollector):
    """Collects block trade (大宗交易) data from AKShare."""

    name = "stock_dzjy_mrmx"
    display_name = "大宗交易"
    category = "a_share_special"
    target_table = "stock_block_trades"
    params_schema = {
        "symbol": {
            "type": "string",
            "default": "A股",
            "description": "证券类型",
        },
        "start_date": {
            "type": "string",
            "description": "开始日期YYYYMMDD",
        },
        "end_date": {
            "type": "string",
            "description": "结束日期YYYYMMDD",
        },
    }

    async def collect(self, params: dict) -> pd.DataFrame:
        import akshare as ak

        symbol = params.get("symbol", "A股")
        start_date = params.get("start_date", "")
        end_date = params.get("end_date", "")

        def _fetch():
            kwargs: dict = {"symbol": symbol}
            if start_date:
                kwargs["start_date"] = start_date
            if end_date:
                kwargs["end_date"] = end_date
            return ak.stock_dzjy_mrmx(**kwargs)

        return await asyncio.to_thread(_fetch)

    def map_fields(self, raw_df: pd.DataFrame) -> pd.DataFrame:
        field_map = AKSHARE_FIELD_MAPS.get("stock_dzjy_mrmx", {})
        df = raw_df.rename(columns=field_map)
        schema = TABLE_SCHEMAS.get("stock_block_trades", {})
        cols = [c for c in schema if c in df.columns]
        return df[cols]

    def validate(self, df: pd.DataFrame) -> ValidationResult:
        v = BaseValidator()
        return v.check_required_fields(df, ["symbol", "trade_date"])


registry.register(BlockTradeCollector)
