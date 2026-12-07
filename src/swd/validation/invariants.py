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
}
"""Names of the checked invariants and their meaning."""


def check_history(history: History, params: Params) -> dict[str, bool]:
    """Whether ``history`` simulated with ``params`` satisfies each of ``INVARIANTS``.

    Returns a dict keyed like ``INVARIANTS``, ``True`` when the invariant holds in every month
    within ``TOLERANCE``.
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
                for name, holds in check_history(
                    self.simulator.run(path, rule), self.params
                ).items():
                    broken[name] += not holds
            counts[Rule(code).value] = broken
        table = pd.DataFrame(counts)
        table.index.name = "invariant"
        return table
