import numpy as np
import pandas as pd
import pytest

from swd import ASSETS, Params, PortfolioSimulator, Rule, Simulator, load_returns, make_rule
from swd.validation import ReferenceSimulator, reference_gaps, zero_cost


def make_returns(rows: list[tuple[float, float, float]], start: str) -> pd.DataFrame:
    dates = pd.date_range(start, periods=len(rows), freq="ME", name="date")
    return pd.DataFrame(rows, index=dates, columns=list(ASSETS), dtype=float)


def test_reference_rejects_costs_and_keeps_contract():
    with pytest.raises(ValueError, match="without costs"):
        ReferenceSimulator(Params())
    params = zero_cost(Params())
    simulator = ReferenceSimulator(params)
    assert isinstance(simulator, Simulator)
    returns = make_returns([(0.01, 0.0, -0.01)] * 3, "2024-01-31")
    history = simulator.run(returns, make_rule(Rule.A2, params))
    assert history.rule == Rule.A2
    assert (history.frame["cash"] == 0).all()
    assert (history.frame["net_value"] == history.frame["value"]).all()


def test_reference_rebalances_by_hand_computed_example():
    params = zero_cost(Params(initial_capital=100_000.0, monthly_contribution=1_000.0))
    # December: stocks +20%, gold -5%, so in January the holdings are 72 000 / 30 000 / 9 500.
    returns = make_returns([(0.20, 0.0, -0.05), (0.0, 0.0, 0.0)], "2024-12-31")
    frame = ReferenceSimulator(params).run(returns, make_rule(Rule.A1, params)).frame
    total = 72_000.0 + 30_000.0 + 9_500.0 + 1_000.0
    assert frame["value"].iloc[1] == pytest.approx(total)
    np.testing.assert_allclose(frame.iloc[1][["w_stocks", "w_bonds", "w_gold"]], [0.6, 0.3, 0.1])
    assert frame["trades"].tolist() == [3, 3]


def test_reference_cash_flow_buys_most_underweight_class():
    params = zero_cost(Params(initial_capital=100_000.0, monthly_contribution=1_000.0))
    returns = make_returns([(0.20, 0.0, -0.05), (0.0, 0.0, 0.0)], "2024-06-30")
    frame = ReferenceSimulator(params).run(returns, make_rule(Rule.A3, params)).frame
    # Weights 64.6% / 26.9% / 8.5%: bonds are the most underweight class.
    assert frame["value"].iloc[1] == pytest.approx(112_500.0)
    assert frame["w_bonds"].iloc[1] == pytest.approx(31_000.0 / 112_500.0)
    assert frame["trades"].iloc[1] == 1


@pytest.mark.parametrize("code", list(Rule))
def test_portfolio_simulator_matches_reference_on_market_data(code):
    params = zero_cost(Params())
    returns = load_returns()
    rule = make_rule(code, params)
    expected = ReferenceSimulator(params).run(returns, rule).frame
    actual = PortfolioSimulator(params).run(returns, rule).frame
    pd.testing.assert_frame_equal(actual, expected, rtol=1e-9, atol=1e-6)


def test_reference_gaps_of_portfolio_simulator_are_numerical_noise():
    gaps = reference_gaps(load_returns(), Params())
    assert list(gaps.index) == [code.value for code in Rule]
    assert (gaps["max_rel_value"] < 1e-9).all()
    assert (gaps["max_abs_weight"] < 1e-9).all()
    assert (gaps["trade_count_diff"] == 0).all()


def test_rebalancing_rules_differ_from_buy_and_hold_on_market_data():
    # Agreement with the reference only means something if A1-A3 really trade differently.
    params = zero_cost(Params())
    returns = load_returns()
    simulator = ReferenceSimulator(params)
    final = {
        code: simulator.run(returns, make_rule(code, params)).frame["value"].iloc[-1]
        for code in Rule
    }
    for code in (Rule.A1, Rule.A2, Rule.A3):
        assert abs(final[code] / final[Rule.A0] - 1) > 0.01
