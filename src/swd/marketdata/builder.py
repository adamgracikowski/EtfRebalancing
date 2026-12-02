"""Assembly of the month-end market data set from a price source and a rate source."""

from datetime import date, timedelta

import pandas as pd

from swd.marketdata.dataset import RATE_COLUMN, MarketData
from swd.marketdata.monthly import (
    MAX_RATE_AGE_DAYS,
    last_complete_month_end,
    rate_at_month_end,
    to_month_end,
)
from swd.marketdata.sources import PriceSource, RateSource
from swd.model import ASSETS

TICKERS: dict[str, str] = {"stocks": "IOO", "bonds": "AGG", "gold": "GLD"}
"""US-listed fund per asset class: iShares Global 100, iShares Core U.S. Aggregate Bond,
SPDR Gold Shares."""

CURRENCY = "USD"
"""Currency of the fund prices."""

HISTORY_START = date(2000, 1, 1)
"""First day requested when no start is given, earlier than the first quote of every fund."""


class MarketDataBuilder:
    """Builds ``MarketData`` from daily fund prices and daily USD/PLN rates.

    ``tickers`` maps every asset class in ``ASSETS`` to a ticker of ``prices``.
    """

    def __init__(
        self, prices: PriceSource, rates: RateSource, tickers: dict[str, str] = TICKERS
    ) -> None:
        if set(tickers) != set(ASSETS):
            raise ValueError(f"tickers must map exactly the asset classes {ASSETS}")
        self.prices = prices
        self.rates = rates
        self.tickers = dict(tickers)

    def build(self, start: date | None = None, end: date | None = None) -> MarketData:
        """Month-end prices of every month end from ``start`` to ``end``.

        The price of a month is the last close of the month, the rate is the last NBP rate
        published on or before the month end (NBP fixes around noon Polish time, US markets
        close in the evening, a simplification accepted in the model). ``start`` defaults to
        the first month in which every fund has a quote, ``end`` to the last complete month
        before today. A partial last month (``end`` not a month end) is dropped. Raises
        ``ValueError`` when no month has all prices, when a month inside the range lacks a
        price, or when a month end has no rate from the last ``MAX_RATE_AGE_DAYS`` days.
        """
        if end is None:
            end = last_complete_month_end(date.today())
        fetch_start = start.replace(day=1) if start is not None else HISTORY_START
        daily = self.prices.daily_close(list(self.tickers.values()), fetch_start, end)
        by_ticker = {ticker: asset for asset, ticker in self.tickers.items()}
        monthly = to_month_end(daily).rename(columns=by_ticker)[list(ASSETS)]
        monthly = monthly.loc[monthly.index <= pd.Timestamp(end)]
        if start is not None:
            monthly = monthly.loc[monthly.index >= pd.Timestamp(start)]

        complete = monthly.dropna()
        if complete.empty:
            raise ValueError(f"no month from {fetch_start} to {end} has prices of all funds")
        monthly = monthly.loc[complete.index[0] :]
        gaps = monthly.index[monthly.isna().any(axis=1)]
        if len(gaps):
            months = ", ".join(f"{month:%Y-%m}" for month in gaps)
            raise ValueError(f"missing prices in months: {months}")

        rate_start = (monthly.index[0] - timedelta(days=MAX_RATE_AGE_DAYS)).date()
        daily_rate = self.rates.daily_rate(CURRENCY, rate_start, end)
        rate = rate_at_month_end(daily_rate, monthly.index)
        stale = rate.index[rate.isna()]
        if len(stale):
            months = ", ".join(f"{month:%Y-%m}" for month in stale)
            raise ValueError(f"no recent {CURRENCY}/PLN rate at the end of months: {months}")
        return MarketData(monthly.assign(**{RATE_COLUMN: rate.to_numpy()}))
