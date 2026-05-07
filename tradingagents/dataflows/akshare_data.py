"""AKShare-based data fetching functions for A-share market analysis.

Implements the 9 vendor methods matching the VENDOR_METHODS interface in interface.py.
Each function returns formatted strings consistent with yfinance counterparts.
"""

from typing import Annotated
from datetime import datetime, timedelta


class AKShareError(Exception):
    """Exception raised when AKShare API call fails."""
    pass


def _normalize_symbol(symbol: str) -> str:
    """Strip exchange suffix (.SH/.SZ/.BJ) for AKShare API calls."""
    return symbol.split(".")[0] if "." in symbol else symbol


def _ensure_suffix(symbol: str) -> str:
    """Ensure symbol has an exchange suffix (.SH/.SZ/.BJ).

    Some AKShare APIs require the full symbol with exchange suffix.
    Infers the exchange from the stock code prefix if missing.
    """
    if "." in symbol:
        return symbol
    code = symbol.strip()
    if code.startswith("6"):
        return f"{code}.SH"
    elif code.startswith(("0", "3")):
        return f"{code}.SZ"
    elif code.startswith(("4", "8")):
        return f"{code}.BJ"
    # Default to Shanghai for unknown prefixes
    return f"{code}.SH"


def _fmt_val(val) -> str:
    """Format a value for display, returning empty string for NaN/None."""
    if val is None:
        return ""
    s = str(val)
    if s == "nan" or s == "None" or s == "NaT":
        return ""
    return s


# ---------------------------------------------------------------------------
# 1. Stock OHLCV data
# ---------------------------------------------------------------------------

def get_akshare_stock_data(
    symbol: Annotated[str, "Stock ticker symbol (e.g., '600519' or '600519.SH')"],
    start_date: Annotated[str, "Start date in YYYY-MM-DD format"],
    end_date: Annotated[str, "End date in YYYY-MM-DD format"],
) -> str:
    """Fetch daily OHLCV data from AKShare and return as formatted CSV string."""
    import akshare as ak

    datetime.strptime(start_date, "%Y-%m-%d")
    datetime.strptime(end_date, "%Y-%m-%d")

    code = _normalize_symbol(symbol)

    try:
        df = ak.stock_zh_a_hist(
            symbol=code,
            period="daily",
            start_date=start_date.replace("-", ""),
            end_date=end_date.replace("-", ""),
            adjust="qfq",
        )

        if df is None or df.empty:
            return f"No data found for symbol '{symbol}' between {start_date} and {end_date}"

        # Rename Chinese columns to English
        col_map = {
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
        }
        df = df.rename(columns=col_map)

        # Keep only the standard OHLCV columns
        keep_cols = [c for c in ["date", "open", "high", "low", "close", "volume"] if c in df.columns]
        df = df[keep_cols]

        # Add adj_close (same as close when using qfq adjust)
        df["adj_close"] = df["close"]

        # Round numeric values
        for col in ["open", "high", "low", "close", "adj_close"]:
            if col in df.columns:
                df[col] = df[col].round(2)

        csv_string = df.to_csv(index=False)

        header = f"# Stock data for {symbol} from {start_date} to {end_date}\n"
        header += f"# Total records: {len(df)}\n"
        header += f"# Data retrieved on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"

        return header + csv_string

    except Exception as e:
        return f"Error fetching stock data for {symbol}: {e}"


# ---------------------------------------------------------------------------
# 2. Technical indicators
# ---------------------------------------------------------------------------

