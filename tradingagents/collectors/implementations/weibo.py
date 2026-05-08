"""微博情绪数据采集器."""

from __future__ import annotations

import asyncio

import pandas as pd

from tradingagents.collectors.base import BaseCollector, ValidationResult
from tradingagents.collectors.field_maps import AKSHARE_FIELD_MAPS, TABLE_SCHEMAS
from tradingagents.collectors.registry import registry
from tradingagents.collectors.validators import BaseValidator


class WeiboCollector(BaseCollector):
    """Collects Weibo sentiment (微博情绪) data from AKShare."""

    name = "stock_js_weibo_report"
    display_name = "微博情绪"
    description = "获取微博股票情绪数据，包括热搜排名/热度值/情绪指数，来源东方财富"
    fields = ["symbol", "date", "sentiment_score", "mention_count"]
    category = "sentiment_data"
    target_table = "stock_weibo_sentiment"
    params_schema = {
        "time_period": {
            "type": "string",
            "default": "CNHOUR12",
            "description": "时间周期",
            "choices": [
                "CNHOUR2",
                "CNHOUR6",
                "CNHOUR12",
                "CNDAY1",
                "CNDAY3",
                "CNDAY7",
                "CNDAY30",
            ],
        },
    }

    async def collect(self, params: dict) -> pd.DataFrame:
        import akshare as ak
        from datetime import datetime

        time_period = params.get("time_period", "CNHOUR12")

        def _fetch():
            return ak.stock_js_weibo_report(time_period=time_period)

        df = await asyncio.to_thread(_fetch)
        # API does not return date or mention_count; inject date
        if df is not None and not df.empty:
            df["date"] = datetime.now().strftime("%Y-%m-%d")
        return df

    def map_fields(self, raw_df: pd.DataFrame) -> pd.DataFrame:
        field_map = AKSHARE_FIELD_MAPS.get("stock_js_weibo_report", {})
        df = raw_df.rename(columns=field_map)
        schema = TABLE_SCHEMAS.get("stock_weibo_sentiment", {})
        cols = [c for c in schema if c in df.columns]
        return df[cols]

    def validate(self, df: pd.DataFrame) -> ValidationResult:
        v = BaseValidator()
        return v.check_required_fields(df, ["symbol", "date"])


registry.register(WeiboCollector)
