"""Rebalancing rules A0-A3 as interchangeable strategies used by the simulator.

A rule only decides the intended trade amounts in a month. Commissions, tax, the minimum
trade amount and the portfolio state (units, cost basis) are handled by the simulator, the
same way for every rule.
"""

from typing import Protocol, runtime_checkable

import numpy as np
import pandas as pd

from swd.model import Params, Rule


@runtime_checkable
class RebalancingRule(Protocol):
    """Strategy deciding the trades of one month.

    Attributes:
        code: code of the alternative (A0-A3).
    """

    code: Rule

    def target_trades(
        self,
        date: pd.Timestamp,
        values: np.ndarray,
        target_weights: np.ndarray,
        cash: float,
    ) -> np.ndarray:
        """Return the intended trade amount per asset class for the month starting at ``date``.

        Arrays follow the ``ASSETS`` order. ``values`` holds the current value of each class in
        PLN (all zeros before the first purchase). ``cash`` is the cash available for purchases:
        cash held from earlier months plus this month's contribution (the initial capital in
        the first month). The result holds amounts in PLN, positive for purchases and negative
        for sales. Its sum equals ``cash``: the rule intends to invest all available cash. The
        simulator may execute less (e.g. it skips trades below the minimum trade amount), and
        the rest stays as cash.
        """
        ...


def _to_target(values: np.ndarray, target_weights: np.ndarray, cash: float) -> np.ndarray:
    total = values.sum() + cash
    return total * target_weights - values


class BuyAndHold:
    """A0: no sales, every contribution is split by the target weights."""

    code = Rule.A0

    def rebalances(
        self,
        date: pd.Timestamp,
        values: np.ndarray,
        target_weights: np.ndarray,
    ) -> bool:
        return False

    def target_trades(self, date, values, target_weights, cash):
        return cash * target_weights


class Calendar:
    """A1: once a year, in January, trade back to the target weights.

    In other months (and for the initial purchase) available cash is invested by the target
    weights without sales.
    """

    code = Rule.A1

    def rebalances(
        self,
        date: pd.Timestamp,
        values: np.ndarray,
        target_weights: np.ndarray,
    ) -> bool:
        return bool(values.sum() > 0 and date.month == 1)

    def target_trades(
        self,
        date: pd.Timestamp,
        values: np.ndarray,
        target_weights: np.ndarray,
        cash: float,
    ) -> np.ndarray:
        if self.rebalances(date, values, target_weights):
            return _to_target(values, target_weights, cash)
        return cash * target_weights


class Threshold:
    """A2: trade back to the target weights when any weight deviates by more than ``delta``.

    When the maximum weight drift does not exceed ``delta`` (or for the initial purchase),
    available cash is invested by the target weights without sales.
    """

    code = Rule.A2

    def __init__(self, delta: float = 0.05) -> None:
        if not 0 < delta < 1:
            raise ValueError("delta must be in (0, 1)")
        self.delta = delta

    def rebalances(
        self,
        date: pd.Timestamp,
        values: np.ndarray,
        target_weights: np.ndarray,
    ) -> bool:
        invested = values.sum()
        if invested <= 0:
            return False
        drift = float(np.abs(values / invested - target_weights).max())
        return drift > self.delta + 1e-12

    def target_trades(
        self,
        date: pd.Timestamp,
        values: np.ndarray,
        target_weights: np.ndarray,
        cash: float,
    ) -> np.ndarray:
        if self.rebalances(date, values, target_weights):
            return _to_target(values, target_weights, cash)
        return cash * target_weights


class CashFlow:
    """A3: no sales, the whole contribution goes to the most underweight class.

    For the initial purchase (``values.sum() == 0``), available cash is invested by the target
    weights.
    """

    code = Rule.A3

    def rebalances(
        self,
        date: pd.Timestamp,
        values: np.ndarray,
        target_weights: np.ndarray,
    ) -> bool:
        return False

    def target_trades(
        self,
        date: pd.Timestamp,
        values: np.ndarray,
        target_weights: np.ndarray,
        cash: float,
    ) -> np.ndarray:
        invested = values.sum()
        if invested <= 0:
            return cash * target_weights
        trades = np.zeros_like(target_weights, dtype=float)
        if cash > 0:
            most_underweight = int(np.argmax(target_weights - values / invested))
            trades[most_underweight] = cash
        return trades


def make_rule(code: Rule | str, params: Params) -> RebalancingRule:
    """Build the rule object for a code, configured from ``params`` (``delta`` for A2)."""
    match Rule(code):
        case Rule.A0:
            return BuyAndHold()
        case Rule.A1:
            return Calendar()
        case Rule.A2:
            return Threshold(params.delta)
        case Rule.A3:
            return CashFlow()