def get_akshare_indicators(
    symbol: Annotated[str, "Stock ticker symbol (e.g., '600519' or '600519.SH')"],
    indicator: Annotated[str, "technical indicator to get the analysis and report of"],
    curr_date: Annotated[str, "The current trading date you are trading on, YYYY-mm-dd"],
    look_back_days: Annotated[int, "how many days to look back"],
) -> str:
    """Compute technical indicators from AKShare OHLCV data."""
    import akshare as ak
    import pandas as pd
    import numpy as np

    best_ind_params = {
        # Moving Averages
        "close_50_sma": (
            "50 SMA: A medium-term trend indicator. "
            "Usage: Identify trend direction and serve as dynamic support/resistance. "
            "Tips: It lags price; combine with faster indicators for timely signals."
        ),
        "close_200_sma": (
            "200 SMA: A long-term trend benchmark. "
            "Usage: Confirm overall market trend and identify golden/death cross setups. "
            "Tips: It reacts slowly; best for strategic trend confirmation rather than frequent trading entries."
        ),
        "close_10_ema": (
            "10 EMA: A responsive short-term average. "
            "Usage: Capture quick shifts in momentum and potential entry points. "
            "Tips: Prone to noise in choppy markets; use alongside longer averages for filtering false signals."
        ),
        # MACD Related
        "macd": (
            "MACD: Computes momentum via differences of EMAs. "
            "Usage: Look for crossovers and divergence as signals of trend changes. "
            "Tips: Confirm with other indicators in low-volatility or sideways markets."
        ),
        "macds": (
            "MACD Signal: An EMA smoothing of the MACD line. "
            "Usage: Use crossovers with the MACD line to trigger trades. "
            "Tips: Should be part of a broader strategy to avoid false positives."
        ),
        "macdh": (
            "MACD Histogram: Shows the gap between the MACD line and its signal. "
            "Usage: Visualize momentum strength and spot divergence early. "
            "Tips: Can be volatile; complement with additional filters in fast-moving markets."
        ),
        # Momentum Indicators
        "rsi": (
            "RSI: Measures momentum to flag overbought/oversold conditions. "
            "Usage: Apply 70/30 thresholds and watch for divergence to signal reversals. "
            "Tips: In strong trends, RSI may remain extreme; always cross-check with trend analysis."
        ),
        # Volatility Indicators
        "boll": (
            "Bollinger Middle: A 20 SMA serving as the basis for Bollinger Bands. "
            "Usage: Acts as a dynamic benchmark for price movement. "
            "Tips: Combine with the upper and lower bands to effectively spot breakouts or reversals."
        ),
        "boll_ub": (
            "Bollinger Upper Band: Typically 2 standard deviations above the middle line. "
            "Usage: Signals potential overbought conditions and breakout zones. "
            "Tips: Confirm signals with other tools; prices may ride the band in strong trends."
        ),
        "boll_lb": (
            "Bollinger Lower Band: Typically 2 standard deviations below the middle line. "
            "Usage: Indicates potential oversold conditions. "
            "Tips: Use additional analysis to avoid false reversal signals."
        ),
        "atr": (
            "ATR: Averages true range to measure volatility. "
            "Usage: Set stop-loss levels and adjust position sizes based on current market volatility. "
            "Tips: It's a reactive measure, so use it as part of a broader risk management strategy."
        ),
        # Volume-Based Indicators
        "vwma": (
            "VWMA: A moving average weighted by volume. "
            "Usage: Confirm trends by integrating price action with volume data. "
            "Tips: Watch for skewed results from volume spikes; use in combination with other volume analyses."
        ),
        "mfi": (
            "MFI: The Money Flow Index is a momentum indicator that uses both price and volume to "
            "measure buying and selling pressure. "
            "Usage: Identify overbought (>80) or oversold (<20) conditions and confirm the strength "
            "of trends or reversals. "
            "Tips: Use alongside RSI or MACD to confirm signals; divergence between price and MFI "
            "can indicate potential reversals."
        ),
    }

    if indicator not in best_ind_params:
        raise ValueError(
            f"Indicator {indicator} is not supported. "
            f"Please choose from: {list(best_ind_params.keys())}"
        )

    end_date = curr_date
    curr_date_dt = datetime.strptime(curr_date, "%Y-%m-%d")
    before = curr_date_dt - timedelta(days=look_back_days)

    code = _normalize_symbol(symbol)

    try:
        # Fetch enough history for indicator warmup (extra 365 days for 200 SMA etc.)
        fetch_start = (curr_date_dt - timedelta(days=look_back_days + 365)).strftime("%Y%m%d")
        fetch_end = curr_date_dt.strftime("%Y%m%d")

        df = ak.stock_zh_a_hist(
            symbol=code,
            period="daily",
            start_date=fetch_start,
            end_date=fetch_end,
            adjust="qfq",
        )

        if df is None or df.empty:
            return f"No data available for {symbol} to compute {indicator}"

        # Rename columns
        col_map = {
            "日期": "date", "开盘": "open", "收盘": "close",
            "最高": "high", "最低": "low", "成交量": "volume",
            "成交额": "amount", "振幅": "amplitude",
            "涨跌幅": "change_pct", "涨跌额": "change",
            "换手率": "turnover_rate",
        }
        df = df.rename(columns=col_map)
        df["date"] = pd.to_datetime(df["date"])
        df = df.sort_values("date").reset_index(drop=True)

        # Compute the indicator
        _compute_indicator(df, indicator)

        # Filter to the requested date window
        df["date_str"] = df["date"].dt.strftime("%Y-%m-%d")
        window = df[(df["date"] >= before.strftime("%Y-%m-%d")) &
                     (df["date"] <= end_date)]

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

    except Exception as e:
        return f"Error computing {indicator} for {symbol}: {e}"


