"""StockListCollector -- A股股票列表 (stock_info_a_code_name).

Uses ak.stock_info_a_code_name() which returns all A-share codes and names.
Always does full replacement (not incremental) to handle delisted stocks.
"""

from __future__ import annotations

import asyncio

import pandas as pd

from tradingagents.collectors.base import BaseCollector, ValidationResult
from tradingagents.collectors.validators import BaseValidator


class StockListCollector(BaseCollector):
    name = "stock_info_a_code_name"
    display_name = "A股股票列表"
    description = "获取全市场A股代码和名称，全量更新（退市股票会被移除）"
    fields = ["symbol", "name", "market"]
    category = "core_stock_apis"
    target_table = "stock_list"
    params_schema = {}  # No parameters needed

    async def collect(self, params: dict) -> pd.DataFrame:
        import akshare as ak

        def _fetch():
            return ak.stock_info_a_code_name()

        return await asyncio.to_thread(_fetch)

    def map_fields(self, raw_df: pd.DataFrame) -> pd.DataFrame:
        df = raw_df.rename(columns={"code": "symbol", "name": "name"})

        # Classify market by symbol prefix
        def classify_market(symbol):
            if symbol.startswith("6"):
                return "主板"  # 上交所主板
            elif symbol.startswith("0"):
                return "主板"  # 深交所主板
            elif symbol.startswith("3"):
                return "创业板"
            elif symbol.startswith("8") or symbol.startswith("4"):
                return "北交所"
            return "未知"

        df["market"] = df["symbol"].apply(classify_market)
        return df[["symbol", "name", "market"]]

    def validate(self, df: pd.DataFrame) -> ValidationResult:
        v = BaseValidator()
        return v.check_required_fields(df, ["symbol", "name"])

    async def collect_incremental(self, params, last_sync):
        """Always do full replacement — ignore last_sync.

        This ensures delisted stocks are removed.
        """
        return await self.collect(params)


# Register at import time
from tradingagents.collectors.registry import registry  # noqa: E402

registry.register(StockListCollector)
