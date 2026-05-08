"""NewsCollector -- 个股新闻 (stock_news_em)."""

from __future__ import annotations

import asyncio

import pandas as pd

from tradingagents.collectors.base import BaseCollector, ValidationResult
from tradingagents.collectors.field_maps import AKSHARE_FIELD_MAPS, TABLE_SCHEMAS
from tradingagents.collectors.validators import BaseValidator


class NewsCollector(BaseCollector):
    name = "stock_news_em"
    display_name = "个股新闻"
    description = "获取个股相关新闻，包括标题/内容/来源/发布时间等，来源东方财富"
    fields = ["symbol", "title", "content", "source", "publish_time", "url"]
    category = "news_data"
    target_table = "stock_news"
    params_schema = {
        "symbol": {"type": "string", "required": True, "description": "股票代码"},
    }

    async def collect(self, params: dict) -> pd.DataFrame:
        import akshare as ak

        def _fetch():
            return ak.stock_news_em(symbol=params["symbol"])

        return await asyncio.to_thread(_fetch)

    def map_fields(self, raw_df: pd.DataFrame) -> pd.DataFrame:
        field_map = AKSHARE_FIELD_MAPS.get("stock_news_em", {})
        df = raw_df.rename(columns=field_map)
        # Ensure symbol column exists — inject from params if missing
        sym = getattr(self, "_current_params", {}).get("symbol", "")
        if "symbol" not in df.columns:
            df["symbol"] = sym
        elif df["symbol"].isna().all() or (df["symbol"] == "").all():
            df["symbol"] = sym
        schema = TABLE_SCHEMAS.get("stock_news", {})
        cols = [c for c in schema.keys() if c in df.columns]
        return df[cols]

    def validate(self, df: pd.DataFrame) -> ValidationResult:
        v = BaseValidator()
        return v.check_required_fields(df, ["symbol"])


# Register at import time
from tradingagents.collectors.registry import registry  # noqa: E402

registry.register(NewsCollector)