def _compute_indicator(df, indicator: str):
    """Compute a technical indicator in-place on a DataFrame with OHLCV columns.

    Uses pandas operations only (no external TA library dependency).
    """
    import pandas as pd
    import numpy as np

    close = df["close"]
    high = df["high"]
    low = df["low"]
    volume = df["volume"]

    if indicator == "close_50_sma":
        df[indicator] = close.rolling(window=50).mean().round(2)

    elif indicator == "close_200_sma":
        df[indicator] = close.rolling(window=200).mean().round(2)

    elif indicator == "close_10_ema":
        df[indicator] = close.ewm(span=10, adjust=False).mean().round(2)

    elif indicator in ("macd", "macds", "macdh"):
        ema12 = close.ewm(span=12, adjust=False).mean()
        ema26 = close.ewm(span=26, adjust=False).mean()
        macd_line = ema12 - ema26
        signal_line = macd_line.ewm(span=9, adjust=False).mean()
        histogram = macd_line - signal_line
        df["macd"] = macd_line.round(4)
        df["macds"] = signal_line.round(4)
        df["macdh"] = histogram.round(4)

    elif indicator == "rsi":
        delta = close.diff()
        gain = delta.where(delta > 0, 0.0)
        loss = (-delta).where(delta < 0, 0.0)
        avg_gain = gain.ewm(alpha=1 / 14, min_periods=14, adjust=False).mean()
        avg_loss = loss.ewm(alpha=1 / 14, min_periods=14, adjust=False).mean()
        rs = avg_gain / avg_loss.replace(0, np.nan)
        df[indicator] = (100 - 100 / (1 + rs)).round(2)

    elif indicator in ("boll", "boll_ub", "boll_lb"):
        middle = close.rolling(window=20).mean()
        std = close.rolling(window=20).std()
        df["boll"] = middle.round(2)
        df["boll_ub"] = (middle + 2 * std).round(2)
        df["boll_lb"] = (middle - 2 * std).round(2)

    elif indicator == "atr":
        tr1 = high - low
        tr2 = (high - close.shift(1)).abs()
        tr3 = (low - close.shift(1)).abs()
        tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
        df[indicator] = tr.rolling(window=14).mean().round(2)

    elif indicator == "vwma":
        tp = (high + low + close) / 3
        df[indicator] = (tp * volume).rolling(window=20).sum() / volume.rolling(window=20).sum()
        df[indicator] = df[indicator].round(2)

    elif indicator == "mfi":
        tp = (high + low + close) / 3
        mf = tp * volume
        delta_tp = tp.diff()
        pos_mf = mf.where(delta_tp > 0, 0.0)
        neg_mf = mf.where(delta_tp < 0, 0.0)
        pos_sum = pos_mf.rolling(window=14).sum()
        neg_sum = neg_mf.rolling(window=14).sum()
        mr = pos_sum / neg_sum.replace(0, np.nan)
        df[indicator] = (100 - 100 / (1 + mr)).round(2)

    else:
        raise ValueError(f"Unsupported indicator: {indicator}")


