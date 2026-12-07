"""Invariants that every simulated history must satisfy, checked over many return paths."""

from collections.abc import Callable, Iterable

import numpy as np
import pandas as pd

from swd.metrics import Evaluator
from swd.model import ASSETS, Params, Rule
from swd.results import History
from swd.rules import make_rule
from swd.simulate import PortfolioSimulator, Simulator

TOLERANCE = 1e-9
"""Absolute tolerance of the invariant checks, in PLN or as a fraction."""

BALANCE_TOLERANCE = 1e-6
"""Absolute tolerance of the monthly money balance (``cash_balance``), in PLN."""

BUY_ONLY_RULES: frozenset[Rule] = frozenset({Rule.A0, Rule.A3})
"""Rules that never sell, so they never pay tax on realized gains."""

INVARIANTS: dict[str, str] = {
    "cash_non_negative": "cash >= 0 in every month",
    "value_non_negative": "value >= 0 in every month",
    "net_value_at_most_value": "net_value <= value in every month",
    "weights_sum_to_one": "ETF weights sum to 1 in every month with something invested",
    "flows_non_negative": "trades, tax and commission >= 0 in every month",
    "no_tax_without_sales": "rules A0 and A3 pay no tax",
    "drawdown_in_unit_interval": "K2 lies in [0, 1]",
    "cash_balance": "no money appears or disappears between months except contributions, "
    "returns, commissions and tax",
}
"""Names of the checked invariants and their meaning."""


def money_balance(history: History, params: Params, returns: pd.DataFrame) -> pd.Series:
    """Money created (positive) or lost (negative) in each month of ``history``, in PLN.

    ``returns`` are the returns the history was simulated on. Undoing the month's returns on
    the ETF holdings gives their value right after the month's trades, which together with
    the cash must equal the value at the end of the previous month plus the contribution
    ``c_t`` minus the commission and tax paid in the month:
    ``sum_j w_{t,j} (value_t - cash_t) / (1 + r_{t,j}) + cash_t
    = value_{t-1} + c_t - commission_t - tax_t``, with ``value_{-1} = 0``. Returns the left
    side minus the right side, a Series indexed like ``history.frame``.
    """
    frame = history.frame
    value = frame["value"].to_numpy(dtype=float)
    cash = frame["cash"].to_numpy(dtype=float)
    weights = frame[[f"w_{asset}" for asset in ASSETS]].to_numpy(dtype=float)
    growth = 1.0 + returns[list(ASSETS)].to_numpy(dtype=float)
    with np.errstate(divide="ignore", invalid="ignore"):
        traded = np.where(weights > 0, weights * (value - cash)[:, None] / growth, 0.0)
    after_trades = traded.sum(axis=1) + cash
    previous = np.concatenate([[0.0], value[:-1]])
    contributions = Evaluator(params).contributions(len(frame))
    costs = frame["commission"].to_numpy(dtype=float) + frame["tax"].to_numpy(dtype=float)
    balance = after_trades - (previous + contributions - costs)
    return pd.Series(balance, index=frame.index, name="balance")


def check_history(history: History, params: Params, returns: pd.DataFrame) -> dict[str, bool]:
    """Whether ``history`` simulated with ``params`` on ``returns`` satisfies ``INVARIANTS``.

    Returns a dict keyed like ``INVARIANTS``, ``True`` when the invariant holds in every month
    within ``TOLERANCE`` (``BALANCE_TOLERANCE`` for ``cash_balance``, see ``money_balance``).
    """
    frame = history.frame
    weights = frame[[f"w_{asset}" for asset in ASSETS]].to_numpy(dtype=float)
    invested = weights.sum(axis=1) > 0
    drawdown = Evaluator(params).max_drawdown(history)
    return {
        "cash_non_negative": bool((frame["cash"] >= -TOLERANCE).all()),
        "value_non_negative": bool((frame["value"] >= -TOLERANCE).all()),
        "net_value_at_most_value": bool((frame["net_value"] <= frame["value"] + TOLERANCE).all()),
        "weights_sum_to_one": bool(
            np.all(np.abs(weights[invested].sum(axis=1) - 1.0) <= TOLERANCE)
        ),
        "flows_non_negative": bool(
            (frame[["trades", "tax", "commission"]] >= -TOLERANCE).all().all()
        ),
        "no_tax_without_sales": history.rule not in BUY_ONLY_RULES
        or bool((frame["tax"] <= TOLERANCE).all()),
        "drawdown_in_unit_interval": bool(-TOLERANCE <= drawdown <= 1.0 + TOLERANCE),
        "cash_balance": bool(
            (money_balance(history, params, returns).abs() <= BALANCE_TOLERANCE).all()
        ),
    }


class InvariantAudit:
    """Checks ``INVARIANTS`` for every rule on every return path.

    Attributes:
        params: parameters of the simulations.
        simulator: simulator built from ``params`` (``PortfolioSimulator`` by default).
    """

    def __init__(
        self,
        params: Params,
        simulator: Callable[[Params], Simulator] = PortfolioSimulator,
    ) -> None:
        self.params = params
        self.simulator = simulator(params)

    def run(self, paths: list[pd.DataFrame], rules: Iterable[Rule] = tuple(Rule)) -> pd.DataFrame:
        """Number of paths that break each invariant, per rule.

        ``paths`` are return sequences in the format of ``swd.data.load_returns``, e.g. from
        ``MonteCarlo.paths``. Returns a DataFrame indexed by the names of ``INVARIANTS`` with
        one column per rule code, holding the number of violating paths (all zero when the
        simulator is correct).
        """
        counts = {}
        for code in rules:
            rule = make_rule(code, self.params)
            broken = dict.fromkeys(INVARIANTS, 0)
            for path in paths:
                history = self.simulator.run(path, rule)
                for name, holds in check_history(history, self.params, path).items():
                    broken[name] += not holds
            counts[Rule(code).value] = broken
        table = pd.DataFrame(counts)
        table.index.name = "invariant"
        return table
