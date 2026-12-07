"""Independent reference implementation of rules A0-A3 without costs, for engine validation."""

import dataclasses
from collections.abc import Callable

import numpy as np
import pandas as pd

from swd.model import ASSETS, Params, Rule
from swd.results import HISTORY_COLUMNS, History
from swd.rules import RebalancingRule, make_rule
from swd.simulate import PortfolioSimulator, Simulator

_TRADE_EPS = 1e-9


def zero_cost(params: Params) -> Params:
    """Copy of ``params`` without commissions, minimum trade amount and tax."""
    return dataclasses.replace(
        params, commission_rate=0.0, commission_min=0.0, min_trade=0.0, tax_rate=0.0
    )


class ReferenceSimulator:
    """Minimal ``Simulator`` without commissions, minimum trade amount and tax.

    Written separately from ``swd.rules`` and ``swd.simulate`` so that it can check them: it
    reads only the rule's ``code`` and decides the trades itself. The state is the number of
    units of each asset class, priced by a price index that starts at 1 and compounds the
    monthly returns. At the start of month ``t`` the contribution ``c`` (the initial capital
    in the first month) is invested at the prices of the end of month ``t - 1``:

    - A0: buy ``c * w*``,
    - A1: in January, when something is held, trade all holdings plus ``c`` to the target
      weights ``w*``, otherwise buy ``c * w*``,
    - A2: when something is held and ``max_j |w_j - w*_j| > delta``, trade to the target
      weights, otherwise buy ``c * w*``,
    - A3: when something is held, buy ``c`` of the class with the largest ``w*_j - w_j``,
      otherwise buy ``c * w*``.

    All cash is invested every month, so ``cash``, ``tax`` and ``commission`` are zero and
    ``net_value`` equals ``value``. ``trades`` counts the classes with a nonzero trade.
    Raises ``ValueError`` when ``params`` has commissions, a minimum trade amount or tax.
    """

    def __init__(self, params: Params) -> None:
        if zero_cost(params) != params:
            raise ValueError("ReferenceSimulator needs params without costs and tax")
        self.params = params

    def run(self, returns: pd.DataFrame, rule: RebalancingRule) -> History:
        """Simulate the rule with the code of ``rule`` over ``returns``."""
        p = self.params
        code = Rule(rule.code)
        target = np.asarray(p.target_weights, dtype=float)
        growth = 1.0 + returns[list(ASSETS)].to_numpy(dtype=float)
        prices = np.ones(len(ASSETS))
        units = np.zeros(len(ASSETS))
        rows = np.zeros((len(returns), len(HISTORY_COLUMNS)))
        for t, date in enumerate(returns.index):
            contribution = p.initial_capital if t == 0 else p.monthly_contribution
            held = units * prices
            trades = self._trades(code, date, held, target, contribution)
            units = units + trades / prices
            prices = prices * growth[t]
            held = units * prices
            value = held.sum()
            weights = held / value if value > 0 else np.zeros(len(ASSETS))
            count = int(np.count_nonzero(np.abs(trades) > _TRADE_EPS))
            rows[t] = [value, value, 0.0, *weights, count, 0.0, 0.0]
        frame = pd.DataFrame(rows, index=returns.index, columns=list(HISTORY_COLUMNS))
        frame["trades"] = frame["trades"].astype(int)
        return History(rule=code, frame=frame)

    def _trades(
        self,
        code: Rule,
        date: pd.Timestamp,
        held: np.ndarray,
        target: np.ndarray,
        contribution: float,
    ) -> np.ndarray:
        invested = held.sum()
        if invested <= 0:
            return contribution * target
        weights = held / invested
        if code == Rule.A3:
            trades = np.zeros(len(ASSETS))
            if contribution > 0:
                trades[int(np.argmax(target - weights))] = contribution
            return trades
        rebalance = (code == Rule.A1 and date.month == 1) or (
            code == Rule.A2 and np.abs(weights - target).max() > self.params.delta
        )
        if rebalance:
            return (invested + contribution) * target - held
        return contribution * target


def reference_gaps(
    returns: pd.DataFrame,
    params: Params,
    simulator: Callable[[Params], Simulator] = PortfolioSimulator,
) -> pd.DataFrame:
    """Differences between a simulator and ``ReferenceSimulator`` without costs.

    ``simulator`` builds the tested simulator from parameters. Both simulators run every rule
    A0-A3 over ``returns`` with ``zero_cost(params)``. Returns a DataFrame indexed by rule
    code with the columns ``max_abs_value`` (largest absolute
    difference of the monthly ``value`` in PLN), ``max_rel_value`` (the same relative to the
    reference value), ``max_abs_weight`` (largest absolute difference of a weight),
    ``trade_count_diff`` (difference of the total number of trades) and
    ``reference_trades`` (total number of trades of the reference).
    """
    params = zero_cost(params)
    reference = ReferenceSimulator(params)
    tested = simulator(params)
    weights = [f"w_{asset}" for asset in ASSETS]
    rows = {}
    for code in Rule:
        rule = make_rule(code, params)
        expected = reference.run(returns, rule).frame
        actual = tested.run(returns, rule).frame
        gap = (actual["value"] - expected["value"]).abs()
        rows[code.value] = {
            "max_abs_value": float(gap.max()),
            "max_rel_value": float((gap / expected["value"]).max()),
            "max_abs_weight": float((actual[weights] - expected[weights]).abs().to_numpy().max()),
            "trade_count_diff": int(actual["trades"].sum() - expected["trades"].sum()),
            "reference_trades": int(expected["trades"].sum()),
        }
    table = pd.DataFrame.from_dict(rows, orient="index")
    table.index.name = "rule"
    return table
