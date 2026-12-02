"""Month-end market data set: fund prices in USD, the USD/PLN rate and returns in PLN."""

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from swd.model import ASSETS

RATE_COLUMN = "usdpln"
"""Column of ``MarketData.prices`` with PLN per 1 USD."""

PRICES_FILE = "prices.csv"
RETURNS_FILE = "returns.csv"


@dataclass(frozen=True)
class MarketData:
    """Month-end prices of the three asset classes and the USD/PLN rate.

    ``prices`` is indexed by consecutive month-end dates (index name ``date``) with the columns
    ``ASSETS`` (adjusted fund prices in USD) followed by ``RATE_COLUMN`` (PLN per 1 USD), at
    least two rows and no missing values. Raises ``ValueError`` otherwise.
    """

    prices: pd.DataFrame

    def __post_init__(self) -> None:
        columns = [*ASSETS, RATE_COLUMN]
        if list(self.prices.columns) != columns:
            raise ValueError(f"prices must have the columns {columns}")
        index = self.prices.index
        if not isinstance(index, pd.DatetimeIndex) or not index.is_month_end.all():
            raise ValueError("prices must be indexed by month-end dates")
        if len(index) < 2:
            raise ValueError("prices need at least two months")
        expected = pd.date_range(index[0], index[-1], freq="ME")
        if not index.equals(expected):
            raise ValueError("prices must cover consecutive months")
        if self.prices.isna().any().any():
            raise ValueError("prices must not contain missing values")

    def returns(self) -> pd.DataFrame:
        """Simple monthly returns in PLN in the format of ``load_returns``.

        A fund's price in PLN is its USD price times the USD/PLN rate, so the return of month
        ``t`` is ``P_t * K_t / (P_{t-1} * K_{t-1}) - 1``. The first month has no return and is
        dropped.
        """
        pln = self.prices[list(ASSETS)].mul(self.prices[RATE_COLUMN], axis=0)
        returns = pln.pct_change().iloc[1:]
        returns.index.name = "date"
        return returns

    def save(self, out_dir: str | Path) -> tuple[Path, Path]:
        """Write ``PRICES_FILE`` and ``RETURNS_FILE`` to ``out_dir`` (created if missing).

        Returns the paths of the prices and the returns file.
        """
        out_dir = Path(out_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        prices_path = out_dir / PRICES_FILE
        returns_path = out_dir / RETURNS_FILE
        self.prices.to_csv(prices_path, date_format="%Y-%m-%d")
        self.returns().to_csv(returns_path, date_format="%Y-%m-%d")
        return prices_path, returns_path

    @classmethod
    def load(cls, directory: str | Path) -> "MarketData":
        """Read ``PRICES_FILE`` written by ``save`` from ``directory``."""
        prices = pd.read_csv(Path(directory) / PRICES_FILE, index_col="date", parse_dates=True)
        prices.index.name = "date"
        return cls(prices.astype(float))
