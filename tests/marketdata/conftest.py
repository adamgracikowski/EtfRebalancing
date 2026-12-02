"""Fake market data sources with deterministic daily series, no network access."""

from datetime import date

import numpy as np
import pandas as pd
import pytest


class FakePrices:
    """``PriceSource`` serving a fixed DataFrame of daily closes and recording the requests."""

    def __init__(self, daily: pd.DataFrame) -> None:
        self.daily = daily
        self.calls: list[tuple[list[str], date, date]] = []

    def daily_close(self, tickers: list[str], start: date, end: date) -> pd.DataFrame:
        self.calls.append((list(tickers), start, end))
        window = self.daily.loc[pd.Timestamp(start) : pd.Timestamp(end), tickers]
        return window.dropna(how="all")


class FakeRates:
    """``RateSource`` serving a fixed Series of daily rates and recording the requests."""

    def __init__(self, daily: pd.Series) -> None:
        self.daily = daily
        self.calls: list[tuple[str, date, date]] = []

    def daily_rate(self, currency: str, start: date, end: date) -> pd.Series:
        self.calls.append((currency, start, end))
        return self.daily.loc[pd.Timestamp(start) : pd.Timestamp(end)]


def business_days(start: str, end: str) -> pd.DatetimeIndex:
    return pd.bdate_range(start, end, name="date")


@pytest.fixture
def daily_prices() -> pd.DataFrame:
    """Business-day closes of three tickers growing 1% a month. GLD starts on 2020-03-18."""
    days = business_days("2020-01-01", "2020-12-31")
    growth = 1.01 ** ((days - days[0]).days / 30)
    frame = pd.DataFrame(
        {"IOO": 10.0 * growth, "AGG": 50.0 * growth, "GLD": 40.0 * growth}, index=days
    )
    frame.loc[frame.index < "2020-03-18", "GLD"] = float("nan")
    return frame


@pytest.fixture
def daily_rates() -> pd.Series:
    """Business-day USD/PLN rates rising linearly from 3.80."""
    days = business_days("2019-12-01", "2020-12-31")
    return pd.Series(3.8 + 0.001 * np.arange(len(days)), index=days, name="usd")