# ---------------------------------------------------------------------------
# 3. Fundamentals
# ---------------------------------------------------------------------------

def get_akshare_fundamentals(
    symbol: Annotated[str, "Stock ticker symbol (e.g., '600519' or '600519.SH')"],
    curr_date: Annotated[str, "current date in YYYY-MM-DD format"] = None,
) -> str:
    """Fetch company fundamentals from AKShare (East Money data source)."""
    import akshare as ak

    code = _normalize_symbol(symbol)
    code_with_suffix = _ensure_suffix(symbol)

    try:
        lines = []

        # Get individual stock info (basic overview) - works without suffix
        try:
            info_df = ak.stock_individual_info_em(symbol=code)
            if info_df is not None and not info_df.empty:
                info_map = {}
                for _, row in info_df.iterrows():
                    info_map[str(row.iloc[0])] = row.iloc[1]

                name_map = {
                    "股票简称": "Name",
                    "总市值": "Market Cap",
                    "流通市值": "Float Market Cap",
                    "行业": "Industry",
                    "上市时间": "Listing Date",
                    "总股本": "Total Shares",
                    "流通股": "Float Shares",
                }
                for cn_key, en_key in name_map.items():
                    if cn_key in info_map:
                        val = info_map[cn_key]
                        if val is not None:
                            lines.append(f"{en_key}: {val}")
        except Exception:
            pass

        # Get financial analysis indicators - needs suffix, returns English columns
        try:
            fin_df = ak.stock_financial_analysis_indicator_em(
                symbol=code_with_suffix, indicator="按报告期"
            )
            if fin_df is not None and not fin_df.empty:
                latest = fin_df.iloc[0]

                # Map English column names to readable labels
                fin_map = {
                    "EPSJB": "EPS (Basic)",
                    "BPS": "Book Value Per Share",
                    "ROEJQ": "ROE (Weighted)",
                    "XSMLL": "Gross Margin (%)",
                    "XSJLL": "Net Margin (%)",
                    "LD": "Current Ratio",
                    "SD": "Quick Ratio",
                    "ZCFZL": "Debt Ratio (%)",
                    "TOTALOPERATEREVE": "Revenue",
                    "PARENTNETPROFIT": "Net Profit (Parent)",
                    "MGJYXJJE": "Operating Cash Flow Per Share",
                    "TOTALOPERATEREVETZ": "Revenue YoY Growth (%)",
                    "PARENTNETPROFITTZ": "Net Profit YoY Growth (%)",
                    "REPORT_DATE": "Report Date",
                }
                for col_key, en_label in fin_map.items():
                    if col_key in latest.index:
                        val = _fmt_val(latest[col_key])
                        if val:
                            lines.append(f"{en_label}: {val}")
        except Exception:
            pass

        # Try to get PE/PB from spot data - works without suffix
        try:
            spot_df = ak.stock_zh_a_spot_em()
            if spot_df is not None and not spot_df.empty:
                spot_row = spot_df[spot_df["代码"] == code]
                if not spot_row.empty:
                    spot = spot_row.iloc[0]
                    spot_map = {
                        "市盈率-动态": "PE (TTM)",
                        "市净率": "PB",
                        "60日涨跌幅": "60 Day Change %",
                    }
                    for cn_key, en_key in spot_map.items():
                        if cn_key in spot.index:
                            val = _fmt_val(spot[cn_key])
                            if val:
                                lines.append(f"{en_key}: {val}")
        except Exception:
            pass

        if not lines:
            return f"No fundamentals data found for symbol '{symbol}'"

        header = f"# Company Fundamentals for {symbol}\n"
        header += f"# Data retrieved on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"

        return header + "\n".join(lines)

    except Exception as e:
        return f"Error retrieving fundamentals for {symbol}: {e}"


