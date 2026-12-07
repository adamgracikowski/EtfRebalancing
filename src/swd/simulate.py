"""Portfolio simulation contract, stub and tax-aware implementation."""

from typing import Protocol, runtime_checkable

import numpy as np
import pandas as pd

from swd.model import ASSETS, Params
from swd.results import HISTORY_COLUMNS, History
from swd.rules import RebalancingRule

_EPS = 1e-9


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


class PortfolioSimulator:
    """Tax- and cost-aware implementation of ``Simulator``.

    Tracks the market value and average-cost tax basis of each asset class plus uninvested
    cash (free cash and per-class earmarked cash from skipped purchases below
    ``Params.min_trade``). Each month adds the contribution to free cash, asks the rule for
    intended trades (pooling and clearing earmarks in months that rebalance to target weights,
    or adding each class's earmarked cash to its new purchase otherwise), executes sales
    before purchases while earmarking purchases below ``Params.min_trade`` for the same class,
    charges broker commissions and capital gains tax on realized gains, and applies the
    month's returns to the ETF holdings. ``net_value`` deducts the tax a full liquidation at
    the end of the month would cost (per asset class, without loss offsetting).
    """

    def __init__(self, params: Params) -> None:
        self.params = params

    def run(self, returns: pd.DataFrame, rule: RebalancingRule) -> History:
        """Simulate ``rule`` over ``returns`` as described in ``Simulator.run``."""
        p = self.params
        target = np.asarray(p.target_weights, dtype=float)
        growth = 1.0 + returns[list(ASSETS)].to_numpy(dtype=float)
        n_assets = len(ASSETS)
        n_months = len(returns)

        initial_capital = p.initial_capital
        monthly_contribution = p.monthly_contribution
        comm_rate = p.commission_rate
        comm_min = p.commission_min
        tax_rate = p.tax_rate
        has_comm = comm_rate > 0.0 or comm_min > 0.0
        trade_floor = max(p.min_trade, _EPS)

        values = np.zeros(n_assets, dtype=float)
        cost_basis = np.zeros(n_assets, dtype=float)
        earmarked = np.zeros(n_assets, dtype=float)
        cash = 0.0
        rows = np.zeros((n_months, len(HISTORY_COLUMNS)), dtype=float)

        for t, date in enumerate(returns.index):
            cash += initial_capital if t == 0 else monthly_contribution

            if hasattr(rule, "rebalances"):
                rebalancing = rule.rebalances(date, values, target)
            elif earmarked.sum() > _EPS and values.sum() > 0.0:
                pooled = cash + float(earmarked.sum())
                probe = rule.target_trades(date, values, target, pooled)
                rebalancing = np.allclose(probe, (values.sum() + pooled) * target - values)
            else:
                rebalancing = False

            if rebalancing:
                cash += float(earmarked.sum())
                earmarked.fill(0.0)
                intended = np.asarray(rule.target_trades(date, values, target, cash), dtype=float)
            else:
                intended_new = np.asarray(
                    rule.target_trades(date, values, target, cash), dtype=float
                )
                intended = intended_new + earmarked
                cash += float(earmarked.sum())
                earmarked.fill(0.0)

            month_trades = 0
            month_tax = 0.0
            month_comm = 0.0

            # 1. Execute sales first so net proceeds can fund purchases in the same month.
            for j in range(n_assets):
                trade = float(intended[j])
                if trade >= 0.0:
                    continue
                current_val = float(values[j])
                sale = min(-trade, current_val)
                if sale < trade_floor or current_val <= 0.0:
                    continue
                cost_sold = float(cost_basis[j]) * (sale / current_val)
                gain = max(sale - cost_sold, 0.0)
                tax = tax_rate * gain
                comm = max(sale * comm_rate, comm_min) if has_comm else 0.0
                if comm + tax > sale:
                    comm = min(comm, sale)
                    tax = min(tax, sale - comm)
                values[j] = max(current_val - sale, 0.0)
                cost_basis[j] = max(float(cost_basis[j]) - cost_sold, 0.0)
                cash += sale - comm - tax
                month_trades += 1
                month_tax += tax
                month_comm += comm

            # 2. Execute purchases within available cash; skipped shares stay earmarked per class.
            pos_intended = np.maximum(intended, 0.0)
            pos_sum = float(pos_intended.sum())
            if pos_sum > _EPS and cash > 0.0:
                scale = min(1.0, cash / pos_sum)
                allocated = 0.0
                for j in range(n_assets):
                    gross = float(pos_intended[j]) * scale
                    if gross <= 0.0:
                        continue
                    if gross < trade_floor:
                        earmarked[j] += gross
                        allocated += gross
                        continue
                    if has_comm:
                        invested = min(gross / (1.0 + comm_rate), gross - comm_min)
                        if invested <= 0.0:
                            earmarked[j] += gross
                            allocated += gross
                            continue
                        comm = gross - invested
                    else:
                        invested = gross
                        comm = 0.0
                    values[j] += invested
                    cost_basis[j] += invested
                    allocated += invested + comm
                    month_trades += 1
                    month_comm += comm
                cash = max(cash - allocated, 0.0)

            # 3. Apply monthly returns to ETF holdings (cash earns no interest).
            values = values * growth[t]
            invested_total = float(values.sum())
            total_cash = cash + float(earmarked.sum())
            total = invested_total + total_cash
            if tax_rate > 0.0:
                liquidation_tax = tax_rate * float(np.maximum(values - cost_basis, 0.0).sum())
            else:
                liquidation_tax = 0.0
            net_value = total - liquidation_tax
            weights = values / invested_total if invested_total > 0.0 else np.zeros(n_assets)
            rows[t] = [
                total,
                net_value,
                total_cash,
                *weights,
                month_trades,
                month_tax,
                month_comm,
            ]

        frame = pd.DataFrame(rows, index=returns.index, columns=list(HISTORY_COLUMNS))
        frame["trades"] = frame["trades"].astype(int)
        return History(rule=rule.code, frame=frame)
