"""Checks of the market data files committed in ``data/``."""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from swd import ASSETS, load_returns
from swd.marketdata import RETURNS_FILE, MarketData

DATA_DIR = Path(__file__).resolve().parents[2] / "data"


@pytest.fixture(scope="module")
def returns() -> pd.DataFrame:
    return load_returns(DATA_DIR / RETURNS_FILE)


def test_returns_cover_consecutive_months_without_gaps(returns):
    assert list(returns.columns) == list(ASSETS)
    expected = pd.date_range(returns.index[0], returns.index[-1], freq="ME")
    assert returns.index.equals(expected)
    assert returns.notna().all().all()


def test_returns_cover_financial_crisis(returns):
    assert returns.index[0] <= pd.Timestamp("2008-01-31")
    assert returns.index[-1] >= pd.Timestamp("2009-12-31")


def test_returns_match_prices(returns):
    data = MarketData.load(DATA_DIR)
    assert data.prices.index[1:].equals(returns.index)
    assert np.allclose(data.returns().to_numpy(), returns.to_numpy())
