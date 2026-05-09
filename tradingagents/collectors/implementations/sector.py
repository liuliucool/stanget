"""行业板块数据采集器."""

from __future__ import annotations

import asyncio
from datetime import datetime

import pandas as pd

from tradingagents.collectors.base import BaseCollector, ValidationResult
from tradingagents.collectors.field_maps import AKSHARE_FIELD_MAPS, TABLE_SCHEMAS
from tradingagents.collectors.registry import registry
from tradingagents.collectors.validators import BaseValidator


class SectorCollector(BaseCollector):
    """Collects industry sector (行业板块) data from AKShare."""

    name = "stock_board_industry_name_em"
    display_name = "行业板块"
    description = "获取行业板块数据，包括板块涨跌幅/排名/领涨股票等，来源东方财富"
    fields = ["sector_code", "sector_name", "change_pct", "leading_stock", "date"]
    category = "a_share_special"
    target_table = "stock_sector"
    params_schema: dict = {}

    async def collect(self, params: dict) -> pd.DataFrame:
        import akshare as ak

        def _fetch():
            return ak.stock_board_industry_name_em()

        return await asyncio.to_thread(_fetch)

    def map_fields(self, raw_df: pd.DataFrame) -> pd.DataFrame:
        field_map = AKSHARE_FIELD_MAPS.get("stock_board_industry_name_em", {})
        df = raw_df.rename(columns=field_map)
        # Inject date -- the API returns a snapshot for today
        if "date" not in df.columns:
            df["date"] = datetime.now().strftime("%Y-%m-%d")
        schema = TABLE_SCHEMAS.get("stock_sector", {})
        cols = [c for c in schema if c in df.columns]
        return df[cols]

    def validate(self, df: pd.DataFrame) -> ValidationResult:
        v = BaseValidator()
        return v.check_required_fields(df, ["sector_code", "sector_name"])


registry.register(SectorCollector)