# ---------------------------------------------------------------------------
# 4. Balance sheet
# ---------------------------------------------------------------------------

def get_akshare_balance_sheet(
    symbol: Annotated[str, "Stock ticker symbol (e.g., '600519' or '600519.SH')"],
    freq: Annotated[str, "frequency of data: 'annual' or 'quarterly'"] = "quarterly",
    curr_date: Annotated[str, "current date in YYYY-MM-DD format"] = None,
) -> str:
    """Fetch balance sheet data from AKShare (East Money data source)."""
    import akshare as ak

    code_with_suffix = _ensure_suffix(symbol)

    try:
        df = ak.stock_balance_sheet_by_report_em(symbol=code_with_suffix)

        if df is None or df.empty:
            return f"No balance sheet data found for symbol '{symbol}'"

        # Keep the most recent report
        latest = df.iloc[0]

        # English column names from East Money API
        key_fields = {
            "TOTAL_ASSETS": "Total Assets",
            "TOTAL_LIABILITIES": "Total Liabilities",
            "TOTAL_EQUITY": "Total Equity",
            "TOTAL_CURRENT_ASSETS": "Current Assets",
            "TOTAL_CURRENT_LIAB": "Current Liabilities",
            "GOODWILL": "Goodwill",
            "MONETARYFUNDS": "Cash and Equivalents",
            "INVENTORY": "Inventory",
            "ACCOUNTS_RECE": "Accounts Receivable",
            "FIXED_ASSET": "Net Fixed Assets",
            "SHORT_LOAN": "Short-term Borrowings",
            "LONG_LOAN": "Long-term Borrowings",
            "REPORT_DATE": "Report Date",
        }

        lines = []
        for col_key, en_label in key_fields.items():
            if col_key in latest.index:
                val = _fmt_val(latest[col_key])
                if val:
                    lines.append(f"{en_label}: {val}")

        # Compute debt ratio if possible
        total_assets = latest.get("TOTAL_ASSETS")
        total_liabilities = latest.get("TOTAL_LIABILITIES")
        if total_assets and total_liabilities:
            try:
                ta = float(total_assets)
                tl = float(total_liabilities)
                if ta > 0:
                    lines.append(f"Debt Ratio (%): {(tl / ta * 100):.2f}")
                    current_assets = latest.get("TOTAL_CURRENT_ASSETS")
                    current_liab = latest.get("TOTAL_CURRENT_LIAB")
                    if current_assets and current_liab:
                        ca = float(current_assets)
                        cl = float(current_liab)
                        if cl > 0:
                            lines.append(f"Current Ratio: {(ca / cl):.2f}")
            except (ValueError, TypeError):
                pass

        if not lines:
            return f"No balance sheet data found for symbol '{symbol}'"

        header = f"# Balance Sheet data for {symbol}\n"
        header += f"# Data retrieved on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"

        return header + "\n".join(lines)

    except Exception as e:
        return f"Error retrieving balance sheet for {symbol}: {e}"


# ---------------------------------------------------------------------------
# 5. Cash flow
# ---------------------------------------------------------------------------

