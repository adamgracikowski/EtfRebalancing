from datetime import date, timedelta

import pandas as pd
import pytest
from conftest import FakePrices, FakeRates

from swd import ASSETS
from swd.marketdata import RATE_COLUMN, TICKERS, MarketDataBuilder


def build(daily_prices, daily_rates, **kwargs):
    prices, rates = FakePrices(daily_prices), FakeRates(daily_rates)
    data = MarketDataBuilder(prices, rates).build(**kwargs)
    return data, prices, rates


def test_build_starts_at_first_month_with_all_funds(daily_prices, daily_rates):
    data, prices, rates = build(daily_prices, daily_rates, end=date(2020, 12, 31))
    frame = data.prices
    assert list(frame.columns) == [*ASSETS, RATE_COLUMN]
    assert frame.index[0] == pd.Timestamp("2020-03-31")  # GLD starts on 2020-03-18
    assert frame.index[-1] == pd.Timestamp("2020-12-31")
    assert prices.calls[0][0] == list(TICKERS.values())
    assert frame.loc["2020-03-31", "stocks"] == daily_prices.loc["2020-03-31", "IOO"]
    assert frame.loc["2020-03-31", RATE_COLUMN] == daily_rates.loc["2020-03-31"]
    currency, rate_start, _ = rates.calls[0]
    assert currency == "USD"
    assert rate_start <= date(2020, 3, 31) - timedelta(days=7)


def test_build_respects_start_and_drops_partial_last_month(daily_prices, daily_rates):
    data, prices, _ = build(
        daily_prices, daily_rates, start=date(2020, 5, 31), end=date(2020, 11, 15)
    )
    assert data.prices.index[0] == pd.Timestamp("2020-05-31")
    assert data.prices.index[-1] == pd.Timestamp("2020-10-31")
    assert prices.calls[0][1] == date(2020, 5, 1)


def test_build_clamps_end_to_last_complete_month(daily_prices, daily_rates):
    up_to_today = daily_prices.loc[:"2020-12-24"]
    builder = MarketDataBuilder(
        FakePrices(up_to_today), FakeRates(daily_rates), today=lambda: date(2020, 12, 24)
    )
    data = builder.build(end=date(2020, 12, 31))
    assert data.prices.index[-1] == pd.Timestamp("2020-11-30")


def test_build_rejects_month_without_price(daily_prices, daily_rates):
    gap = (daily_prices.index >= "2020-06-01") & (daily_prices.index <= "2020-06-30")
    daily_prices.loc[gap, "AGG"] = float("nan")
    with pytest.raises(ValueError, match="2020-06"):
        build(daily_prices, daily_rates, end=date(2020, 12, 31))


def test_build_rejects_stale_rate(daily_prices, daily_rates):
    rates = daily_rates.loc[(daily_rates.index < "2020-08-10") | (daily_rates.index > "2020-09-30")]
    with pytest.raises(ValueError, match="2020-09"):
        build(daily_prices, rates, end=date(2020, 12, 31))


def test_builder_rejects_incomplete_tickers(daily_prices, daily_rates):
    with pytest.raises(ValueError):
        MarketDataBuilder(
            FakePrices(daily_prices), FakeRates(daily_rates), tickers={"stocks": "IOO"}
        )
