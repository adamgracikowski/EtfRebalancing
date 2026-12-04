"""Result types passed between the simulation, metrics, AHP and application layers."""

from dataclasses import asdict, dataclass

import pandas as pd

from swd.model import ASSETS, Rule

HISTORY_COLUMNS: tuple[str, ...] = (
    "value",
    "net_value",
    "cash",
    *(f"w_{asset}" for asset in ASSETS),
    "trades",
    "tax",
    "commission",
)
"""Columns of ``History.frame`` in a fixed order."""

PERCENTILES: dict[str, float] = {"p10": 0.10, "p50": 0.50, "p90": 0.90}
"""Percentiles reported across Monte Carlo paths, by column name."""

RANKING_STATISTICS: dict[str, str] = {"K1": "p50", "K2": "p50", "K3": "mean", "K4": "mean"}
"""Statistic across paths that enters the ranking for each criterion (median or mean)."""


def ranking_criteria(summary: pd.DataFrame) -> pd.Series:
    """Criteria K1-K4 picked from a ``VariantResult.summary()`` table by ``RANKING_STATISTICS``.

    Returns a Series indexed by ``K1``-``K4``.
    """
    return pd.Series({code: summary.at[code, stat] for code, stat in RANKING_STATISTICS.items()})


@dataclass(frozen=True, eq=False)
class History:
    """Month-by-month course of one portfolio under one rule.

    ``frame`` has one row per month (the index of the simulated returns, named ``date``) and
    the columns ``HISTORY_COLUMNS``:

    - ``value``: portfolio value in PLN at the end of the month, ETF holdings plus cash,
    - ``net_value``: value after the tax that liquidation at the end of the month would cost,
    - ``cash``: uninvested cash in PLN, e.g. contributions waiting for the minimum trade amount,
    - ``w_stocks``, ``w_bonds``, ``w_gold``: weights of the ETF holdings without cash, summing
      to 1 (all zero while nothing is invested),
    - ``trades``: number of executed purchases and sales in the month, including the initial
      purchase and purchases from contributions,
    - ``tax``, ``commission``: tax and commissions paid in the month, in PLN.
    """

    rule: Rule
    frame: pd.DataFrame

    @property
    def years(self) -> float:
        """Length of the history in years."""
        return len(self.frame) / 12


@dataclass(frozen=True)
class Metrics:
    """Criteria K1-K4 and informative measures of one history.

    Attributes:
        k1: final net value in PLN (maximized).
        k2: maximum drawdown as a fraction (minimized).
        k3: mean weight drift as a fraction (minimized).
        k4: trades per year (minimized).
        cagr: compound annual growth rate as a fraction (informative).
        sharpe: annualized Sharpe ratio (informative).
        tax: total tax paid in PLN (informative).
        commission: total commissions paid in PLN (informative).
    """

    k1: float
    k2: float
    k3: float
    k4: float
    cagr: float
    sharpe: float
    tax: float
    commission: float

    def criteria(self) -> dict[str, float]:
        """Criteria values keyed by code: ``{"K1": ..., "K2": ..., "K3": ..., "K4": ...}``."""
        return {"K1": self.k1, "K2": self.k2, "K3": self.k3, "K4": self.k4}

    def as_series(self) -> pd.Series:
        """All measures as a Series, criteria labelled ``K1``-``K4``, the rest by field name."""
        values = asdict(self)
        return pd.Series(
            {key.upper() if key.startswith("k") else key: v for key, v in values.items()}
        )


@dataclass(frozen=True, eq=False)
class VariantResult:
    """Results of one rule across all Monte Carlo paths.

    ``histories[i]`` and ``metrics[i]`` belong to path ``i``. All histories share one date index.
    """

    rule: Rule
    histories: list[History]
    metrics: list[Metrics]

    def summary(self) -> pd.DataFrame:
        """Percentiles and the mean of every measure across paths.

        Returns a DataFrame with one row per measure (``K1``-``K4``, ``cagr``, ``sharpe``,
        ``tax``, ``commission``) and the columns ``p10``, ``p50``, ``p90``, ``mean``.
        """
        table = pd.DataFrame([m.as_series() for m in self.metrics])
        result = table.quantile(list(PERCENTILES.values())).T
        result.columns = list(PERCENTILES)
        result["mean"] = table.mean()
        return result

    def criteria(self) -> pd.Series:
        """Criteria K1-K4 as they enter the ranking, by ``RANKING_STATISTICS``.

        K1 and K2 are medians across paths, K3 and K4 are means. Returns a Series indexed by
        ``K1``-``K4``.
        """
        return ranking_criteria(self.summary())

    def value_bands(self, column: str = "net_value") -> pd.DataFrame:
        """Percentiles of one ``History.frame`` column across paths, month by month.

        Returns a DataFrame indexed by date with the columns ``p10``, ``p50``, ``p90``.
        """
        paths = pd.concat([h.frame[column] for h in self.histories], axis=1)
        result = paths.quantile(list(PERCENTILES.values()), axis=1).T
        result.columns = list(PERCENTILES)
        return result

    def aggregate(self) -> "VariantSummary":
        """``summary()`` and ``value_bands()`` without the histories of all paths."""
        return VariantSummary(self.rule, self.summary(), self.value_bands())


@dataclass(frozen=True, eq=False)
class VariantSummary:
    """Aggregated results of one rule, small enough to cache and pass to the display layer.

    Attributes:
        rule: the rule.
        summary: ``VariantResult.summary()``, percentiles and means of every measure.
        value_bands: ``VariantResult.value_bands()``, percentiles of the net value by month.
    """

    rule: Rule
    summary: pd.DataFrame
    value_bands: pd.DataFrame

    def criteria(self) -> pd.Series:
        """Criteria K1-K4 as they enter the ranking (``ranking_criteria``)."""
        return ranking_criteria(self.summary)
