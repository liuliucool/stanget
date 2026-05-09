import yfinance as yf
from fastapi import APIRouter, HTTPException

router = APIRouter()


@router.get("/{ticker}/kline")
def get_kline(ticker: str, period: str = "3mo"):
    """Fetch OHLCV candlestick data for a stock ticker."""
    try:
        data = yf.download(ticker, period=period, progress=False)
        if data.empty:
            raise HTTPException(status_code=404, detail=f"无法获取 {ticker} 的行情数据")
        # Flatten MultiIndex columns if present (yfinance >= 0.2.63)
        if hasattr(data.columns, 'levels'):
            data.columns = data.columns.get_level_values(0)
        dates = [d.strftime("%Y-%m-%d") for d in data.index]
        ohlc = data[["Open", "High", "Low", "Close"]].values.tolist()
        volumes = data["Volume"].values.tolist()
        return {"dates": dates, "ohlc": ohlc, "volumes": volumes}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取行情数据失败: {e}")
