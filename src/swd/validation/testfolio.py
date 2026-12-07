"""Backtests exported from the testfol.io portfolio calculator."""

import json
from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd

from swd.model import ASSETS

TESTFOLIO_DIR = Path("data/validation/testfolio")
"""Default directory of the export."""

HISTORY_FILE = "history.csv"
EVENTS_FILE = "events.json"

SINGLE_ASSET_RUNS: dict[str, str] = {
    "stocks": "single_ioo",
    "bonds": "single_agg",
    "gold": "single_gld",
}
"""Run of the export holding 100% of each asset class (fund IOO, AGG or GLD)."""


@dataclass(frozen=True, eq=False)
class TestfolioExport:
    """Daily portfolio values of several testfol.io backtests over the same trading days.

    Attributes:
        history: one row per trading day (index ``date``, the first row is the start date
            with the starting value) and one column per run, in USD.
        events: per run, ``rebalancing_dates`` and ``cashflow_dates`` (ISO dates of the
            trading days whose close executed a rebalance or a contribution).
    """

    __test__ = False  # not a pytest test class despite the name

    history: pd.DataFrame
    events: dict[str, dict] = field(default_factory=dict)

    @classmethod
    def load(cls, directory: str | Path = TESTFOLIO_DIR) -> "TestfolioExport":
        """Read ``HISTORY_FILE`` and ``EVENTS_FILE`` from ``directory``."""
        directory = Path(directory)
        history = pd.read_csv(directory / HISTORY_FILE, index_col="date", parse_dates=True)
        events = json.loads((directory / EVENTS_FILE).read_text(encoding="utf-8"))
        return cls(history.astype(float), events)

    def month_end(self) -> pd.DataFrame:
        """Values at the last trading day of each month, indexed by calendar month ends."""
        monthly = self.history.groupby(self.history.index.to_period("M")).last()
        monthly.index = monthly.index.to_timestamp(how="end").normalize()
        monthly.index.name = "date"
        return monthly

    def asset_returns(self, daily: bool = False) -> pd.DataFrame:
        """Returns of the single-asset runs in the format of ``swd.data.load_returns``.

        Monthly returns are indexed by calendar month ends (the first month is the one after
        the start date), daily returns by trading days.
        """
        values = self.history if daily else self.month_end()
        returns = values[list(SINGLE_ASSET_RUNS.values())].pct_change().iloc[1:]
        returns.columns = list(ASSETS)
        return returns

    def rebalancing_dates(self, run: str) -> list[pd.Timestamp]:
        """Trading days on which ``run`` traded back to its target weights."""
        return [pd.Timestamp(d) for d in self.events.get(run, {}).get("rebalancing_dates", [])]

    def cashflow_dates(self, run: str) -> list[pd.Timestamp]:
        """Trading days on which ``run`` received a contribution."""
        return [pd.Timestamp(d) for d in self.events.get(run, {}).get("cashflow_dates", [])]
