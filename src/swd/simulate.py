"""Portfolio simulation contract and its stub implementation."""

from typing import Protocol, runtime_checkable

import numpy as np
import pandas as pd

from swd.model import ASSETS, Params
from swd.results import HISTORY_COLUMNS, History
from swd.rules import RebalancingRule


@runtime_checkable
class Simulator(Protocol):
    """Runs one rule over one sequence of monthly returns.

    Implementations are configured with ``Params`` in the constructor.
    """

    def run(self, returns: pd.DataFrame, rule: RebalancingRule) -> History:
        """Simulate the portfolio month by month over all rows of ``returns``.

        ``returns`` has the format of ``swd.data.load_returns``. In each month the contribution
        (``initial_capital`` in the first month, ``monthly_contribution`` afterwards) is paid
        and the rule's trades are executed at the start of the month, then the month's returns
        apply. Row ``t`` of the resulting ``History.frame`` is the state at the end of month
        ``t``.
        """
        ...


class StubSimulator:
    """Stub of ``Simulator``: executes the rule's trades without commissions, tax or minimum
    trade amount, so ``net_value`` equals ``value`` and ``tax`` and ``commission`` are zero.
    """

    def __init__(self, params: Params) -> None:
        self.params = params

    def run(self, returns: pd.DataFrame, rule: RebalancingRule) -> History:
        """Simulate ``rule`` over ``returns`` as described in ``Simulator.run``."""
        target = np.asarray(self.params.target_weights, dtype=float)
        growth = 1.0 + returns[list(ASSETS)].to_numpy()
        values = np.zeros(len(ASSETS))
        rows = np.zeros((len(returns), len(HISTORY_COLUMNS)))
        for t, date in enumerate(returns.index):
            if t == 0:
                contribution = self.params.initial_capital
            else:
                contribution = self.params.monthly_contribution
            trades = rule.target_trades(date, values, target, contribution)
            values = (values + trades) * growth[t]
            total = values.sum()
            weights = values / total if total > 0 else np.zeros(len(ASSETS))
            count = np.count_nonzero(np.abs(trades) > 1e-9)
            rows[t] = [total, total, *weights, count, 0.0, 0.0]
        frame = pd.DataFrame(rows, index=returns.index, columns=list(HISTORY_COLUMNS))
        frame["trades"] = frame["trades"].astype(int)
        return History(rule=rule.code, frame=frame)
