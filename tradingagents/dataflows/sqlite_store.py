"""SQLite Store — reads collected data from SQLite for agent consumption.

Implements the 9 vendor methods matching the VENDOR_METHODS interface in interface.py.
Each function returns formatted strings consistent with other vendor implementations.
When no data is found in the DB, raises DataNotFoundError to trigger fallback to the
next vendor in the chain.
"""

import os
from datetime import datetime, timedelta
from typing import Optional

import pandas as pd
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session


class DataNotFoundError(Exception):
    """Raised when no data found in DB, triggers fallback to next vendor."""
    pass


class DataStaleError(Exception):
    """Raised when data exists but is too old. Triggers fallback to next vendor."""
    pass


class SQLiteStore:
    """Read collected data from SQLite for agent consumption."""

    def __init__(self, db_url: str = None):
        if db_url is None:
            # Default to web/data/tradingagents.db relative to project root
            project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
            default_path = os.path.join(project_root, "web", "data", "tradingagents.db")
            db_url = f"sqlite:///{default_path}"
        self._db_url = db_url
        self._engine = None
        # Configurable stale threshold (hours). Read from config if available.
        try:
            from web.backend.services.config_service import ConfigService
            from web.backend.database import SessionLocal
            db = SessionLocal()
            try:
                svc = ConfigService()
                self._stale_hours = svc.get_int(db, "data_stale_hours", 24)
            finally:
                db.close()
        except Exception:
            self._stale_hours = 24  # fallback default

    @property
    def engine(self):
        if self._engine is None:
            self._engine = create_engine(self._db_url)
        return self._engine

    def _is_stale(self, last_date_str: str) -> bool:
        """Check if data is older than stale_hours threshold."""
        try:
            last = datetime.strptime(str(last_date_str)[:10], "%Y-%m-%d")
            return datetime.now() - last > timedelta(hours=self._stale_hours)
        except Exception:
            return False

    def _query_df(self, table: str, where: dict = None, order_by: str = None) -> pd.DataFrame:
        """Query a data table, return DataFrame.

        Args:
            table: Table name to query.
            where: Dict of column=value conditions. Values of None are skipped.
            order_by: ORDER BY clause string (e.g. "date DESC").

        Returns:
            pd.DataFrame with query results.
        """
        query = f"SELECT * FROM {table}"
        params = {}
        if where:
            conditions = []
            for col, val in where.items():
                if val is None:
                    continue
                conditions.append(f"{col} = :{col}")
                params[col] = val
            if conditions:
                query += " WHERE " + " AND ".join(conditions)
        if order_by:
            query += f" ORDER BY {order_by}"

        with self.engine.connect() as conn:
            result = conn.execute(text(query), params)
            rows = result.fetchall()
            columns = result.keys()

        if not rows:
            return pd.DataFrame()

        return pd.DataFrame(rows, columns=columns)

    # -----------------------------------------------------------------------
    # 1. Stock OHLCV data
    # -----------------------------------------------------------------------

    def get_stock_data(
        self,
        symbol: str,
        start_date: str,
        end_date: str,
    ) -> str:
        """Read from stock_ohlcv table. Returns CSV string."""
        datetime.strptime(start_date, "%Y-%m-%d")
        datetime.strptime(end_date, "%Y-%m-%d")

        df = self._query_df(
            "stock_ohlcv",
            where={"symbol": symbol},
            order_by="date ASC",
        )

        if df.empty:
            raise DataNotFoundError(f"No OHLCV data found for '{symbol}' in SQLite")

        # Check freshness: if last record is older than threshold, raise DataStaleError
        if "date" in df.columns:
            last_date = df["date"].max()
            if self._is_stale(last_date):
                raise DataStaleError(
                    f"OHLCV data stale for '{symbol}': last={last_date}"
                )

        # Filter by date range
        df = df[(df["date"] >= start_date) & (df["date"] <= end_date)]

        if df.empty:
            raise DataNotFoundError(
                f"No OHLCV data for '{symbol}' between {start_date} and {end_date}"
            )

        # Keep standard columns
        keep_cols = [c for c in ["date", "open", "high", "low", "close", "volume"] if c in df.columns]
        df = df[keep_cols]

        # Round numeric values
        for col in ["open", "high", "low", "close"]:
            if col in df.columns:
                df[col] = df[col].round(2)

        # Add adj_close (same as close for qfq-adjusted data)
        if "close" in df.columns:
            df["adj_close"] = df["close"].round(2)

        csv_string = df.to_csv(index=False)
        header = f"# Stock data for {symbol} from {start_date} to {end_date}\n"
        header += f"# Total records: {len(df)}\n"
        header += f"# Data retrieved on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"

        return header + csv_string

    # -----------------------------------------------------------------------
    # 2. Technical indicators
    # -----------------------------------------------------------------------

    def get_indicators(
        self,
        symbol: str,
        indicator: str,
        curr_date: str,
        look_back_days: int,
    ) -> str:
        """Read from stock_ohlcv and compute indicators."""
        from .akshare_data import _compute_indicator

        best_ind_params = {
            "close_50_sma": "50 SMA: A medium-term trend indicator.",
            "close_200_sma": "200 SMA: A long-term trend benchmark.",
            "close_10_ema": "10 EMA: A responsive short-term average.",
            "macd": "MACD: Computes momentum via differences of EMAs.",
            "macds": "MACD Signal: An EMA smoothing of the MACD line.",
            "macdh": "MACD Histogram: Shows the gap between MACD line and signal.",
            "rsi": "RSI: Measures momentum to flag overbought/oversold conditions.",
            "boll": "Bollinger Middle: A 20 SMA serving as basis for Bollinger Bands.",
            "boll_ub": "Bollinger Upper Band: 2 standard deviations above the middle.",
            "boll_lb": "Bollinger Lower Band: 2 standard deviations below the middle.",
            "atr": "ATR: Averages true range to measure volatility.",
            "vwma": "VWMA: A moving average weighted by volume.",
            "mfi": "MFI: Money Flow Index measures buying/selling pressure.",
        }

        if indicator not in best_ind_params:
            raise ValueError(
                f"Indicator {indicator} is not supported. "
                f"Please choose from: {list(best_ind_params.keys())}"
            )

        end_date = curr_date
        curr_date_dt = datetime.strptime(curr_date, "%Y-%m-%d")
        before = curr_date_dt - timedelta(days=look_back_days)

        # Fetch extra history for indicator warmup (365 days for 200 SMA etc.)
        fetch_start = (curr_date_dt - timedelta(days=look_back_days + 365)).strftime("%Y-%m-%d")
        fetch_end = curr_date_dt.strftime("%Y-%m-%d")

        df = self._query_df(
            "stock_ohlcv",
            where={"symbol": symbol},
            order_by="date ASC",
        )

        if df.empty:
            raise DataNotFoundError(f"No OHLCV data for '{symbol}' to compute {indicator}")

        # Filter by date range
        df = df[(df["date"] >= fetch_start) & (df["date"] <= fetch_end)]

        if df.empty:
            raise DataNotFoundError(
                f"No OHLCV data for '{symbol}' in range {fetch_start} to {fetch_end}"
            )

        # Ensure proper types
        for col in ["open", "high", "low", "close", "volume"]:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors="coerce")
        df["date"] = pd.to_datetime(df["date"])
        df = df.sort_values("date").reset_index(drop=True)

        # Compute the indicator
        _compute_indicator(df, indicator)

        # Filter to the requested lookback window
        df["date_str"] = df["date"].dt.strftime("%Y-%m-%d")
        window = df[
            (df["date"] >= before.strftime("%Y-%m-%d"))
            & (df["date"] <= end_date)
        ]

        # Build result string
        ind_string = ""
        for _, row in window.iterrows():
            val = row.get(indicator)
            if val is None or pd.isna(val):
                ind_string += f"{row['date_str']}: N/A\n"
            else:
                ind_string += f"{row['date_str']}: {val}\n"

        result_str = (
            f"## {indicator} values from {before.strftime('%Y-%m-%d')} to {end_date}:\n\n"
            + ind_string
            + "\n\n"
            + best_ind_params.get(indicator, "No description available.")
        )
        return result_str

    # -----------------------------------------------------------------------
    # 3. Fundamentals
    # -----------------------------------------------------------------------

    def get_fundamentals(
        self,
        symbol: str,
        curr_date: str = None,
    ) -> str:
        """Read from stock_fundamentals table."""
        where = {"symbol": symbol}
        if curr_date:
            where["date"] = curr_date

        df = self._query_df("stock_fundamentals", where=where, order_by="date DESC")

        if df.empty:
            raise DataNotFoundError(f"No fundamentals data for '{symbol}' in SQLite")

        # Check freshness
        if "date" in df.columns:
            last_date = df["date"].max()
            if self._is_stale(last_date):
                raise DataStaleError(
                    f"Fundamentals data stale for '{symbol}': last={last_date}"
                )

        latest = df.iloc[0]
        lines = []

        field_map = {
            "pe_ttm": "PE (TTM)",
            "pb": "PB",
            "ps_ttm": "PS (TTM)",
            "roe": "ROE (%)",
            "eps": "EPS",
            "market_cap": "Market Cap",
            "book_value_per_share": "Book Value Per Share",
            "dividend_yield": "Dividend Yield (%)",
            "revenue_yoy": "Revenue YoY Growth (%)",
            "net_profit_yoy": "Net Profit YoY Growth (%)",
            "gross_margin": "Gross Margin (%)",
            "net_margin": "Net Margin (%)",
        }
        for col, label in field_map.items():
            if col in latest.index and latest[col] is not None:
                val = latest[col]
                if str(val) not in ("nan", "None", "NaT", ""):
                    lines.append(f"{label}: {val}")

        if not lines:
            raise DataNotFoundError(f"No fundamentals data for '{symbol}' in SQLite")

        header = f"# Company Fundamentals for {symbol}\n"
        header += f"# Data retrieved on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"
        return header + "\n".join(lines)

    # -----------------------------------------------------------------------
    # 4. Balance sheet
    # -----------------------------------------------------------------------

    def get_balance_sheet(
        self,
        symbol: str,
        freq: str = "quarterly",
        curr_date: str = None,
    ) -> str:
        """Read from stock_balance_sheet table."""
        where = {"symbol": symbol}
        if curr_date:
            where["date"] = curr_date

        df = self._query_df("stock_balance_sheet", where=where, order_by="date DESC")

        if df.empty:
            raise DataNotFoundError(f"No balance sheet data for '{symbol}' in SQLite")

        latest = df.iloc[0]
        lines = []

        field_map = {
            "total_assets": "Total Assets",
            "total_liabilities": "Total Liabilities",
            "total_equity": "Total Equity",
            "current_assets": "Current Assets",
            "current_liabilities": "Current Liabilities",
            "goodwill": "Goodwill",
            "debt_ratio": "Debt Ratio (%)",
            "current_ratio": "Current Ratio",
        }
        for col, label in field_map.items():
            if col in latest.index and latest[col] is not None:
                val = latest[col]
                if str(val) not in ("nan", "None", "NaT", ""):
                    lines.append(f"{label}: {val}")

        if not lines:
            raise DataNotFoundError(f"No balance sheet data for '{symbol}' in SQLite")

        header = f"# Balance Sheet data for {symbol}\n"
        header += f"# Data retrieved on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"
        return header + "\n".join(lines)

    # -----------------------------------------------------------------------
    # 5. Cash flow
    # -----------------------------------------------------------------------

    def get_cashflow(
        self,
        symbol: str,
        freq: str = "quarterly",
        curr_date: str = None,
    ) -> str:
        """Read from stock_cashflow table."""
        where = {"symbol": symbol}
        if curr_date:
            where["date"] = curr_date

        df = self._query_df("stock_cashflow", where=where, order_by="date DESC")

        if df.empty:
            raise DataNotFoundError(f"No cashflow data for '{symbol}' in SQLite")

        latest = df.iloc[0]
        lines = []

        field_map = {
            "operating_cashflow": "Operating Cashflow",
            "investing_cashflow": "Investing Cashflow",
            "financing_cashflow": "Financing Cashflow",
            "free_cashflow": "Free Cashflow",
        }
        for col, label in field_map.items():
            if col in latest.index and latest[col] is not None:
                val = latest[col]
                if str(val) not in ("nan", "None", "NaT", ""):
                    lines.append(f"{label}: {val}")

        if not lines:
            raise DataNotFoundError(f"No cashflow data for '{symbol}' in SQLite")

        header = f"# Cash Flow data for {symbol}\n"
        header += f"# Data retrieved on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"
        return header + "\n".join(lines)

    # -----------------------------------------------------------------------
    # 6. Income statement
    # -----------------------------------------------------------------------

    def get_income_statement(
        self,
        symbol: str,
        freq: str = "quarterly",
        curr_date: str = None,
    ) -> str:
        """Read from stock_income_statement table."""
        where = {"symbol": symbol}
        if curr_date:
            where["date"] = curr_date

        df = self._query_df("stock_income_statement", where=where, order_by="date DESC")

        if df.empty:
            raise DataNotFoundError(f"No income statement data for '{symbol}' in SQLite")

        latest = df.iloc[0]
        lines = []

        field_map = {
            "revenue": "Revenue",
            "net_profit": "Net Profit",
            "deducted_net_profit": "Net Profit (Deducted)",
            "gross_margin": "Gross Margin (%)",
            "net_margin": "Net Margin (%)",
            "eps": "EPS",
        }
        for col, label in field_map.items():
            if col in latest.index and latest[col] is not None:
                val = latest[col]
                if str(val) not in ("nan", "None", "NaT", ""):
                    lines.append(f"{label}: {val}")

        if not lines:
            raise DataNotFoundError(f"No income statement data for '{symbol}' in SQLite")

        header = f"# Income Statement data for {symbol}\n"
        header += f"# Data retrieved on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"
        return header + "\n".join(lines)

    # -----------------------------------------------------------------------
    # 7. Stock-specific news
    # -----------------------------------------------------------------------

    def get_news(
        self,
        symbol: str,
        start_date: str = None,
        end_date: str = None,
    ) -> str:
        """Read from stock_news table."""
        df = self._query_df(
            "stock_news",
            where={"symbol": symbol},
            order_by="publish_time DESC",
        )

        if df.empty:
            raise DataNotFoundError(f"No news found for '{symbol}' in SQLite")

        # Check freshness (use publish_time for news)
        if "publish_time" in df.columns:
            last_pub = df["publish_time"].max()
            if self._is_stale(str(last_pub)[:10]):
                raise DataStaleError(
                    f"News data stale for '{symbol}': last={last_pub}"
                )

        # Filter by date range if provided
        if start_date:
            df = df[df["publish_time"] >= start_date]
        if end_date:
            df = df[df["publish_time"] <= end_date + " 99:99:99"]

        if df.empty:
            raise DataNotFoundError(
                f"No news for '{symbol}' in date range {start_date} to {end_date}"
            )

        # Limit to 30 articles
        df = df.head(30)

        news_str = ""
        for _, row in df.iterrows():
            title = row.get("title", "No title")
            source = row.get("source", "Unknown") or "Unknown"
            content = row.get("content", "")
            url = row.get("url", "")
            pub_time = row.get("publish_time", "")

            news_str += f"### {title} (source: {source})\n"
            if pub_time:
                news_str += f"Time: {pub_time}\n"
            if content and str(content) not in ("nan", "None", ""):
                news_str += f"{str(content)[:300]}\n"
            if url and str(url) not in ("nan", "None", ""):
                news_str += f"Link: {url}\n"
            news_str += "\n"

        date_range = f"from {start_date} to {end_date}" if start_date and end_date else "recent"
        return f"## {symbol} News, {date_range}:\n\n{news_str}"

    # -----------------------------------------------------------------------
    # 8. Global / policy news
    # -----------------------------------------------------------------------

    def get_global_news(
        self,
        curr_date: str = None,
        look_back_days: int = 7,
        limit: int = 50,
    ) -> str:
        """Read from stock_news where symbol is null."""
        # Use raw SQL for IS NULL query since _query_df uses = :param
        with self.engine.connect() as conn:
            result = conn.execute(
                text("SELECT * FROM stock_news WHERE symbol IS NULL ORDER BY publish_time DESC")
            )
            rows = result.fetchall()
            columns = result.keys()

        df = pd.DataFrame(rows, columns=columns) if rows else pd.DataFrame()

        if df.empty:
            raise DataNotFoundError("No global news found in SQLite")

        # Filter by date range if curr_date provided
        if curr_date:
            curr_dt = datetime.strptime(curr_date, "%Y-%m-%d")
            start = (curr_dt - timedelta(days=look_back_days)).strftime("%Y-%m-%d")
            df = df[(df["publish_time"] >= start) & (df["publish_time"] <= curr_date + " 99:99:99")]

        if df.empty:
            raise DataNotFoundError("No global news found for the specified date range")

        df = df.head(limit)

        news_str = ""
        for _, row in df.iterrows():
            title = row.get("title", "No title") or "No title"
            content = row.get("content", "")

            news_str += f"### {title}\n"
            if content and str(content) not in ("nan", "None", ""):
                news_str += f"{str(content)[:500]}\n"
            news_str += "\n"

        return f"## Global News:\n\n{news_str}"

    # -----------------------------------------------------------------------
    # 9. Insider transactions
    # -----------------------------------------------------------------------

    def get_insider_transactions(self, symbol: str) -> str:
        """Read from stock_insider_transactions table."""
        df = self._query_df(
            "stock_insider_transactions",
            where={"symbol": symbol},
            order_by="transaction_date DESC",
        )

        if df.empty:
            raise DataNotFoundError(
                f"No insider transactions found for '{symbol}' in SQLite"
            )

        # Check freshness
        if "transaction_date" in df.columns:
            last_date = df["transaction_date"].max()
            if self._is_stale(str(last_date)[:10]):
                raise DataStaleError(
                    f"Insider transactions stale for '{symbol}': last={last_date}"
                )

        # Limit to 30 records
        df = df.head(30)

        tx_str = ""
        for _, row in df.iterrows():
            name = row.get("insider_name", "Unknown") or "Unknown"
            role = row.get("role", "")
            tx_type = row.get("transaction_type", "")
            quantity = row.get("quantity", "")
            price = row.get("price", "")
            tx_date = row.get("transaction_date", "")
            holding_after = row.get("holding_after", "")

            parts = [f"Name: {name}"]
            if role and str(role) not in ("nan", "None"):
                parts.append(f"Role: {role}")
            if tx_type and str(tx_type) not in ("nan", "None"):
                parts.append(f"Type: {tx_type}")
            if quantity and str(quantity) not in ("nan", "None"):
                parts.append(f"Quantity: {quantity}")
            if price and str(price) not in ("nan", "None"):
                parts.append(f"Price: {price}")
            if tx_date and str(tx_date) not in ("nan", "None"):
                parts.append(f"Date: {tx_date}")
            if holding_after and str(holding_after) not in ("nan", "None"):
                parts.append(f"Holding After: {holding_after}")

            tx_str += " | ".join(parts) + "\n"

        return f"## Insider Transactions for {symbol}:\n\n{tx_str}"
