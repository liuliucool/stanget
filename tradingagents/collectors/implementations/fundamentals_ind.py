"""FundamentalsIndCollector -- 财务指标 (stock_financial_analysis_indicator_em)."""

from __future__ import annotations

import asyncio

import pandas as pd

from tradingagents.collectors.base import BaseCollector, ValidationResult
from tradingagents.collectors.field_maps import AKSHARE_FIELD_MAPS, TABLE_SCHEMAS
from tradingagents.collectors.validators import BaseValidator


class FundamentalsIndCollector(BaseCollector):
    name = "stock_financial_analysis_indicator_em"
    display_name = "财务指标"
    description = "获取个股主要财务指标，包括PE/PB/ROE/EPS/营收增长率等，来源东方财富"
    fields = ["symbol", "date", "pe_ttm", "pb", "ps_ttm", "roe", "eps", "market_cap", "book_value_per_share", "dividend_yield", "revenue_yoy", "net_profit_yoy", "gross_margin", "net_margin"]
    category = "fundamental_data"
    target_table = "stock_fundamentals"
    params_schema = {
        "symbol": {"type": "string", "required": True, "description": "股票代码"},
    }

    async def collect(self, params: dict) -> pd.DataFrame:
        import akshare as ak

        def _fetch():
            return ak.stock_financial_analysis_indicator_em(
                symbol=params["symbol"]
            )

        return await asyncio.to_thread(_fetch)

    def map_fields(self, raw_df: pd.DataFrame) -> pd.DataFrame:
        field_map = AKSHARE_FIELD_MAPS.get(
            "stock_financial_analysis_indicator_em", {}
        )
        df = raw_df.rename(columns=field_map)
        schema = TABLE_SCHEMAS.get("stock_fundamentals", {})
        cols = [c for c in schema.keys() if c in df.columns]
        return df[cols]

    def validate(self, df: pd.DataFrame) -> ValidationResult:
        v = BaseValidator()
        return v.check_required_fields(df, ["symbol"])


# Register at import time
from tradingagents.collectors.registry import registry  # noqa: E402

registry.register(FundamentalsIndCollector)
