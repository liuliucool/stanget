"""Field mapping definitions for the collector system.

Contains TABLE_SCHEMAS (standard column definitions per table) and
AKSHARE_FIELD_MAPS (Chinese-to-English column name mappings per AKShare function).
"""

from __future__ import annotations

# ---------------------------------------------------------------------------
# TABLE_SCHEMAS  –  standard column names & types for each data table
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
        "pcf_ttm": "REAL",
        "roe": "REAL",
        "eps": "REAL",
        "market_cap": "REAL",
        "float_market_cap": "REAL",
        "book_value_per_share": "REAL",
        "dividend_yield": "REAL",
        "revenue_yoy": "REAL",
        "net_profit_yoy": "REAL",
        "gross_margin": "REAL",
        "net_margin": "REAL",
        "deducted_net_profit": "REAL",
    },
    # 3. 利润表
    "stock_profit_sheet": {
        "symbol": "TEXT",
        "report_date": "TEXT",
        "revenue": "REAL",
        "revenue_yoy": "REAL",
        "net_profit": "REAL",
        "net_profit_yoy": "REAL",
        "deducted_net_profit": "REAL",
        "gross_margin": "REAL",
        "net_margin": "REAL",
        "roe": "REAL",
        "eps": "REAL",
    },
    # 4. 资产负债表
    "stock_balance_sheet": {
        "symbol": "TEXT",
        "report_date": "TEXT",
        "total_assets": "REAL",
        "total_liabilities": "REAL",
        "total_equity": "REAL",
        "debt_ratio": "REAL",
        "current_ratio": "REAL",
        "goodwill": "REAL",
    },
    # 5. 现金流量表
    "stock_cash_flow": {
        "symbol": "TEXT",
        "report_date": "TEXT",
        "operating_cashflow": "REAL",
        "investing_cashflow": "REAL",
        "financing_cashflow": "REAL",
        "free_cashflow": "REAL",
    },
    # 6. 公司概况
    "stock_company_profile": {
        "symbol": "TEXT",
        "stock_name": "TEXT",
        "market": "TEXT",
        "industry": "TEXT",
        "total_shares": "REAL",
        "float_shares": "REAL",
        "market_cap": "REAL",
        "float_market_cap": "REAL",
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
    "stock_insider_trades": {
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
        "trade_date": "TEXT",
        "reason": "TEXT",
        "buy_seats": "TEXT",
        "sell_seats": "TEXT",
        "net_buy_amount": "REAL",
        "close": "REAL",
        "change_pct": "REAL",
        "turnover_rate": "REAL",
    },
    # 10. 融资融券
    "stock_margin": {
        "symbol": "TEXT",
        "trade_date": "TEXT",
        "margin_buy": "REAL",
        "margin_balance": "REAL",
        "short_sell": "REAL",
        "short_balance": "REAL",
    },
    # 11. 北向资金
    "stock_northbound": {
        "trade_date": "TEXT",
        "net_buy": "REAL",
        "cumulative_net_buy": "REAL",
        "buy_amount": "REAL",
        "sell_amount": "REAL",
    },
    # 12. 大宗交易
    "stock_block_trades": {
        "symbol": "TEXT",
        "trade_date": "TEXT",
        "price": "REAL",
        "close_price": "REAL",
        "premium_rate": "REAL",
        "volume": "REAL",
        "turnover": "REAL",
        "buyer": "TEXT",
        "seller": "TEXT",
    },
    # 13. 股权质押
    "stock_pledge": {
        "symbol": "TEXT",
        "trade_date": "TEXT",
        "pledge_ratio": "REAL",
        "pledged_shares": "REAL",
        "pledgor": "TEXT",
        "holding_shares": "REAL",
    },
    # 14. 机构持仓
    "stock_institutional_holdings": {
        "symbol": "TEXT",
        "report_date": "TEXT",
        "fund_holding_ratio": "REAL",
        "qfii_holding_ratio": "REAL",
        "social_security_holding": "REAL",
        "institution_count": "INTEGER",
    },
    # 15. 行业板块
    "stock_industry": {
        "sector_code": "TEXT",
        "sector_name": "TEXT",
        "sector_change_pct": "REAL",
        "sector_rank": "INTEGER",
        "leading_stock": "TEXT",
    },
    # 16. 分红历史
    "stock_dividend": {
        "symbol": "TEXT",
        "report_date": "TEXT",
        "dividend_per_share": "REAL",
        "dividend_yield": "REAL",
        "payout_ratio": "REAL",
        "ex_dividend_date": "TEXT",
    },
    # 17. 微博情绪
    "stock_weibo_sentiment": {
        "symbol": "TEXT",
        "date": "TEXT",
        "hot_rank": "INTEGER",
        "hot_value": "REAL",
        "sentiment_score": "REAL",
    },
    # 18. 大盘指数
    "stock_index": {
        "index_code": "TEXT",
        "date": "TEXT",
        "open": "REAL",
        "high": "REAL",
        "low": "REAL",
        "close": "REAL",
        "volume": "REAL",
        "amount": "REAL",
        "change_pct": "REAL",
    },
}