def get_akshare_cashflow(
    symbol: Annotated[str, "Stock ticker symbol (e.g., '600519' or '600519.SH')"],
    freq: Annotated[str, "frequency of data: 'annual' or 'quarterly'"] = "quarterly",
    curr_date: Annotated[str, "current date in YYYY-MM-DD format"] = None,
) -> str:
    """Fetch cash flow statement data from AKShare (East Money data source)."""
    import akshare as ak

    code_with_suffix = _ensure_suffix(symbol)

    try:
        df = ak.stock_cash_flow_sheet_by_report_em(symbol=code_with_suffix)

        if df is None or df.empty:
            return f"No cash flow data found for symbol '{symbol}'"

        # Keep the most recent report
        latest = df.iloc[0]

        # English column names from East Money API
        key_fields = {
            "NETCASH_OPERATE": "Operating Cashflow",
            "NETCASH_INVEST": "Investing Cashflow",
            "NETCASH_FINANCE": "Financing Cashflow",
            "TOTAL_OPERATE_INFLOW": "Total Operating Inflow",
            "TOTAL_OPERATE_OUTFLOW": "Total Operating Outflow",
            "SALES_SERVICES": "Cash from Sales",
            "REPORT_DATE": "Report Date",
        }

        lines = []
        for col_key, en_label in key_fields.items():
            if col_key in latest.index:
                val = _fmt_val(latest[col_key])
                if val:
                    lines.append(f"{en_label}: {val}")

        # Compute free cashflow = operating cashflow - CAPEX
        ocf = latest.get("NETCASH_OPERATE")
        capex = latest.get("CONSTRUCT_LONG_ASSET")  # 购建固定资产、无形资产和其他长期资产支付的现金
        if ocf is not None and capex is not None:
            try:
                fcf = float(ocf) - float(capex)
                lines.append(f"Free Cashflow: {fcf:.2f}")
            except (ValueError, TypeError):
                pass

        if not lines:
            return f"No cash flow data found for symbol '{symbol}'"

        header = f"# Cash Flow data for {symbol}\n"
        header += f"# Data retrieved on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"

        return header + "\n".join(lines)

    except Exception as e:
        return f"Error retrieving cash flow for {symbol}: {e}"


# ---------------------------------------------------------------------------
# 6. Income statement
# ---------------------------------------------------------------------------

def get_akshare_income_statement(
    symbol: Annotated[str, "Stock ticker symbol (e.g., '600519' or '600519.SH')"],
    freq: Annotated[str, "frequency of data: 'annual' or 'quarterly'"] = "quarterly",
    curr_date: Annotated[str, "current date in YYYY-MM-DD format"] = None,
) -> str:
    """Fetch income statement data from AKShare (East Money data source)."""
    import akshare as ak

    code_with_suffix = _ensure_suffix(symbol)

    try:
        df = ak.stock_profit_sheet_by_report_em(symbol=code_with_suffix)

        if df is None or df.empty:
            return f"No income statement data found for symbol '{symbol}'"

        # Keep the most recent report
        latest = df.iloc[0]

        # English column names from East Money API
        key_fields = {
            "TOTAL_OPERATE_INCOME": "Revenue",
            "OPERATE_INCOME": "Revenue (Operating)",
            "TOTAL_OPERATE_COST": "Total Operating Cost",
            "OPERATE_PROFIT": "Operating Profit",
            "TOTAL_PROFIT": "Total Profit",
            "NETPROFIT": "Net Profit",
            "PARENT_NETPROFIT": "Net Profit (Parent)",
            "DEDUCT_PARENT_NETPROFIT": "Net Profit (Deducted)",
            "BASIC_EPS": "EPS (Basic)",
            "DILUTED_EPS": "EPS (Diluted)",
            "REPORT_DATE": "Report Date",
        }

        lines = []
        for col_key, en_label in key_fields.items():
            if col_key in latest.index:
                val = _fmt_val(latest[col_key])
                if val:
                    lines.append(f"{en_label}: {val}")

        # Compute margins if possible
        revenue = latest.get("TOTAL_OPERATE_INCOME")
        net_profit = latest.get("NETPROFIT")
        if revenue and net_profit:
            try:
                rev = float(revenue)
                np_val = float(net_profit)
                if rev > 0:
                    lines.append(f"Net Margin (%): {(np_val / rev * 100):.2f}")
            except (ValueError, TypeError):
                pass

        if not lines:
            return f"No income statement data found for symbol '{symbol}'"

        header = f"# Income Statement data for {symbol}\n"
        header += f"# Data retrieved on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"

        return header + "\n".join(lines)

    except Exception as e:
        return f"Error retrieving income statement for {symbol}: {e}"


# ---------------------------------------------------------------------------
# 7. Stock-specific news
# ---------------------------------------------------------------------------

