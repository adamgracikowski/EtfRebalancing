"""Contracts of market data sources: daily fund prices and daily exchange rates."""

from datetime import date
from typing import Protocol

import pandas as pd


class PriceSource(Protocol):
    """Source of daily closing prices adjusted for dividends and splits."""

    def daily_close(self, tickers: list[str], start: date, end: date) -> pd.DataFrame:
        """Daily closes from ``start`` to ``end`` (both inclusive).

        Returns a DataFrame indexed by trading days (tz-naive ``DatetimeIndex``) with one column
        per ticker in the order of ``tickers``, prices in the fund currency. Days before a
        fund's first quote are NaN. Raises ``ValueError`` when a ticker has no data at all.
        """
        ...


class RateSource(Protocol):
    """Source of daily exchange rates of a foreign currency against PLN."""

    def daily_rate(self, currency: str, start: date, end: date) -> pd.Series:
        """PLN per one unit of ``currency`` from ``start`` to ``end`` (both inclusive).

        Returns a float Series indexed by publication days (tz-naive ``DatetimeIndex``),
        sorted ascending. Raises ``ValueError`` when the range has no rates.
        """
        ...
