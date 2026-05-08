"""Field mapping definitions for the collector system.

Contains TABLE_SCHEMAS (standard column definitions per table) and
AKSHARE_FIELD_MAPS (Chinese-to-English column name mappings per AKShare function).
"""

from __future__ import annotations

# ---------------------------------------------------------------------------
# TABLE_SCHEMAS  –  standard column names & types for each data table
# Keys MUST match SQLAlchemy __tablename__ in db_models.py exactly.
# Columns MUST match the model columns exactly (no extras, no missing).
# ---------------------------------------------------------------------------

TABLE_SCHEMAS: dict[str, dict[str, str]] = {
    # 0. 股票列表
    "stock_list": {
        "symbol": "TEXT",
        "name": "TEXT",
        "market": "TEXT",
        "industry": "TEXT",
        "price": "REAL",
        "change_pct": "REAL",
    },
    # 1. 行情数据 (OHLCV)
    "stock_ohlcv": {
        "symbol": "TEXT",
        "date": "TEXT",
        "open": "REAL",
        "high": "REAL",
        "low": "REAL",
        "close": "REAL",
        "volume": "REAL",
        "amount": "REAL",
        "amplitude": "REAL",
        "change_pct": "REAL",
        "change": "REAL",
        "turnover_rate": "REAL",
    },
    # 2. 基本面 / 估值
    "stock_fundamentals": {
        "symbol": "TEXT",
        "date": "TEXT",
        "pe_ttm": "REAL",
        "pb": "REAL",
        "ps_ttm": "REAL",
        "roe": "REAL",
        "eps": "REAL",
        "market_cap": "REAL",
        "book_value_per_share": "REAL",
        "dividend_yield": "REAL",
        "revenue_yoy": "REAL",
        "net_profit_yoy": "REAL",
        "gross_margin": "REAL",
        "net_margin": "REAL",
    },
    # 3. 利润表 (income_statement)
    "stock_income_statement": {
        "symbol": "TEXT",
        "date": "TEXT",
        "revenue": "REAL",
        "net_profit": "REAL",
        "deducted_net_profit": "REAL",
        "gross_margin": "REAL",
        "net_margin": "REAL",
        "eps": "REAL",
    },
    # 4. 资产负债表
    "stock_balance_sheet": {
        "symbol": "TEXT",
        "date": "TEXT",
        "total_assets": "REAL",
        "total_liabilities": "REAL",
        "total_equity": "REAL",
        "current_assets": "REAL",
        "current_liabilities": "REAL",
        "goodwill": "REAL",
        "debt_ratio": "REAL",
        "current_ratio": "REAL",
    },
    # 5. 现金流量表
    "stock_cashflow": {
        "symbol": "TEXT",
        "date": "TEXT",
        "operating_cashflow": "REAL",
        "investing_cashflow": "REAL",
        "financing_cashflow": "REAL",
        "free_cashflow": "REAL",
    },
    # 7. 新闻数据
    "stock_news": {
        "symbol": "TEXT",
        "title": "TEXT",
        "content": "TEXT",
        "source": "TEXT",
        "publish_time": "TEXT",
        "url": "TEXT",
    },
    # 8. 内部人交易
    "stock_insider_transactions": {
        "symbol": "TEXT",
        "insider_name": "TEXT",
        "role": "TEXT",
        "transaction_type": "TEXT",
        "quantity": "REAL",
        "price": "REAL",
        "transaction_date": "TEXT",
        "holding_after": "REAL",
    },
    # 9. 龙虎榜
    "stock_lhb": {
        "symbol": "TEXT",
        "date": "TEXT",
        "reason": "TEXT",
        "net_buy_amount": "REAL",
        "buy_seats": "INTEGER",
        "sell_seats": "INTEGER",
    },
    # 10. 融资融券
    "stock_margin": {
        "market": "TEXT",
        "date": "TEXT",
        "margin_buy": "REAL",
        "margin_balance": "REAL",
        "short_sell": "REAL",
        "short_balance": "REAL",
    },
    # 11. 北向资金
    "stock_northbound": {
        "date": "TEXT",
        "net_buy": "REAL",
        "cumulative_net_buy": "REAL",
    },
    # 12. 大宗交易
    "stock_block_trade": {
        "symbol": "TEXT",
        "date": "TEXT",
        "price": "REAL",
        "close_price": "REAL",
        "premium_rate": "REAL",
        "volume": "REAL",
        "buyer": "TEXT",
        "seller": "TEXT",
    },
    # 13. 股权质押
    "stock_pledge": {
        "symbol": "TEXT",
        "pledge_ratio": "REAL",
        "pledge_shares": "REAL",
        "warning_line": "REAL",
        "close_line": "REAL",
    },
    # 14. 机构持仓
    "stock_institutional": {
        "symbol": "TEXT",
        "date": "TEXT",
        "fund_holding_ratio": "REAL",
        "institution_count": "INTEGER",
    },
    # 15. 行业板块
    "stock_sector": {
        "sector_code": "TEXT",
        "sector_name": "TEXT",
        "change_pct": "REAL",
        "leading_stock": "TEXT",
        "date": "TEXT",
    },
    # 16. 分红历史
    "stock_dividend": {
        "symbol": "TEXT",
        "year": "TEXT",
        "dividend_per_share": "REAL",
        "dividend_yield": "REAL",
        "ex_dividend_date": "TEXT",
    },
    # 17. 微博情绪
    "stock_weibo_sentiment": {
        "symbol": "TEXT",
        "date": "TEXT",
        "sentiment_score": "REAL",
        "mention_count": "INTEGER",
    },
}

