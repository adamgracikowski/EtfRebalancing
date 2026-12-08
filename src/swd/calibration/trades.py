"""Trade counting and Monte Carlo rule evaluation with alternative K4 definitions."""

from collections.abc import Iterable
from concurrent.futures import Executor
from dataclasses import dataclass

import numpy as np
import pandas as pd

from swd.metrics import Evaluator
from swd.model import Params, Rule
from swd.montecarlo import MonteCarlo
from swd.results import History, VariantResult, VariantSummary
from swd.rules import RebalancingRule, make_rule
from swd.simulate import PortfolioSimulator

K4_MODES: tuple[str, ...] = ("card", "rebalancing_only", "active_decisions")
"""Definitions of the effort criterion K4 compared in the sensitivity analysis:

- ``card``: all executed trades per year, including purchases from monthly contributions,
- ``rebalancing_only``: trades executed in months of full portfolio rebalancing with sales
  (``rule.rebalances`` is True; zero for passive no-sale rules A0 and A3),
- ``active_decisions``: trades requiring an active allocation decision beyond a fixed standing
  contribution split (zero for A0, trades in rebalancing months for A1 and A2, and directed
  monthly contribution purchases after the initial month for A3).
"""


class RecordedRule:
    """Proxy around a ``RebalancingRule`` recording month-end dates of full rebalancing."""

    def __init__(self, inner: RebalancingRule) -> None:
        self.inner = inner
        self.code = inner.code
        self.rebalanced: set[pd.Timestamp] = set()

    def rebalances(
        self,
        date: pd.Timestamp,
        values: np.ndarray,
        target_weights: np.ndarray,
    ) -> bool:
        active = bool(
            hasattr(self.inner, "rebalances")
            and self.inner.rebalances(date, values, target_weights)
        )
        if active:
            self.rebalanced.add(date)
        return active

    def target_trades(
        self,
        date: pd.Timestamp,
        values: np.ndarray,
        target_weights: np.ndarray,
        cash: float,
    ) -> np.ndarray:
        return self.inner.target_trades(date, values, target_weights, cash)


def history_trade_counts(
    history: History,
    rebalanced_dates: set[pd.Timestamp],
) -> tuple[float, float, float]:
    """Annualized rebalancing events and alternative K4 trade rates of one ``History``.

    Returns ``(rebalances_per_year, rebalancing_only_k4, active_decisions_k4)``.
    """
    mask = history.frame.index.isin(rebalanced_dates)
    years = history.years
    rebalances_per_year = float(mask.sum() / years)
    rebalancing_trades = float(history.frame.loc[mask, "trades"].sum() / years)
    if history.rule == Rule.A3:
        active_trades = float(history.frame["trades"].iloc[1:].sum() / years)
    else:
        active_trades = rebalancing_trades
    return rebalances_per_year, rebalancing_trades, active_trades


@dataclass(frozen=True, eq=False)
class RuleEvaluation:
    """Aggregated Monte Carlo summary of one rule together with rebalancing trade breakdowns."""

    rule: Rule
    summary: VariantSummary
    rebalances_per_year: float
    k4_modes: dict[str, float]

    def criteria(self, k4_mode: str = "card") -> pd.Series:
        """Criteria K1-K4 for ranking, replacing K4 with ``k4_mode`` from ``K4_MODES``."""
        if k4_mode not in self.k4_modes:
            raise ValueError(f"unknown k4_mode: {k4_mode!r}")
        series = self.summary.criteria().copy()
        series["K4"] = self.k4_modes[k4_mode]
        return series


def evaluate_rule(
    returns: pd.DataFrame,
    params: Params,
    code: Rule | str,
    montecarlo: MonteCarlo | None = None,
) -> RuleEvaluation:
    """Simulate and evaluate rule ``code`` on Monte Carlo paths with all ``K4_MODES``."""
    code = Rule(code)
    if montecarlo is None:
        montecarlo = MonteCarlo(months=params.months)
    simulator = PortfolioSimulator(params)
    evaluator = Evaluator(params)

    histories = []
    metrics = []
    rebalance_rates = []
    rebalancing_k4 = []
    active_k4 = []
    for path in montecarlo.paths(returns):
        recorded = RecordedRule(make_rule(code, params))
        history = simulator.run(path, recorded)
        histories.append(history)
        metrics.append(evaluator.evaluate(history))
        events_rate, reb_rate, act_rate = history_trade_counts(history, recorded.rebalanced)
        rebalance_rates.append(events_rate)
        rebalancing_k4.append(reb_rate)
        active_k4.append(act_rate)

    summary = VariantResult(code, histories, metrics).aggregate()
    k4_modes = {
        "card": float(summary.summary.at["K4", "mean"]),
        "rebalancing_only": float(np.mean(rebalancing_k4)),
        "active_decisions": float(np.mean(active_k4)),
    }
    return RuleEvaluation(
        rule=code,
        summary=summary,
        rebalances_per_year=float(np.mean(rebalance_rates)),
        k4_modes=k4_modes,
    )


def evaluate_rules(
    returns: pd.DataFrame,
    params: Params,
    codes: Iterable[Rule | str] = tuple(Rule),
    montecarlo: MonteCarlo | None = None,
    executor: Executor | None = None,
) -> dict[str, RuleEvaluation]:
    """``evaluate_rule`` for every rule in ``codes``, optionally in parallel on ``executor``."""
    codes = [Rule(code) for code in codes]
    if executor is None:
        return {code.value: evaluate_rule(returns, params, code, montecarlo) for code in codes}
    futures = {
        code.value: executor.submit(evaluate_rule, returns, params, code, montecarlo)
        for code in codes
    }
    return {code: future.result() for code, future in futures.items()}
