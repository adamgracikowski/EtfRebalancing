"""Comparison of the simulator with the testfol.io calculator, without costs and in USD.

The calculator works in USD, so the comparison uses fund returns in USD. It has three levels:

- data: monthly fund returns from ``data/prices.csv`` against the single-asset runs of the
  calculator,
- engine: ``PortfolioSimulator`` on the calculator's own fund returns against its portfolio
  runs, so that only the simulation logic can differ,
- end to end: the rules A0-A2 of the application on the returns from ``data/prices.csv``
  against the calculator's portfolio runs.
"""

import dataclasses
from collections.abc import Callable
from dataclasses import dataclass

import numpy as np
import pandas as pd

from swd.marketdata.dataset import MarketData
from swd.model import ASSETS, Params, Rule
from swd.results import History
from swd.rules import RebalancingRule, make_rule
from swd.simulate import PortfolioSimulator, Simulator
from swd.validation.reference import zero_cost
from swd.validation.testfolio import TestfolioExport


class CurrentWeightContributions:
    """Rule wrapper that invests contributions by the current weights of the holdings.

    The calculator's free plan splits a contribution by the weights the holdings have at that
    moment, while rules A0-A3 split it by the target weights. This wrapper keeps the
    rebalancing months of ``rule`` (via its ``rebalances`` method) and in all other months
    buys ``cash * values / sum(values)``. The initial purchase follows the target weights.
    It exists only to compare the simulation mechanics with the calculator.
    """

    def __init__(self, rule: RebalancingRule) -> None:
        self.rule = rule
        self.code = rule.code

    def rebalances(
        self, date: pd.Timestamp, values: np.ndarray, target_weights: np.ndarray
    ) -> bool:
        """Whether the wrapped rule trades back to the target weights in this month."""
        return bool(self.rule.rebalances(date, values, target_weights))

    def target_trades(
        self,
        date: pd.Timestamp,
        values: np.ndarray,
        target_weights: np.ndarray,
        cash: float,
    ) -> np.ndarray:
        """Trades of the wrapped rule in rebalancing months, else ``cash`` by current weights."""
        invested = values.sum()
        if invested <= 0 or self.rebalances(date, values, target_weights):
            return self.rule.target_trades(date, values, target_weights, cash)
        return cash * values / invested


@dataclass(frozen=True)
class CalculatorRun:
    """A portfolio backtest of the calculator and the matching rule.

    Attributes:
        name: column of the run in ``TestfolioExport.history``.
        rule: rule code of the application (A0-A2).
        contribution: monthly contribution in USD (0 for none).
        current_weights: the calculator splits contributions by current weights, so the
            engine level wraps the rule in ``CurrentWeightContributions``.
    """

    name: str
    rule: Rule
    contribution: float = 0.0
    current_weights: bool = False


CALCULATOR_RUNS: tuple[CalculatorRun, ...] = (
    CalculatorRun("a0", Rule.A0),
    CalculatorRun("a1", Rule.A1),
    CalculatorRun("a2", Rule.A2),
    CalculatorRun("a0_contrib", Rule.A0, 1_000.0, current_weights=True),
    CalculatorRun("a1_contrib", Rule.A1, 1_000.0, current_weights=True),
)
"""Runs of the export: 60/30/10 in IOO/AGG/GLD from 100 000 USD, no rebalancing (A0),
yearly rebalancing (A1), an absolute band of 5 percentage points (A2), and A0 and A1 with
1 000 USD contributed every month."""


def usd_returns(market: MarketData) -> pd.DataFrame:
    """Monthly fund returns in USD from month-end prices, in the format of ``load_returns``."""
    returns = market.prices[list(ASSETS)].pct_change().iloc[1:]
    returns.index.name = "date"
    return returns


def rebalancing_dates(
    history: History, rule: RebalancingRule, target_weights: np.ndarray
) -> list[pd.Timestamp]:
    """Dates of the closes at which ``rule`` traded back to the target weights.

    For a history without costs and cash: the rule sees at the start of row ``t`` the holdings
    at the end of row ``t - 1``, so a rebalance in row ``t`` happens at the close of row
    ``t - 1``.
    """
    frame = history.frame
    weights = frame[[f"w_{asset}" for asset in ASSETS]].to_numpy(dtype=float)
    holdings = weights * frame["value"].to_numpy(dtype=float)[:, None]
    dates = []
    for t in range(1, len(frame)):
        if rule.rebalances(frame.index[t], holdings[t - 1], target_weights):
            dates.append(frame.index[t - 1])
    return dates


@dataclass(frozen=True, eq=False)
class CalculatorComparison:
    """Comparison tables of the simulator and the calculator.

    Attributes:
        data: one row per asset class: number of months, annualized return of our and the
            calculator's monthly returns, their difference, mean and largest absolute
            difference of a monthly return, and correlation.
        engine: one row per run (and ``a2`` on daily returns): final value of our
            simulation and of the calculator, relative difference of the final value, the
            largest absolute relative difference over all periods, number of rebalances of
            both and whether they happen in the same periods.
        end_to_end: the same columns as ``engine`` for the application's rules on the
            returns from ``data/prices.csv``.
        differences: relative difference of the month-end values (ours / calculator - 1) per
            run, end to end, indexed by month end.
    """

    data: pd.DataFrame
    engine: pd.DataFrame
    end_to_end: pd.DataFrame
    differences: pd.DataFrame


