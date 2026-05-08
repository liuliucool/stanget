"""SQLAlchemy models for the data collection system.

18 tables total: 2 metadata tables (collector_registry, collection_log)
+ 16 data tables (stock_* + stock_list).

Uses a separate DeclarativeBase from the web backend's Base.
"""

from datetime import datetime

from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Integer, Text, UniqueConstraint, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


# ---------------------------------------------------------------------------
# Separate Base for data collection tables
# ---------------------------------------------------------------------------

class DataCollectionBase(DeclarativeBase):
    pass


# ===========================================================================
# Metadata tables
# ===========================================================================

class CollectorRegistry(DataCollectionBase):
    """Registry of available data collectors."""

    __tablename__ = "collector_registry"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    display_name: Mapped[str] = mapped_column(Text, nullable=False)
    category: Mapped[str] = mapped_column(Text, nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    fields: Mapped[dict | None] = mapped_column(JSON)  # list of field names
    params_schema: Mapped[dict] = mapped_column(JSON, nullable=False)
    default_params: Mapped[dict] = mapped_column(JSON, nullable=False)
    target_table: Mapped[str] = mapped_column(Text, nullable=False)
    akshare_func: Mapped[str] = mapped_column(Text, nullable=False)
    is_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())

    # Relationship to collection logs
    logs: Mapped[list["CollectionLog"]] = relationship(back_populates="collector")


class CollectionLog(DataCollectionBase):
    """Log of each data collection run."""

    __tablename__ = "collection_log"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    collector_id: Mapped[int] = mapped_column(Integer, ForeignKey("collector_registry.id"))
    status: Mapped[str] = mapped_column(Text, nullable=False)  # running/success/failed/partial
    params: Mapped[dict | None] = mapped_column(JSON)
    records_count: Mapped[int] = mapped_column(Integer, default=0)
    error_message: Mapped[str | None] = mapped_column(Text)
    started_at: Mapped[datetime | None] = mapped_column(DateTime)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime)
    duration_ms: Mapped[int | None] = mapped_column(Integer)

    collector: Mapped["CollectorRegistry"] = relationship(back_populates="logs")


# ===========================================================================
# Data tables – all share `collected_at` default
# ===========================================================================

