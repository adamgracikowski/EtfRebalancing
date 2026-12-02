"""Daily fund prices from Yahoo Finance."""

from datetime import date, timedelta

import pandas as pd
import yfinance as yf


class YahooPrices:
    """``PriceSource`` backed by Yahoo Finance through ``yfinance``.

    Closes are auto-adjusted for dividends and splits, so their relative change is the total
    return of the fund with dividends reinvested. Yahoo recomputes the whole adjusted history
    after every dividend, so a later download gives slightly different price levels.
    """

    def __init__(self, timeout: float = 30.0) -> None:
        self.timeout = timeout

    def daily_close(self, tickers: list[str], start: date, end: date) -> pd.DataFrame:
        """Daily adjusted closes in the format of ``PriceSource.daily_close``."""
        frame = yf.download(
            tickers,
            start=start.isoformat(),
            end=(end + timedelta(days=1)).isoformat(),  # yfinance treats ``end`` as exclusive
            auto_adjust=True,
            progress=False,
            timeout=self.timeout,
            multi_level_index=True,
        )
        if frame is None or frame.empty:
            raise ValueError(f"Yahoo Finance returned no prices for {', '.join(tickers)}")
        close = frame["Close"]
        missing = [t for t in tickers if t not in close.columns or close[t].isna().all()]
        if missing:
            raise ValueError(f"Yahoo Finance returned no prices for {', '.join(missing)}")
        close = close[tickers].astype(float)
        index = pd.DatetimeIndex(close.index)
        close.index = index.tz_localize(None) if index.tz is not None else index
        close.index.name = "date"
        close.columns.name = None
        return close
