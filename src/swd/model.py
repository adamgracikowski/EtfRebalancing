"""Core domain types shared by all modules: asset classes, criteria, rule codes and parameters."""

import math
from dataclasses import dataclass
from enum import StrEnum

import pandas as pd

ASSETS: tuple[str, ...] = ("stocks", "bonds", "gold")
"""Asset classes in a fixed order. Return columns and weight tuples follow this order."""

CRITERIA: dict[str, str] = {"K1": "max", "K2": "min", "K3": "min", "K4": "min"}
"""Decision criteria K1-K4 and their direction (maximized or minimized).

K1: final net portfolio value (PLN), K2: maximum drawdown (fraction), K3: mean weight drift
(fraction), K4: trades per year.
"""


class Rule(StrEnum):
    """Code of a rebalancing alternative. Compares equal to its string, e.g. ``Rule.A1 == "A1"``.

    A0: buy and hold, A1: calendar (every January), A2: threshold +/- delta,
    A3: cash-flow rebalancing (contributions go to the most underweight class).
    """

    A0 = "A0"
    A1 = "A1"
    A2 = "A2"
    A3 = "A3"


@dataclass(frozen=True)
class Params:
    """Investor and market parameters of a simulation. Immutable, so it can be a cache key.

    All rates and weights are decimal fractions (0.19 = 19%), amounts are in PLN.

    Attributes:
        initial_capital: amount invested in the first month.
        monthly_contribution: amount added at the start of every following month.
        target_weights: target weight of each class in ``ASSETS`` order, summing to 1.
        horizon_years: investment horizon.
        commission_rate: broker commission as a fraction of the trade amount.
        commission_min: minimum commission per trade.
        min_trade: trades below this amount are skipped.
        tax_rate: capital gains tax (0.19 for a regular account, 0.0 for IKE).
        delta: threshold of rule A2, maximum allowed weight deviation.
        mdd_limit: investor's maximum drawdown limit, ``None`` when not set.
        risk_free_rate: annual risk-free rate for the Sharpe ratio. The default 0.035 is the
            time-weighted mean NBP reference rate over the months of the return data
            (December 2004 - November 2026, 3.45%), rounded to half a percentage point.
    """

    initial_capital: float = 100_000.0
    monthly_contribution: float = 1_000.0
    target_weights: tuple[float, ...] = (0.6, 0.3, 0.1)
    horizon_years: int = 15
    commission_rate: float = 0.0029
    commission_min: float = 5.0
    min_trade: float = 500.0
    tax_rate: float = 0.19
    delta: float = 0.05
    mdd_limit: float | None = 0.25
    risk_free_rate: float = 0.035

    def __post_init__(self) -> None:
        if len(self.target_weights) != len(ASSETS):
            raise ValueError(f"target_weights needs {len(ASSETS)} values, one per asset class")
        if any(w < 0 for w in self.target_weights):
            raise ValueError("target_weights must be non-negative")
        if not math.isclose(sum(self.target_weights), 1.0, abs_tol=1e-9):
            raise ValueError("target_weights must sum to 1")
        for name in (
            "initial_capital",
            "monthly_contribution",
            "commission_rate",
            "commission_min",
            "min_trade",
        ):
            if getattr(self, name) < 0:
                raise ValueError(f"{name} must be non-negative")
        if self.horizon_years <= 0:
            raise ValueError("horizon_years must be positive")
        if not 0 <= self.tax_rate <= 1:
            raise ValueError("tax_rate must be in [0, 1]")
        if not 0 < self.delta < 1:
            raise ValueError("delta must be in (0, 1)")
        if self.mdd_limit is not None and not 0 < self.mdd_limit <= 1:
            raise ValueError("mdd_limit must be in (0, 1] or None")

    @property
    def months(self) -> int:
        """Horizon in months."""
        return self.horizon_years * 12

    @property
    def weights(self) -> pd.Series:
        """Target weights as a Series indexed by ``ASSETS``."""
        return pd.Series(self.target_weights, index=list(ASSETS), dtype=float)