class StockOHLCV(DataCollectionBase):
    __tablename__ = "stock_ohlcv"
    __table_args__ = (UniqueConstraint("symbol", "date"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    symbol: Mapped[str] = mapped_column(Text, nullable=False)
    date: Mapped[str] = mapped_column(Text, nullable=False)
    open: Mapped[float | None] = mapped_column(Float)
    high: Mapped[float | None] = mapped_column(Float)
    low: Mapped[float | None] = mapped_column(Float)
    close: Mapped[float | None] = mapped_column(Float)
    volume: Mapped[float | None] = mapped_column(Float)
    amount: Mapped[float | None] = mapped_column(Float)
    amplitude: Mapped[float | None] = mapped_column(Float)
    change_pct: Mapped[float | None] = mapped_column(Float)
    change: Mapped[float | None] = mapped_column(Float)
    turnover_rate: Mapped[float | None] = mapped_column(Float)
    collected_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())


class StockFundamentals(DataCollectionBase):
    __tablename__ = "stock_fundamentals"
    __table_args__ = (UniqueConstraint("symbol", "date"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    symbol: Mapped[str] = mapped_column(Text, nullable=False)
    date: Mapped[str] = mapped_column(Text, nullable=False)
    pe_ttm: Mapped[float | None] = mapped_column(Float)
    pb: Mapped[float | None] = mapped_column(Float)
    ps_ttm: Mapped[float | None] = mapped_column(Float)
    roe: Mapped[float | None] = mapped_column(Float)
    eps: Mapped[float | None] = mapped_column(Float)
    market_cap: Mapped[float | None] = mapped_column(Float)
    book_value_per_share: Mapped[float | None] = mapped_column(Float)
    dividend_yield: Mapped[float | None] = mapped_column(Float)
    revenue_yoy: Mapped[float | None] = mapped_column(Float)
    net_profit_yoy: Mapped[float | None] = mapped_column(Float)
    gross_margin: Mapped[float | None] = mapped_column(Float)
    net_margin: Mapped[float | None] = mapped_column(Float)
    collected_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())


class StockBalanceSheet(DataCollectionBase):
    __tablename__ = "stock_balance_sheet"
    __table_args__ = (UniqueConstraint("symbol", "date"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    symbol: Mapped[str] = mapped_column(Text, nullable=False)
    date: Mapped[str] = mapped_column(Text, nullable=False)
    total_assets: Mapped[float | None] = mapped_column(Float)
    total_liabilities: Mapped[float | None] = mapped_column(Float)
    total_equity: Mapped[float | None] = mapped_column(Float)
    current_assets: Mapped[float | None] = mapped_column(Float)
    current_liabilities: Mapped[float | None] = mapped_column(Float)
    goodwill: Mapped[float | None] = mapped_column(Float)
    debt_ratio: Mapped[float | None] = mapped_column(Float)
    current_ratio: Mapped[float | None] = mapped_column(Float)
    collected_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())


class StockCashflow(DataCollectionBase):
    __tablename__ = "stock_cashflow"
    __table_args__ = (UniqueConstraint("symbol", "date"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    symbol: Mapped[str] = mapped_column(Text, nullable=False)
    date: Mapped[str] = mapped_column(Text, nullable=False)
    operating_cashflow: Mapped[float | None] = mapped_column(Float)
    investing_cashflow: Mapped[float | None] = mapped_column(Float)
    financing_cashflow: Mapped[float | None] = mapped_column(Float)
    free_cashflow: Mapped[float | None] = mapped_column(Float)
    collected_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())


class StockIncomeStatement(DataCollectionBase):
    __tablename__ = "stock_income_statement"
    __table_args__ = (UniqueConstraint("symbol", "date"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    symbol: Mapped[str] = mapped_column(Text, nullable=False)
    date: Mapped[str] = mapped_column(Text, nullable=False)
    revenue: Mapped[float | None] = mapped_column(Float)
    net_profit: Mapped[float | None] = mapped_column(Float)
    deducted_net_profit: Mapped[float | None] = mapped_column(Float)
    gross_margin: Mapped[float | None] = mapped_column(Float)
    net_margin: Mapped[float | None] = mapped_column(Float)
    eps: Mapped[float | None] = mapped_column(Float)
    collected_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())


class StockNews(DataCollectionBase):
    __tablename__ = "stock_news"
    __table_args__ = (UniqueConstraint("symbol", "title", "publish_time"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    symbol: Mapped[str | None] = mapped_column(Text)  # nullable per spec
    title: Mapped[str] = mapped_column(Text, nullable=False)
    content: Mapped[str | None] = mapped_column(Text)
    source: Mapped[str | None] = mapped_column(Text)
    publish_time: Mapped[str] = mapped_column(Text, nullable=False)
    url: Mapped[str | None] = mapped_column(Text)
    collected_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())


class StockInsiderTransactions(DataCollectionBase):
    __tablename__ = "stock_insider_transactions"
    __table_args__ = (UniqueConstraint("symbol", "insider_name", "transaction_date"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    symbol: Mapped[str] = mapped_column(Text, nullable=False)
    insider_name: Mapped[str] = mapped_column(Text, nullable=False)
    role: Mapped[str | None] = mapped_column(Text)
    transaction_type: Mapped[str | None] = mapped_column(Text)
    quantity: Mapped[float | None] = mapped_column(Float)
    price: Mapped[float | None] = mapped_column(Float)
    transaction_date: Mapped[str] = mapped_column(Text, nullable=False)
    holding_after: Mapped[float | None] = mapped_column(Float)
    collected_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())


class StockLhb(DataCollectionBase):
    __tablename__ = "stock_lhb"
    __table_args__ = (UniqueConstraint("symbol", "date"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    symbol: Mapped[str] = mapped_column(Text, nullable=False)
    date: Mapped[str] = mapped_column(Text, nullable=False)
    reason: Mapped[str | None] = mapped_column(Text)
    net_buy_amount: Mapped[float | None] = mapped_column(Float)
    buy_seats: Mapped[int | None] = mapped_column(Integer)
    sell_seats: Mapped[int | None] = mapped_column(Integer)
    collected_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())


class StockMargin(DataCollectionBase):
    __tablename__ = "stock_margin"
    __table_args__ = (UniqueConstraint("market", "date"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    market: Mapped[str] = mapped_column(Text, nullable=False)  # "SSE"/"SZSE"
    date: Mapped[str] = mapped_column(Text, nullable=False)
    margin_buy: Mapped[float | None] = mapped_column(Float)
    margin_balance: Mapped[float | None] = mapped_column(Float)
    short_sell: Mapped[float | None] = mapped_column(Float)
    short_balance: Mapped[float | None] = mapped_column(Float)
    collected_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())


class StockNorthbound(DataCollectionBase):
    __tablename__ = "stock_northbound"
    __table_args__ = (UniqueConstraint("date"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    date: Mapped[str] = mapped_column(Text, nullable=False)
    net_buy: Mapped[float | None] = mapped_column(Float)
    cumulative_net_buy: Mapped[float | None] = mapped_column(Float)
    collected_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())


class StockBlockTrade(DataCollectionBase):
    __tablename__ = "stock_block_trade"
    __table_args__ = (UniqueConstraint("symbol", "date"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    symbol: Mapped[str] = mapped_column(Text, nullable=False)
    date: Mapped[str] = mapped_column(Text, nullable=False)
    price: Mapped[float | None] = mapped_column(Float)
    close_price: Mapped[float | None] = mapped_column(Float)
    premium_rate: Mapped[float | None] = mapped_column(Float)
    volume: Mapped[float | None] = mapped_column(Float)
    buyer: Mapped[str | None] = mapped_column(Text)
    seller: Mapped[str | None] = mapped_column(Text)
    collected_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())


class StockPledge(DataCollectionBase):
    __tablename__ = "stock_pledge"
    __table_args__ = (UniqueConstraint("symbol"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    symbol: Mapped[str] = mapped_column(Text, nullable=False)
    pledge_ratio: Mapped[float | None] = mapped_column(Float)
    pledge_shares: Mapped[float | None] = mapped_column(Float)
    warning_line: Mapped[float | None] = mapped_column(Float)
    close_line: Mapped[float | None] = mapped_column(Float)
    collected_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())


class StockInstitutional(DataCollectionBase):
    __tablename__ = "stock_institutional"
    __table_args__ = (UniqueConstraint("symbol", "date"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    symbol: Mapped[str] = mapped_column(Text, nullable=False)
    date: Mapped[str] = mapped_column(Text, nullable=False)
    fund_holding_ratio: Mapped[float | None] = mapped_column(Float)
    institution_count: Mapped[int | None] = mapped_column(Integer)
    collected_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())


class StockSector(DataCollectionBase):
    __tablename__ = "stock_sector"
    __table_args__ = (UniqueConstraint("sector_code", "date"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    sector_code: Mapped[str] = mapped_column(Text, nullable=False)
    sector_name: Mapped[str | None] = mapped_column(Text)
    change_pct: Mapped[float | None] = mapped_column(Float)
    leading_stock: Mapped[str | None] = mapped_column(Text)
    date: Mapped[str] = mapped_column(Text, nullable=False)
    collected_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())


class StockDividend(DataCollectionBase):
    __tablename__ = "stock_dividend"
    __table_args__ = (UniqueConstraint("symbol", "year"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    symbol: Mapped[str] = mapped_column(Text, nullable=False)
    year: Mapped[str] = mapped_column(Text, nullable=False)
    dividend_per_share: Mapped[float | None] = mapped_column(Float)
    dividend_yield: Mapped[float | None] = mapped_column(Float)
    ex_dividend_date: Mapped[str | None] = mapped_column(Text)
    collected_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())


class StockList(DataCollectionBase):
    __tablename__ = "stock_list"
    __table_args__ = (UniqueConstraint("symbol"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    symbol: Mapped[str] = mapped_column(Text, nullable=False)  # 如 "600519"
    name: Mapped[str | None] = mapped_column(Text)  # 如 "贵州茅台"
    market: Mapped[str | None] = mapped_column(Text)  # 如 "主板"/"创业板"/"科创板"
    industry: Mapped[str | None] = mapped_column(Text)  # 如 "白酒"
    price: Mapped[float | None] = mapped_column(Float)  # 最新价
    change_pct: Mapped[float | None] = mapped_column(Float)  # 涨跌幅
    collected_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())


class StockWeiboSentiment(DataCollectionBase):
    __tablename__ = "stock_weibo_sentiment"
    __table_args__ = (UniqueConstraint("symbol", "date"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    symbol: Mapped[str] = mapped_column(Text, nullable=False)
    date: Mapped[str] = mapped_column(Text, nullable=False)
    sentiment_score: Mapped[float | None] = mapped_column(Float)
    mention_count: Mapped[int | None] = mapped_column(Integer)
    collected_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())


# ===========================================================================
# Configuration table
# ===========================================================================

class CollectorConfig(DataCollectionBase):
    """Key-value configuration for collectors and general settings."""

    __tablename__ = "collector_config"
    __table_args__ = (UniqueConstraint("key"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    key: Mapped[str] = mapped_column(Text, nullable=False)
    value: Mapped[str] = mapped_column(Text, nullable=False)  # Store as string (JSON or simple value)
    category: Mapped[str] = mapped_column(Text, default="general")
    description: Mapped[str | None] = mapped_column(Text)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), onupdate=func.now())
