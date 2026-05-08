"""StockOHLCVCollector -- A股日线行情 (stock_zh_a_hist)."""

from __future__ import annotations

import asyncio

import pandas as pd

from tradingagents.collectors.base import BaseCollector, ValidationResult
from tradingagents.collectors.field_maps import AKSHARE_FIELD_MAPS, TABLE_SCHEMAS
from tradingagents.collectors.validators import BaseValidator


class StockOHLCVCollector(BaseCollector):
    name = "stock_zh_a_hist"
    display_name = "A股日线行情"
    rate_limit = 0.3  # 东财API稳定，可以适当加快
    description = "获取A股日线OHLCV行情数据，支持前复权/后复权，来源东方财富"
    fields = ["date", "open", "high", "low", "close", "volume", "amount", "amplitude", "change_pct", "change", "turnover_rate"]
    category = "core_stock_apis"
    target_table = "stock_ohlcv"
    params_schema = {
        "symbol": {"type": "string", "required": True, "description": "股票代码"},
        "start_date": {"type": "string", "description": "开始日期YYYYMMDD"},
        "end_date": {"type": "string", "description": "结束日期YYYYMMDD"},
        "adjust": {"type": "string", "default": "qfq", "enum": ["", "qfq", "hfq"]},
    }

    async def collect(self, params: dict) -> pd.DataFrame:
        import akshare as ak

        def _fetch():
            return ak.stock_zh_a_hist(
                symbol=params["symbol"],
                period="daily",
                start_date=params.get("start_date", "20200101"),
                end_date=params.get(
                    "end_date", pd.Timestamp.now().strftime("%Y%m%d")
                ),
                adjust=params.get("adjust", "qfq"),
            )

        return await asyncio.to_thread(_fetch)

    def map_fields(self, raw_df: pd.DataFrame) -> pd.DataFrame:
        field_map = AKSHARE_FIELD_MAPS.get("stock_zh_a_hist", {})
        df = raw_df.rename(columns=field_map)
        # stock_zh_a_hist does not return a symbol column — inject from params
        if "symbol" not in df.columns:
            df["symbol"] = getattr(self, "_current_params", {}).get("symbol", "")
        schema = TABLE_SCHEMAS.get("stock_ohlcv", {})
        cols = [c for c in schema.keys() if c in df.columns]
        return df[cols]

    def validate(self, df: pd.DataFrame) -> ValidationResult:
        v = BaseValidator()
        result = v.check_required_fields(df, ["symbol", "date", "close"])
        if "volume" in df.columns:
            result.merge(v.check_no_negatives(df, ["volume"]))
        if all(c in df.columns for c in ["open", "high", "low", "close"]):
            result.merge(v.check_ohlc_logic(df))
        return result


# Register at import time
from tradingagents.collectors.registry import registry  # noqa: E402

registry.register(StockOHLCVCollector)
