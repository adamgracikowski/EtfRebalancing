import math

import numpy as np
import pandas as pd
import pytest

from swd import (
    ASSETS,
    HISTORY_COLUMNS,
    Evaluator,
    History,
    Params,
    PortfolioSimulator,
    Rule,
    synthetic_returns,
)
from swd.metrics import irr

TARGET = (0.6, 0.3, 0.1)


def make_history(value, net_value=None, weights=None, trades=None, tax=None, commission=None):
    """History with the given columns, the rest filled with neutral values."""
    months = len(value)
    dates = pd.date_range("2030-01-31", periods=months, freq="ME", name="date")
    frame = pd.DataFrame(0.0, index=dates, columns=list(HISTORY_COLUMNS))
    frame["value"] = value
    frame["net_value"] = value if net_value is None else net_value
    rows = [TARGET] * months if weights is None else weights
    for j, asset in enumerate(ASSETS):
        frame[f"w_{asset}"] = [row[j] for row in rows]
    frame["trades"] = 0 if trades is None else trades
    frame["trades"] = frame["trades"].astype(int)
    frame["tax"] = 0.0 if tax is None else tax
    frame["commission"] = 0.0 if commission is None else commission
    return History(rule=Rule.A0, frame=frame)


@pytest.fixture
def params():
    return Params(initial_capital=1000.0, monthly_contribution=100.0, risk_free_rate=0.0)


def test_contributions(params):
    flows = Evaluator(params).contributions(4)
    np.testing.assert_array_equal(flows, [1000.0, 100.0, 100.0, 100.0])


def test_period_returns_remove_contributions(params):
    # Month 0: 1000 paid in, grows to 1100 (+10%). Month 1: 100 more, 1200 falls to 1080
    # (-10%). Month 2: 100 more, 1180 grows to 1298 (+10%).
    history = make_history([1100.0, 1080.0, 1298.0])
    returns = Evaluator(params).period_returns(history)
    np.testing.assert_allclose(returns, [0.1, -0.1, 0.1])
    unit = Evaluator(params).unit_value(history)
    np.testing.assert_allclose(unit, [1.1, 0.99, 1.089])


def test_max_drawdown_is_not_masked_by_contributions(params):
    history = make_history([1100.0, 1080.0, 1298.0])
    # The account value fell only from 1100 to 1080 (1.8%), the unit value by 10%.
    assert Evaluator(params).max_drawdown(history) == pytest.approx(0.1)


def test_max_drawdown_counts_loss_from_the_money_paid_in():
    params = Params(initial_capital=1000.0, monthly_contribution=0.0)
    history = make_history([900.0, 950.0, 1000.0])
    assert Evaluator(params).max_drawdown(history) == pytest.approx(0.1)


def test_max_drawdown_of_rising_value_is_zero(params):
    history = make_history([1010.0, 1120.0, 1250.0])
    assert Evaluator(params).max_drawdown(history) == 0.0


def test_max_drawdown_matches_card_formula_without_contributions():
    params = Params(initial_capital=100.0, monthly_contribution=0.0)
    value = np.array([110.0, 120.0, 90.0, 100.0, 130.0, 104.0])
    history = make_history(value)
    peak = np.maximum.accumulate(np.concatenate([[100.0], value]))
    expected = (1 - np.concatenate([[100.0], value]) / peak).max()
    assert Evaluator(params).max_drawdown(history) == pytest.approx(expected)
    assert expected == pytest.approx(0.25)


def test_mean_drift(params):
    weights = [(0.6, 0.3, 0.1), (0.7, 0.2, 0.1), (0.5, 0.35, 0.15)]
    history = make_history([1000.0, 1100.0, 1200.0], weights=weights)
    assert Evaluator(params).mean_drift(history) == pytest.approx((0.0 + 0.1 + 0.1) / 3)


def test_mean_drift_of_month_with_nothing_invested(params):
    weights = [(0.0, 0.0, 0.0), (0.6, 0.3, 0.1)]
    history = make_history([1000.0, 1100.0], weights=weights)
    assert Evaluator(params).mean_drift(history) == pytest.approx(0.6 / 2)


def test_irr_recovers_known_rate():
    rate = 0.007
    flows = np.array([1000.0] + [100.0] * 59)
    final = float((flows * (1 + rate) ** (60 - np.arange(60))).sum())
    assert irr(flows, final) == pytest.approx(rate, abs=1e-12)


