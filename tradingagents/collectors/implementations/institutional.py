"""机构持仓数据采集器."""

from __future__ import annotations

import asyncio

import pandas as pd

from tradingagents.collectors.base import BaseCollector, ValidationResult
from tradingagents.collectors.field_maps import AKSHARE_FIELD_MAPS, TABLE_SCHEMAS
from tradingagents.collectors.registry import registry
from tradingagents.collectors.validators import BaseValidator


class InstitutionalCollector(BaseCollector):
    """Collects institutional holding data from AKShare."""

    name = "stock_institute_hold"
    display_name = "机构持仓"
    description = "获取机构持仓数据，包括基金/QFII/社保持股比例及机构数量，来源东方财富"
    fields = ["symbol", "date", "fund_holding_ratio", "institution_count"]
    category = "a_share_special"
    target_table = "stock_institutional"
    params_schema = {
        "symbol": {
            "type": "string",
            "required": True,
            "description": "报告期代码如20241=2024一季报",
        },
    }

    async def collect(self, params: dict) -> pd.DataFrame:
        import akshare as ak

        period_code = params["symbol"]  # e.g. "20241" = 2024 Q1

        def _fetch():
            return ak.stock_institute_hold(symbol=period_code)

        df = await asyncio.to_thread(_fetch)
        # API does not return a date column; inject from params.
        # Period codes: 1=Q1(03-31), 2=Q2(06-30), 3=Q3(09-30), 4=Q4(12-31)
        if df is not None and not df.empty:
            df["date"] = self._period_code_to_date(period_code)
        return df

    @staticmethod
    def _period_code_to_date(code: str) -> str:
        """Convert period code like '20241' to report date like '2024-03-31'."""
        code = str(code)
        year = code[:4]
        quarter = code[4] if len(code) > 4 else "1"
        q_map = {"1": "03-31", "2": "06-30", "3": "09-30", "4": "12-31"}
        return f"{year}-{q_map.get(quarter, '03-31')}"

    def map_fields(self, raw_df: pd.DataFrame) -> pd.DataFrame:
        field_map = AKSHARE_FIELD_MAPS.get("stock_institute_hold", {})
        df = raw_df.rename(columns=field_map)
        schema = TABLE_SCHEMAS.get("stock_institutional", {})
        cols = [c for c in schema if c in df.columns]
        return df[cols]

    def validate(self, df: pd.DataFrame) -> ValidationResult:
        v = BaseValidator()
        return v.check_required_fields(df, ["symbol", "date"])


registry.register(InstitutionalCollector)