class CalculatorComparer:
    """Builds ``CalculatorComparison`` from a calculator export and our fund returns.

    Attributes:
        export: the calculator export.
        returns: our monthly fund returns in USD (``usd_returns``).
        params: parameters of our simulations; costs, tax and the minimum trade amount are
            removed, the contribution is set per run.
        simulator: simulator built from parameters (``PortfolioSimulator`` by default).
    """

    def __init__(
        self,
        export: TestfolioExport,
        returns: pd.DataFrame,
        params: Params | None = None,
        simulator: Callable[[Params], Simulator] = PortfolioSimulator,
    ) -> None:
        self.export = export
        self.params = zero_cost(params or Params(initial_capital=100_000.0))
        self.simulator = simulator
        self.calculator_returns = export.asset_returns()
        self.returns = returns.loc[self.calculator_returns.index]

    def compare(self, runs: tuple[CalculatorRun, ...] = CALCULATOR_RUNS) -> CalculatorComparison:
        """Compare all ``runs`` on the three levels."""
        engine_rows, end_rows, differences = {}, {}, {}
        for run in runs:
            engine_rows[run.name], _ = self._row(run, self.calculator_returns, engine=True)
            end_rows[run.name], differences[run.name] = self._row(run, self.returns, engine=False)
        if any(run.rule == Rule.A2 for run in runs):
            run = next(r for r in runs if r.rule == Rule.A2)
            daily = self.export.asset_returns(daily=True)
            engine_rows[f"{run.name}_daily"], _ = self._row(run, daily, engine=True, daily=True)
        return CalculatorComparison(
            data=self._data_table(),
            engine=self._table(engine_rows),
            end_to_end=self._table(end_rows),
            differences=pd.DataFrame(differences),
        )

    def _data_table(self) -> pd.DataFrame:
        ours, theirs = self.returns, self.calculator_returns
        years = len(ours) / 12
        rows = {}
        for asset in ASSETS:
            gap = (ours[asset] - theirs[asset]).abs()
            ours_cagr = float((1 + ours[asset]).prod() ** (1 / years) - 1)
            theirs_cagr = float((1 + theirs[asset]).prod() ** (1 / years) - 1)
            rows[asset] = {
                "months": len(ours),
                "cagr_ours": ours_cagr,
                "cagr_calculator": theirs_cagr,
                "cagr_diff": ours_cagr - theirs_cagr,
                "mean_abs_diff": float(gap.mean()),
                "max_abs_diff": float(gap.max()),
                "correlation": float(ours[asset].corr(theirs[asset])),
            }
        return self._table(rows, index="asset")

    def _row(
        self,
        run: CalculatorRun,
        returns: pd.DataFrame,
        engine: bool,
        daily: bool = False,
    ) -> tuple[dict, pd.Series]:
        """One table row of ``run`` and the relative difference of its values per period.

        ``engine`` wraps rules of runs with ``current_weights`` in
        ``CurrentWeightContributions``. ``daily`` compares daily values and rebalancing days
        instead of month ends and months.
        """
        params = dataclasses.replace(self.params, monthly_contribution=run.contribution)
        rule = make_rule(run.rule, params)
        if engine and run.current_weights:
            rule = CurrentWeightContributions(rule)
        history = self.simulator(params).run(returns, rule)
        ours = history.frame["value"]
        theirs = self._calculator_values(run, ours.index, daily)
        gap = ours / theirs - 1
        target = np.asarray(params.target_weights, dtype=float)
        our_dates = rebalancing_dates(history, rule, target)
        their_dates = self.export.rebalancing_dates(run.name)
        key = (lambda d: d.strftime("%Y-%m-%d")) if daily else (lambda d: d.strftime("%Y-%m"))
        row = {
            "final_ours": float(ours.iloc[-1]),
            "final_calculator": float(theirs.iloc[-1]),
            "rel_final": float(gap.iloc[-1]),
            "max_abs_rel": float(gap.abs().max()),
            "rebalancings_ours": len(our_dates),
            "rebalancings_calculator": len(their_dates),
            "same_rebalancing_dates": [key(d) for d in our_dates] == [key(d) for d in their_dates],
        }
        return row, gap

    def _calculator_values(self, run: CalculatorRun, index: pd.Index, daily: bool) -> pd.Series:
        """Calculator values on ``index`` without the contribution made at that close.

        The calculator adds a contribution at the close of the last trading day of a month,
        while our simulation adds it at the start of the next month, so a calculator value at
        such a close holds one contribution more than ours.
        """
        values = self.export.history[run.name] if daily else self.export.month_end()[run.name]
        values = values.loc[index].copy()
        for date in self.export.cashflow_dates(run.name):
            period = date if daily else date + pd.offsets.MonthEnd(0)
            if period in values.index:
                values.loc[period] -= run.contribution
        return values

    @staticmethod
    def _table(rows: dict, index: str = "run") -> pd.DataFrame:
        table = pd.DataFrame.from_dict(rows, orient="index")
        table.index.name = index
        return table