def get_akshare_news(
    symbol: Annotated[str, "Stock ticker symbol (e.g., '600519' or '600519.SH')"],
    start_date: Annotated[str, "Start date in YYYY-MM-DD format"] = None,
    end_date: Annotated[str, "End date in YYYY-MM-DD format"] = None,
) -> str:
    """Fetch recent news for a specific stock from AKShare (East Money source)."""
    import akshare as ak

    code = _normalize_symbol(symbol)

    try:
        df = ak.stock_news_em(symbol=code)

        if df is None or df.empty:
            return f"No news found for {symbol}"

        # Rename Chinese columns
        col_map = {
            "新闻标题": "title",
            "新闻内容": "summary",
            "发布时间": "publish_time",
            "文章来源": "source",
            "新闻链接": "url",
        }
        df = df.rename(columns=col_map)

        # Filter by date range if provided
        if "publish_time" in df.columns:
            df["publish_time"] = df["publish_time"].astype(str)
            if start_date:
                df = df[df["publish_time"] >= start_date.replace("-", "").replace(" ", "")]
            if end_date:
                end_cmp = end_date.replace("-", "") + "999999"
                df = df[df["publish_time"] <= end_cmp]

        if df.empty:
            return f"No news found for {symbol} in the specified date range"

        # Format output (limit to 30 articles)
        df = df.head(30)
        news_str = ""
        for _, row in df.iterrows():
            title = row.get("title", "No title")
            source = row.get("source", "Unknown")
            summary = row.get("summary", "")
            url = row.get("url", "")
            pub_time = row.get("publish_time", "")

            news_str += f"### {title} (source: {source})\n"
            if pub_time:
                news_str += f"Time: {pub_time}\n"
            if summary and str(summary) != "nan":
                # Truncate long summaries
                summary_text = str(summary)[:300]
                news_str += f"{summary_text}\n"
            if url and str(url) != "nan":
                news_str += f"Link: {url}\n"
            news_str += "\n"

        date_range = f"from {start_date} to {end_date}" if start_date and end_date else "recent"
        return f"## {symbol} News, {date_range}:\n\n{news_str}"

    except Exception as e:
        return f"Error fetching news for {symbol}: {e}"


# ---------------------------------------------------------------------------
# 8. Global / policy news
# ---------------------------------------------------------------------------

def get_akshare_global_news(
    curr_date: Annotated[str, "Current date in YYYY-MM-DD format"] = None,
    look_back_days: int = 7,
    limit: int = 50,
) -> str:
    """Fetch CCTV news (policy-level) from AKShare.

    Args:
        curr_date: Current date in YYYY-MM-DD format. Defaults to today.
        look_back_days: Number of days to look back.
        limit: Maximum number of news items to return.

    Returns:
        Formatted string containing policy news items.
    """
    import akshare as ak

    if curr_date is None:
        curr_date = datetime.now().strftime("%Y-%m-%d")

    curr_dt = datetime.strptime(curr_date, "%Y-%m-%d")

    try:
        # AKShare news_cctv fetches CCTV news for a specific date
        # We fetch for curr_date (the most recent available)
        df = ak.news_cctv(date=curr_dt.strftime("%Y%m%d"))

        if df is None or df.empty:
            return f"No CCTV news found for {curr_date}"

        # Columns are typically: date, title, content (may vary by akshare version)
        # Rename if needed
        df_cols = {c: c for c in df.columns}
        for cn, en in [("date", "date"), ("title", "title"), ("content", "content")]:
            if cn in df.columns:
                df_cols[cn] = en
        df = df.rename(columns=df_cols)

        # Limit output
        df = df.head(limit)

        news_str = ""
        for _, row in df.iterrows():
            title = _fmt_val(row.get("title", "No title")) or "No title"
            content = _fmt_val(row.get("content", ""))

            news_str += f"### {title}\n"
            if content:
                news_str += f"{content[:500]}\n"
            news_str += "\n"

        return f"## CCTV News ({curr_date}):\n\n{news_str}"

    except Exception as e:
        return f"Error fetching CCTV news: {e}"