# ---------------------------------------------------------------------------
# AKSHARE_FIELD_MAPS  –  Chinese column name → standard English name
# Target column names MUST match DB model columns exactly.
# ---------------------------------------------------------------------------

AKSHARE_FIELD_MAPS: dict[str, dict[str, str]] = {
    # ── 行情历史 ────────────────────────────────────────────────────
    "stock_zh_a_hist": {
        "日期": "date",
        "开盘": "open",
        "收盘": "close",
        "最高": "high",
        "最低": "low",
        "成交量": "volume",
        "成交额": "amount",
        "振幅": "amplitude",
        "涨跌幅": "change_pct",
        "涨跌额": "change",
        "换手率": "turnover_rate",
    },
    # ── 财务分析指标 ────────────────────────────────────────────────
    # NOTE: Actual AKShare API returns English column names (SECURITY_CODE, etc.)
    "stock_financial_analysis_indicator_em": {
        "SECURITY_CODE": "symbol",
        "REPORT_DATE": "date",
        "EPSJB": "eps",
        "ROEJQ": "roe",
        "BPS": "book_value_per_share",
        "TOTALOPERATEREVETZ": "revenue_yoy",
        "PARENTNETPROFITTZ": "net_profit_yoy",
        "XSMLL": "gross_margin",
        "XSJLL": "net_margin",
    },
    # ── 资产负债表 ─────────────────────────────────────────────────
    # NOTE: Actual AKShare API returns English column names
    "stock_balance_sheet_by_report_em": {
        "SECURITY_CODE": "symbol",
        "REPORT_DATE": "date",
        "TOTAL_ASSETS": "total_assets",
        "TOTAL_LIABILITIES": "total_liabilities",
        "TOTAL_EQUITY": "total_equity",
        "TOTAL_CURRENT_ASSETS": "current_assets",
        "TOTAL_CURRENT_LIAB": "current_liabilities",
        "GOODWILL": "goodwill",
    },
    # ── 现金流量表 ─────────────────────────────────────────────────
    # NOTE: Actual AKShare API returns English column names
    "stock_cash_flow_sheet_by_report_em": {
        "SECURITY_CODE": "symbol",
        "REPORT_DATE": "date",
        "NETCASH_OPERATE": "operating_cashflow",
        "NETCASH_INVEST": "investing_cashflow",
        "NETCASH_FINANCE": "financing_cashflow",
    },
    # ── 利润表 ─────────────────────────────────────────────────────
    # NOTE: Actual AKShare API returns English column names
    "stock_profit_sheet_by_report_em": {
        "SECURITY_CODE": "symbol",
        "REPORT_DATE": "date",
        "TOTAL_OPERATE_INCOME": "revenue",
        "PARENT_NETPROFIT": "net_profit",
        "DEDUCT_PARENT_NETPROFIT": "deducted_net_profit",
        "BASIC_EPS": "eps",
    },
    # ── 新闻 ───────────────────────────────────────────────────────
    "stock_news_em": {
        "关键词": "symbol",
        "新闻标题": "title",
        "新闻内容": "content",
        "文章来源": "source",
        "发布时间": "publish_time",
        "新闻链接": "url",
    },
    # ── 董监高持股变动 ─────────────────────────────────────────────
    # NOTE: This API takes NO arguments; returns all data. Collector must
    # filter by symbol after fetching. Actual columns are Chinese.
    "stock_hold_management_detail_em": {
        "代码": "symbol",
        "董监高人员姓名": "insider_name",
        "职务": "role",
        "变动股数": "quantity",
        "成交均价": "price",
        "日期": "transaction_date",
        "结束后持有": "holding_after",
        "变动原因": "transaction_type",
    },
    # ── 龙虎榜 ─────────────────────────────────────────────────────
    "stock_lhb_detail_em": {
        "代码": "symbol",
        "上榜日": "date",
        "上榜原因": "reason",
        "龙虎榜净买额": "net_buy_amount",
    },
    # ── 融资融券（沪市） ───────────────────────────────────────────
    "stock_margin_sse": {
        "信用交易日期": "date",
        "融资买入额": "margin_buy",
        "融资余额": "margin_balance",
        "融券卖出量": "short_sell",
        "融券余量金额": "short_balance",
    },
    # ── 融资融券（深市） ───────────────────────────────────────────
    # NOTE: This API may return "Length mismatch" error. Skip if so.
    "stock_margin_szse": {
        "日期": "date",
        "融资买入额": "margin_buy",
        "融资余额": "margin_balance",
        "融券卖出量": "short_sell",
        "融券余量金额": "short_balance",
    },
    # ── 北向资金 ───────────────────────────────────────────────────
    "stock_hsgt_hist_em": {
        "日期": "date",
        "当日成交净买额": "net_buy",
        "历史累计净买额": "cumulative_net_buy",
    },
    # ── 大宗交易 ───────────────────────────────────────────────────
    "stock_dzjy_mrmx": {
        "证券代码": "symbol",
        "交易日期": "date",
        "成交价": "price",
        "收盘价": "close_price",
        "折溢率": "premium_rate",
        "成交量": "volume",
        "买方营业部": "buyer",
        "卖方营业部": "seller",
    },
    # ── 股权质押 ───────────────────────────────────────────────────
    "stock_gpzy_pledge_ratio_em": {
        "股票代码": "symbol",
        "质押比例": "pledge_ratio",
        "质押股数": "pledge_shares",
    },
    # ── 机构持仓 ───────────────────────────────────────────────────
    # NOTE: date is NOT in API output. Collector must inject it from params.
    "stock_institute_hold": {
        "证券代码": "symbol",
        "持股比例": "fund_holding_ratio",
        "机构数": "institution_count",
    },
    # ── 行业板块 ───────────────────────────────────────────────────
    "stock_board_industry_name_em": {
        "板块代码": "sector_code",
        "板块名称": "sector_name",
        "涨跌幅": "change_pct",
        "领涨股票": "leading_stock",
    },
    # ── 分红 ───────────────────────────────────────────────────────
    "stock_fhps_em": {
        "代码": "symbol",
        "预案公告日": "year",
        "现金分红-现金分红比例": "dividend_per_share",
        "现金分红-股息率": "dividend_yield",
        "除权除息日": "ex_dividend_date",
    },
    # ── 微博情绪 ───────────────────────────────────────────────────
    # NOTE: date and mention_count are NOT in API output.
    # Collector must inject date from params.
    "stock_js_weibo_report": {
        "name": "symbol",
        "rate": "sentiment_score",
    },
}