def test_irr_of_single_payment():
    assert irr(np.array([1000.0, 0.0, 0.0]), 1000.0 * 1.02**3) == pytest.approx(0.02)


def test_irr_negative_and_edge_cases():
    flows = np.array([1000.0, 100.0, 100.0])
    final = float((flows * 0.98 ** (3 - np.arange(3))).sum())
    assert irr(flows, final) == pytest.approx(-0.02, abs=1e-12)
    assert irr(flows, 0.0) == -1.0
    assert math.isnan(irr(np.zeros(3), 100.0))
    assert math.isnan(irr(flows, math.nan))
    assert math.isnan(irr(flows, math.inf))


def test_cagr_uses_net_value():
    params = Params(initial_capital=1000.0, monthly_contribution=0.0)
    months = 24
    value = 1000.0 * 1.01 ** np.arange(1, months + 1)
    net_value = value.copy()
    net_value[-1] = 1000.0 * 1.005**months
    history = make_history(value, net_value=net_value)
    assert Evaluator(params).cagr(history) == pytest.approx(1.005**12 - 1)


def test_sharpe_from_time_weighted_returns():
    params = Params(initial_capital=1000.0, monthly_contribution=0.0, risk_free_rate=0.0)
    returns = np.array([0.02, 0.0, 0.03, -0.01, 0.02, 0.01])
    history = make_history(1000.0 * np.cumprod(1 + returns))
    expected = math.sqrt(12) * returns.mean() / returns.std(ddof=1)
    assert Evaluator(params).sharpe(history) == pytest.approx(expected)


def test_sharpe_subtracts_monthly_risk_free_rate():
    returns = np.array([0.02, 0.0, 0.03, -0.01, 0.02, 0.01])
    params = Params(initial_capital=1000.0, monthly_contribution=0.0, risk_free_rate=1.005**12 - 1)
    history = make_history(1000.0 * np.cumprod(1 + returns))
    excess = returns - 0.005
    expected = math.sqrt(12) * excess.mean() / excess.std(ddof=1)
    assert Evaluator(params).sharpe(history) == pytest.approx(expected)


def test_sharpe_of_constant_or_single_return_is_nan():
    params = Params(initial_capital=1000.0, monthly_contribution=0.0)
    constant = make_history(1000.0 * 1.01 ** np.arange(1, 5))
    assert math.isnan(Evaluator(params).sharpe(constant))
    assert math.isnan(Evaluator(params).sharpe(make_history([1010.0])))


def test_evaluate_maps_all_fields(params):
    history = make_history(
        [1100.0, 1080.0, 1298.0],
        net_value=[1090.0, 1075.0, 1280.0],
        trades=[3, 0, 3],
        tax=[0.0, 5.0, 2.0],
        commission=[15.0, 0.0, 6.0],
    )
    evaluator = Evaluator(params)
    metrics = evaluator.evaluate(history)
    assert metrics.k1 == 1280.0
    assert metrics.k2 == pytest.approx(evaluator.max_drawdown(history))
    assert metrics.k3 == pytest.approx(0.0)
    assert metrics.k4 == pytest.approx(6 / (3 / 12))
    assert metrics.cagr == pytest.approx(evaluator.cagr(history))
    assert metrics.sharpe == pytest.approx(evaluator.sharpe(history))
    assert metrics.tax == 7.0
    assert metrics.commission == 21.0


class MonthlyRebalance:
    """Test rule: trade back to the target weights every month."""

    code = Rule.A1

    def target_trades(self, date, values, target_weights, cash):
        return (values.sum() + cash) * target_weights - values


def test_period_returns_of_simulated_constant_mix():
    # Without costs and with monthly rebalancing, the portfolio return of a month is the
    # target-weighted return of the asset classes, whatever the contributions.
    params = Params(
        initial_capital=10_000.0,
        monthly_contribution=700.0,
        commission_rate=0.0,
        commission_min=0.0,
        min_trade=0.0,
        tax_rate=0.0,
    )
    returns = synthetic_returns(months=36, seed=4)
    history = PortfolioSimulator(params).run(returns, MonthlyRebalance())
    expected = returns[list(ASSETS)].to_numpy() @ np.array(params.target_weights)
    np.testing.assert_allclose(Evaluator(params).period_returns(history), expected)