# ---------------------------------------------------------------------------
# 9. Insider transactions
# ---------------------------------------------------------------------------

def get_akshare_insider_transactions(
    symbol: Annotated[str, "Stock ticker symbol (e.g., '600519' or '600519.SH')"],
) -> str:
    """Fetch insider trading records from AKShare.

    Uses stock_inner_trade_xq (Xueqiu) which returns all insider trades,
    then filters by the requested stock code.
    Falls back to stock_hold_management_detail_em (East Money) if unavailable.
    """
    import akshare as ak

    code = _normalize_symbol(symbol)

    try:
        df = None

        # Try Xueqiu source (returns all trades, we filter by stock code)
        try:
            df = ak.stock_inner_trade_xq()
        except Exception:
            pass

        # Fallback to East Money source (also returns all trades)
        if df is None or df.empty:
            try:
                df = ak.stock_hold_management_detail_em()
            except Exception:
                return f"No insider transactions data found for symbol '{symbol}'"

        if df is None or df.empty:
            return f"No insider transactions data found for symbol '{symbol}'"

        # Normalize column names - try common patterns from both sources
        col_map = {
            "股票代码": "stock_code",
            "股票简称": "stock_name",
            "股东名称": "insider_name",
            "姓名": "insider_name",
            "职务": "role",
            "变动人": "insider_name",
            "变动股数(股)": "quantity",
            "变动股数": "quantity",
            "变动数量": "quantity",
            "成交均价": "price",
            "变动金额": "amount",
            "变动日期": "transaction_date",
            "截止日期": "transaction_date",
            "变动原因": "transaction_type",
            "变动方向": "transaction_type",
            "与董监高关系": "relationship",
            "董监高职务": "role",
            "变动后持股数": "holding_after",
        }
        df = df.rename(columns=col_map)

        # Filter by stock code
        if "stock_code" in df.columns:
            # Xueqiu format: "SH600519", "SZ000001"
            ak_code = code
            if code.startswith("6"):
                ak_code = f"SH{code}"
            elif code.startswith("0"):
                ak_code = f"SZ{code}"
            elif code.startswith("3"):
                ak_code = f"SZ{code}"

            filtered = df[df["stock_code"].str.upper() == ak_code.upper()]
            if filtered.empty:
                # Try without prefix
                filtered = df[df["stock_code"].str.contains(code, case=False, na=False)]
            df = filtered
        elif "SECURITY_CODE" in df.columns:
            df = df[df["SECURITY_CODE"] == code]

        if df.empty:
            return f"No insider transactions data found for symbol '{symbol}'"

        # Format output (limit to 30 records)
        df = df.head(30)
        tx_str = ""
        for _, row in df.iterrows():
            name = _fmt_val(row.get("insider_name")) or "Unknown"
            role = _fmt_val(row.get("role"))
            tx_type = _fmt_val(row.get("transaction_type"))
            quantity = _fmt_val(row.get("quantity"))
            price = _fmt_val(row.get("price"))
            tx_date = _fmt_val(row.get("transaction_date"))
            relationship = _fmt_val(row.get("relationship"))
            holding_after = _fmt_val(row.get("holding_after"))

            parts = [f"Name: {name}"]
            if role:
                parts.append(f"Role: {role}")
            if relationship:
                parts.append(f"Relationship: {relationship}")
            if tx_type:
                parts.append(f"Type: {tx_type}")
            if quantity:
                parts.append(f"Quantity: {quantity}")
            if price:
                parts.append(f"Price: {price}")
            if holding_after:
                parts.append(f"Holding After: {holding_after}")
            if tx_date:
                parts.append(f"Date: {tx_date}")

            tx_str += " | ".join(parts) + "\n"

        header = f"# Insider Transactions for {symbol}\n"
        header += f"# Data retrieved on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"

        return header + tx_str

    except Exception as e:
        return f"Error retrieving insider transactions for {symbol}: {e}"
