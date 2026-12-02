"""Monthly returns of the three asset classes: loading from CSV and a synthetic generator."""

from pathlib import Path

import numpy as np
import pandas as pd

from swd.model import ASSETS

DEFAULT_RETURNS_PATH = Path("data/returns.csv")

# Illustrative annual mean and volatility per asset class, not estimated from market data.
_SYNTHETIC_ANNUAL = {"stocks": (0.07, 0.15), "bonds": (0.03, 0.05), "gold": (0.05, 0.15)}


def load_returns(path: str | Path = DEFAULT_RETURNS_PATH) -> pd.DataFrame:
    """Read monthly returns from a CSV file with the columns ``date,stocks,bonds,gold``.

    Returns a DataFrame indexed by month-end dates (index name ``date``) with the columns
    ``ASSETS`` holding simple monthly returns in PLN as decimal fractions.
    Raises ``ValueError`` when an asset column is missing.
    """
    frame = pd.read_csv(path, index_col="date", parse_dates=True)
    missing = [asset for asset in ASSETS if asset not in frame.columns]
    if missing:
        raise ValueError(f"returns file {path} lacks columns: {', '.join(missing)}")
    frame = frame[list(ASSETS)].astype(float)
    frame.index.name = "date"
    return frame


def synthetic_returns(months: int = 264, seed: int = 42, start: str = "2005-01-31") -> pd.DataFrame:
    """Generate independent normal monthly returns in the format of ``load_returns``.

    Stand-in for market data in tests and in the application while ``data/returns.csv`` does
    not exist. Means and volatilities are illustrative values, not estimated from data.
    The result is the same for the same ``months``, ``seed`` and ``start``.
    """
    rng = np.random.default_rng(seed)
    dates = pd.date_range(start, periods=months, freq="ME", name="date")
    columns = {}
    for asset in ASSETS:
        mean, vol = _SYNTHETIC_ANNUAL[asset]
        columns[asset] = rng.normal(mean / 12, vol / np.sqrt(12), size=months)
    return pd.DataFrame(columns, index=dates)
