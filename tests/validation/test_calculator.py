import dataclasses

import numpy as np
import pandas as pd
import pytest

from swd import ASSETS, Calendar, Params, PortfolioSimulator, Rule, make_rule, synthetic_returns
from swd.marketdata import MarketData
from swd.validation import (
    CALCULATOR_RUNS,
    SINGLE_ASSET_RUNS,
    TESTFOLIO_DIR,
    CalculatorComparer,
    CurrentWeightContributions,
    TestfolioExport,
    calculator_figure,
    rebalancing_dates,
    usd_returns,
    zero_cost,
)


def test_current_weight_contributions_split_cash_by_holdings():
    rule = CurrentWeightContributions(Calendar())
    target = np.array([0.6, 0.3, 0.1])
    values = np.array([50.0, 30.0, 20.0])
    assert rule.code == Rule.A1
    june = pd.Timestamp("2024-06-30")
    np.testing.assert_allclose(rule.target_trades(june, values, target, 10.0), [5.0, 3.0, 2.0])
    january = pd.Timestamp("2024-01-31")
    np.testing.assert_allclose(rule.target_trades(january, values, target, 10.0), [16.0, 3.0, -9.0])
    start = rule.target_trades(june, np.zeros(3), target, 10.0)
    np.testing.assert_allclose(start, [6.0, 3.0, 1.0])


def test_rebalancing_dates_are_the_closes_before_january():
    params = zero_cost(Params(monthly_contribution=0.0))
    returns = synthetic_returns(months=30, start="2020-01-31")
    rule = make_rule(Rule.A1, params)
    history = PortfolioSimulator(params).run(returns, rule)
    dates = rebalancing_dates(history, rule, np.asarray(params.target_weights))
    assert [f"{d:%Y-%m-%d}" for d in dates] == ["2020-12-31", "2021-12-31"]


def fake_export(returns: pd.DataFrame, contribution: float) -> TestfolioExport:
    """Export whose portfolio runs come from our simulator on ``returns``.

    Like the calculator, a run's value at a close that receives a contribution includes it.
    """
    start = returns.index[0] - pd.offsets.MonthEnd(1)
    index = pd.DatetimeIndex([start, *returns.index], name="date")
    columns = {}
    for asset, run in SINGLE_ASSET_RUNS.items():
        columns[run] = 100_000.0 * np.concatenate([[1.0], (1 + returns[asset]).cumprod()])
    events = {}
    base = zero_cost(Params(initial_capital=100_000.0))
    for run in CALCULATOR_RUNS:
        params = dataclasses.replace(base, monthly_contribution=run.contribution and contribution)
        rule = make_rule(run.rule, params)
        if run.current_weights:
            rule = CurrentWeightContributions(rule)
        history = PortfolioSimulator(params).run(returns, rule)
        values = history.frame["value"].to_numpy().copy()
        cashflows = list(returns.index[:-1]) if params.monthly_contribution else []
        values[:-1] += params.monthly_contribution
        columns[run.name] = np.concatenate([[100_000.0], values])
        events[run.name] = {
            "rebalancing_dates": [
                f"{d:%Y-%m-%d}"
                for d in rebalancing_dates(history, rule, np.asarray(params.target_weights))
            ],
            "cashflow_dates": [f"{d:%Y-%m-%d}" for d in cashflows],
        }
    return TestfolioExport(pd.DataFrame(columns, index=index), events)


def test_comparison_of_simulator_with_its_own_export_has_no_gaps():
    returns = synthetic_returns(months=48, start="2020-01-31")
    export = fake_export(returns, contribution=1_000.0)
    comparison = CalculatorComparer(export, returns).compare()

    assert list(comparison.data.index) == list(ASSETS)
    assert (comparison.data["max_abs_diff"] < 1e-12).all()
    assert list(comparison.engine.index) == [*(r.name for r in CALCULATOR_RUNS), "a2_daily"]
    assert (comparison.engine["max_abs_rel"] < 1e-12).all()
    assert comparison.engine["same_rebalancing_dates"].all()
    assert comparison.engine.at["a1", "rebalancings_ours"] == 3
    # End to end, runs with contributions use the target-weight rules of the application.
    no_contributions = [r.name for r in CALCULATOR_RUNS if not r.contribution]
    assert (comparison.end_to_end.loc[no_contributions, "max_abs_rel"] < 1e-12).all()
    assert list(comparison.differences.columns) == [r.name for r in CALCULATOR_RUNS]

    figure = calculator_figure(comparison, lang="en")
    assert len(figure.axes) == 2


@pytest.mark.skipif(
    not (TESTFOLIO_DIR / "history.csv").exists(), reason="no committed testfol.io export"
)
def test_engine_matches_committed_testfolio_export():
    comparison = CalculatorComparer(
        TestfolioExport.load(), usd_returns(MarketData.load("data"))
    ).compare()
    exact = ["a0", "a1", "a0_contrib", "a1_contrib", "a2_daily"]
    assert (comparison.engine.loc[exact, "max_abs_rel"] < 1e-6).all()
    assert comparison.engine.loc[exact, "same_rebalancing_dates"].all()
