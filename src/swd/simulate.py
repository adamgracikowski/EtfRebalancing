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

        ``returns`` has the format of ``swd.data.load_returns``. At the start of each month the
        contribution (``initial_capital`` in the first month, ``monthly_contribution``
        afterwards) is added to the cash held, the rule proposes trades for that cash, and the
        simulator executes them. Trades below ``Params.min_trade`` are not executed and their
        amount stays as cash, which earns no interest, until later purchases use it. Then the
        month's returns apply to the ETF holdings. Row ``t`` of the resulting ``History.frame``
        is the state at the end of month ``t``.
        """
        ...


class StubSimulator:
    """Stub of ``Simulator``: executes all of the rule's trades without commissions, tax or
    minimum trade amount, so ``cash`` stays zero, ``net_value`` equals ``value`` and ``tax``
    and ``commission`` are zero.
    """

    def __init__(self, params: Params) -> None:
        self.params = params

    def run(self, returns: pd.DataFrame, rule: RebalancingRule) -> History:
        """Simulate ``rule`` over ``returns`` as described in ``Simulator.run``."""
        target = np.asarray(self.params.target_weights, dtype=float)
        growth = 1.0 + returns[list(ASSETS)].to_numpy()
        values = np.zeros(len(ASSETS))
        cash = 0.0
        rows = np.zeros((len(returns), len(HISTORY_COLUMNS)))
        for t, date in enumerate(returns.index):
            if t == 0:
                cash += self.params.initial_capital
            else:
                cash += self.params.monthly_contribution
            trades = rule.target_trades(date, values, target, cash)
            cash = max(cash - trades.sum(), 0.0)
            values = (values + trades) * growth[t]
            invested = values.sum()
            weights = values / invested if invested > 0 else np.zeros(len(ASSETS))
            count = np.count_nonzero(np.abs(trades) > 1e-9)
            total = invested + cash
            rows[t] = [total, total, cash, *weights, count, 0.0, 0.0]
        frame = pd.DataFrame(rows, index=returns.index, columns=list(HISTORY_COLUMNS))
        frame["trades"] = frame["trades"].astype(int)
        return History(rule=rule.code, frame=frame)