# ---------------------------------------------------------------------------
# AKSHARE_FIELD_MAPS  –  Chinese column name → standard English name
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
    "stock_financial_analysis_indicator_em": {
        "摊薄每股收益(元)": "eps",
        "加权净资产收益率(%)": "roe",
        "每股净资产_调整后(元)": "book_value_per_share",
        "营业总收入(元)": "revenue",
        "净利润(元)": "net_profit",
        "营业总收入同比增长(%)": "revenue_yoy",
        "净利润同比增长(%)": "net_profit_yoy",
        "毛利率(%)": "gross_margin",
        "净利率(%)": "net_margin",
        "资产负债率(%)": "debt_ratio",
        "每股经营现金流量(元)": "operating_cashflow_per_share",
        "扣非净利润(元)": "deducted_net_profit",
        "报告日期": "report_date",
        "股票代码": "symbol",
    },
    # ── 资产负债表 ─────────────────────────────────────────────────
    "stock_balance_sheet_by_report_em": {
        "股票代码": "symbol",
        "报告日期": "report_date",
        "资产总计(元)": "total_assets",
        "负债合计(元)": "total_liabilities",
        "所有者权益(或股东权益)合计(元)": "total_equity",
        "商誉(元)": "goodwill",
        "流动负债合计(元)": "current_liabilities",
        "流动资产合计(元)": "current_assets",
    },
    # ── 现金流量表 ─────────────────────────────────────────────────
    "stock_cash_flow_sheet_by_report_em": {
        "股票代码": "symbol",
        "报告日期": "report_date",
        "经营活动产生的现金流量净额(元)": "operating_cashflow",
        "投资活动产生的现金流量净额(元)": "investing_cashflow",
        "筹资活动产生的现金流量净额(元)": "financing_cashflow",
    },
    # ── 利润表 ─────────────────────────────────────────────────────
    "stock_profit_sheet_by_report_em": {
        "股票代码": "symbol",
        "报告日期": "report_date",
        "营业总收入(元)": "revenue",
        "营业总成本(元)": "total_cost",
        "净利润(元)": "net_profit",
        "扣非净利润(元)": "deducted_net_profit",
        "毛利润(元)": "gross_profit",
    },
    # ── 新闻 ───────────────────────────────────────────────────────
    "stock_news_em": {
        "代码": "symbol",
        "新闻标题": "title",
        "新闻内容": "content",
        "文章来源": "source",
        "发布时间": "publish_time",
        "新闻链接": "url",
    },
    # ── 董监高持股变动 ─────────────────────────────────────────────
    "stock_hold_management_detail_em": {
        "股票代码": "symbol",
        "股东名称": "insider_name",
        "职务": "role",
        "变动股数(股)": "quantity",
        "成交均价(元)": "price",
        "变动日期": "transaction_date",
        "变动后持股数(股)": "holding_after",
        "增减": "transaction_type",
    },
    # ── 龙虎榜 ─────────────────────────────────────────────────────
    "stock_lhb_detail_em": {
        "代码": "symbol",
        "上榜日期": "trade_date",
        "解读": "reason",
        "买入额(元)": "buy_amount",
        "卖出额(元)": "sell_amount",
        "净额(元)": "net_buy_amount",
        "收盘价": "close",
        "涨跌幅": "change_pct",
        "换手率": "turnover_rate",
    },
    # ── 融资融券（沪市） ───────────────────────────────────────────
    "stock_margin_sse": {
        "信用交易日期": "trade_date",
        "融资买入额(元)": "margin_buy",
        "融资余额(元)": "margin_balance",
        "融券卖出量(股)": "short_sell",
        "融券余额(元)": "short_balance",
    },
    # ── 融资融券（深市） ───────────────────────────────────────────
    "stock_margin_szse": {
        "日期": "trade_date",
        "融资买入额(元)": "margin_buy",
        "融资余额(元)": "margin_balance",
        "融券卖出量(股)": "short_sell",
        "融券余额(元)": "short_balance",
    },
    # ── 北向资金 ───────────────────────────────────────────────────
    "stock_hsgt_hist_em": {
        "日期": "trade_date",
        "当日净买入(亿)": "net_buy",
        "历史累计净买入(亿)": "cumulative_net_buy",
        "当日买入成交额(亿)": "buy_amount",
        "当日卖出成交额(亿)": "sell_amount",
    },
    # ── 大宗交易 ───────────────────────────────────────────────────
    "stock_dzjy_mrmx": {
        "证券代码": "symbol",
        "交易日期": "trade_date",
        "成交价(元)": "price",
        "收盘价(元)": "close_price",
        "折溢率(%)": "premium_rate",
        "成交量(万股)": "volume",
        "成交额(万元)": "turnover",
        "买方营业部": "buyer",
        "卖方营业部": "seller",
    },
    # ── 股权质押 ───────────────────────────────────────────────────
    "stock_gpzy_pledge_ratio_em": {
        "股票代码": "symbol",
        "日期": "trade_date",
        "质押比例(%)": "pledge_ratio",
        "质押股数(万股)": "pledged_shares",
        "无限售股质押数(万股)": "unrestricted_pledged",
        "限售股质押数(万股)": "restricted_pledged",
    },
    # ── 机构持仓 ───────────────────────────────────────────────────
    "stock_institute_hold": {
        "股票代码": "symbol",
        "截止日期": "report_date",
        "基金持股比例(%)": "fund_holding_ratio",
        "QFII持股比例(%)": "qfii_holding_ratio",
        "社保持股比例(%)": "social_security_holding",
        "机构数量": "institution_count",
    },
    # ── 行业板块 ───────────────────────────────────────────────────
    "stock_board_industry_name_em": {
        "板块代码": "sector_code",
        "板块名称": "sector_name",
        "涨跌幅": "sector_change_pct",
        "排名": "sector_rank",
        "领涨股票": "leading_stock",
    },
    # ── 分红 ───────────────────────────────────────────────────────
    "stock_fhps_em": {
        "股票代码": "symbol",
        "报告日期": "report_date",
        "每股收益(元)": "eps",
        "每股派息(税前)(元)": "dividend_per_share",
        "股息率(%)": "dividend_yield",
        "除权除息日": "ex_dividend_date",
    },
    # ── 微博情绪 ───────────────────────────────────────────────────
    "stock_js_weibo_report": {
        "股票代码": "symbol",
        "日期": "date",
        "热搜排名": "hot_rank",
        "热度值": "hot_value",
        "情绪指数": "sentiment_score",
    },
}
