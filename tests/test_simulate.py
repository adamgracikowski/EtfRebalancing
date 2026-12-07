import numpy as np
import pandas as pd
import pytest

from swd import (
    ASSETS,
    DEFAULT_RETURNS_PATH,
    HISTORY_COLUMNS,
    BuyAndHold,
    Calendar,
    CashFlow,
    History,
    Params,
    PortfolioSimulator,
    RebalancingRule,
    Rule,
    Simulator,
    Threshold,
    load_returns,
    make_rule,
    synthetic_returns,
)


def frictionless_frame(
    params: Params, returns: pd.DataFrame, rule: RebalancingRule
) -> pd.DataFrame:
    """Reference history without commissions, tax or minimum trade amount: every trade of the
    rule is executed in full, so cash stays zero and ``net_value`` equals ``value``.
    """
    target = np.asarray(params.target_weights, dtype=float)
    growth = 1.0 + returns[list(ASSETS)].to_numpy()
    values = np.zeros(len(ASSETS))
    rows = np.zeros((len(returns), len(HISTORY_COLUMNS)))
    for t, date in enumerate(returns.index):
        cash = params.initial_capital if t == 0 else params.monthly_contribution
        trades = rule.target_trades(date, values, target, cash)
        values = (values + trades) * growth[t]
        invested = values.sum()
        count = np.count_nonzero(np.abs(trades) > 1e-9)
        rows[t] = [invested, invested, 0.0, *(values / invested), count, 0.0, 0.0]
    frame = pd.DataFrame(rows, index=returns.index, columns=list(HISTORY_COLUMNS))
    frame["trades"] = frame["trades"].astype(int)
    return frame


def make_returns(rows: list[tuple[float, float, float]], start: str = "2024-01-31") -> pd.DataFrame:
    dates = pd.date_range(start, periods=len(rows), freq="ME", name="date")
    return pd.DataFrame(rows, index=dates, columns=list(ASSETS), dtype=float)


@pytest.mark.parametrize("code", list(Rule))
def test_portfolio_simulator_keeps_contract(code):
    params = Params()
    returns = synthetic_returns(months=48, seed=11)
    simulator = PortfolioSimulator(params)
    assert isinstance(simulator, Simulator)

    history = simulator.run(returns, make_rule(code, params))
    assert isinstance(history, History)
    assert history.rule == code
    frame = history.frame
    assert list(frame.columns) == list(HISTORY_COLUMNS)
    pd.testing.assert_index_equal(frame.index, returns.index)
    assert frame["trades"].dtype.kind in ("i", "u")

    weights_sum = frame[[f"w_{asset}" for asset in ASSETS]].sum(axis=1)
    np.testing.assert_allclose(weights_sum, 1.0)
    assert (frame["net_value"] <= frame["value"] + 1e-9).all()
    assert (frame["cash"] <= frame["value"] + 1e-9).all()
    assert (frame[["cash", "trades", "tax", "commission"]] >= 0).all().all()
    assert frame["trades"].iloc[0] == len(ASSETS)


def test_problem_card_example_a1_tax_and_commissions():
    """Verify the numerical example from section 5.3 of the problem card.

    Portfolio starts at 100 000 PLN (60/30/10) with no monthly contributions. After a bull
    year (stocks +20%, bonds 0%, gold -5%), value is 111 500 PLN (64.6% / 26.9% / 8.5%).
    In January A1 sells 5 100 PLN of stocks (cost basis 4 250 PLN, gain 850 PLN) -> 161.50 PLN
    tax and ~30 PLN total commissions.
    """
    # Month 0 (Dec 2024): buy initial portfolio; returns of the year applied in month 0 so
    # month 1 (Jan 2025) sees the exact end-of-year values [72 000, 30 000, 9 500].
    # Start with zero commission on initial purchase? In the card the starting portfolio is
    # already invested at [60 000, 30 000, 10 000]; to match that exact cost basis, we set
    # initial_capital so invested equals 100 000 PLN, or test with commission only on rebalance.
    # Here we use initial_capital = 100_000 * 1.0029 so after 0.29% start commission invested
    # is exactly 100_000 PLN (60k / 30k / 10k).
    params = Params(
        initial_capital=100_000.0 * 1.0029,
        monthly_contribution=0.0,
        commission_rate=0.0029,
        commission_min=5.0,
        min_trade=500.0,
        tax_rate=0.19,
        delta=0.05,
    )
    returns = make_returns(
        [(0.20, 0.0, -0.05), (0.0, 0.0, 0.0)],
        start="2024-12-31",
    )

    # A1: rebalances in Jan 2025.
    a1 = PortfolioSimulator(params).run(returns, Calendar()).frame
    assert a1["value"].iloc[0] == pytest.approx(111_500.0)
    assert a1["trades"].iloc[1] == 3
    assert a1["tax"].iloc[1] == pytest.approx(161.50, abs=1e-6)
    # Sell comm 14.79 + scaled buy comms (~9.63 + 5.00) = ~29.42 PLN ("około 30 PLN").
    assert a1["commission"].iloc[1] == pytest.approx(29.42, abs=0.1)
    assert a1["cash"].iloc[1] == pytest.approx(0.0, abs=1e-6)

    # A0: no trades after initial purchase.
    a0 = PortfolioSimulator(params).run(returns, BuyAndHold()).frame
    assert a0["trades"].iloc[1] == 0
    assert a0["tax"].iloc[1] == 0.0
    assert a0["commission"].iloc[1] == 0.0

    # A2 (delta = 5 p.p.): drift is 4.57 p.p. <= 5 p.p., so no rebalance.
    a2 = PortfolioSimulator(params).run(returns, Threshold(0.05)).frame
    assert a2["trades"].iloc[1] == 0
    assert a2["tax"].iloc[1] == 0.0

    # A3: no contributions -> no trades, no tax.
    a3 = PortfolioSimulator(params).run(returns, CashFlow()).frame
    assert a3["trades"].iloc[1] == 0
    assert a3["tax"].iloc[1] == 0.0


def test_buy_and_hold_without_costs_matches_analytical_growth():
    params = Params(
        initial_capital=100_000.0,
        monthly_contribution=0.0,
        commission_rate=0.0,
        commission_min=0.0,
        min_trade=0.0,
        tax_rate=0.0,
    )
    returns = synthetic_returns(months=36, seed=9)
    frame = PortfolioSimulator(params).run(returns, BuyAndHold()).frame

    cum_growth = (1.0 + returns[list(ASSETS)]).cumprod()
    initial = params.initial_capital * np.array(params.target_weights)
    expected_values = (cum_growth * initial).sum(axis=1)

    np.testing.assert_allclose(frame["value"], expected_values)
    np.testing.assert_allclose(frame["net_value"], expected_values)
    assert (frame["cash"] == 0.0).all()
    assert (frame["tax"] == 0.0).all()
    assert (frame["commission"] == 0.0).all()
    assert frame["trades"].sum() == len(ASSETS)


@pytest.mark.parametrize("code", list(Rule))
def test_zero_cost_portfolio_simulator_matches_frictionless_reference(code):
    params = Params(
        initial_capital=50_000.0,
        monthly_contribution=1_000.0,
        commission_rate=0.0,
        commission_min=0.0,
        min_trade=0.0,
        tax_rate=0.0,
    )
    returns = synthetic_returns(months=36, seed=13)
    rule = make_rule(code, params)
    expected = frictionless_frame(params, returns, rule)
    real = PortfolioSimulator(params).run(returns, rule).frame
    pd.testing.assert_frame_equal(real, expected, atol=1e-9, rtol=1e-9)


def test_ike_zero_tax_keeps_value_equal_to_net_value():
    params = Params(
        initial_capital=100_000.0,
        monthly_contribution=1_000.0,
        commission_rate=0.0029,
        commission_min=5.0,
        min_trade=500.0,
        tax_rate=0.0,
    )
    returns = synthetic_returns(months=36, seed=7)
    for code in Rule:
        frame = PortfolioSimulator(params).run(returns, make_rule(code, params)).frame
        assert (frame["tax"] == 0.0).all()
        np.testing.assert_allclose(frame["net_value"], frame["value"])


def test_no_tax_on_loss_sale_and_average_cost_basis():
    params = Params(
        initial_capital=100_000.0,
        monthly_contribution=0.0,
        commission_rate=0.0,
        commission_min=0.0,
        min_trade=0.0,
        tax_rate=0.19,
    )
    # Month 0 (Dec): stocks drop -10% (60k -> 54k), bonds drop -50% (30k -> 15k), gold -50%
    # (10k -> 5k). Total = 74k, stocks weight = 73% > 60%, so Jan sells stocks AT A LOSS!
    returns = make_returns([(-0.10, -0.50, -0.50), (0.0, 0.0, 0.0)], start="2024-12-31")
    frame = PortfolioSimulator(params).run(returns, Calendar()).frame
    assert frame["tax"].iloc[1] == 0.0
    # All classes are below cost basis, so liquidation tax is 0 and net_value == value.
    assert frame["net_value"].iloc[0] == pytest.approx(frame["value"].iloc[0])
    assert frame["net_value"].iloc[1] == pytest.approx(frame["value"].iloc[1])


def test_liquidation_tax_reduces_net_value_on_unrealized_gain():
    params = Params(
        initial_capital=100_000.0,
        monthly_contribution=0.0,
        commission_rate=0.0,
        commission_min=0.0,
        min_trade=0.0,
        tax_rate=0.19,
    )
    # Stocks +10% (+6 000 gain), bonds -10% (-3 000 loss), gold 0%.
    # No loss offsetting -> liquidation tax = 0.19 * 6 000 = 1 140 PLN.
    returns = make_returns([(0.10, -0.10, 0.0)], start="2024-06-30")
    frame = PortfolioSimulator(params).run(returns, BuyAndHold()).frame
    assert frame["value"].iloc[0] == pytest.approx(103_000.0)
    assert frame["net_value"].iloc[0] == pytest.approx(103_000.0 - 0.19 * 6_000.0)


def test_min_trade_accumulates_cash_until_threshold():
    params = Params(
        initial_capital=200.0,
        monthly_contribution=200.0,
        target_weights=(1.0, 0.0, 0.0),
        commission_rate=0.0,
        commission_min=0.0,
        min_trade=500.0,
        tax_rate=0.0,
    )
    returns = make_returns([(0.0, 0.0, 0.0)] * 4, start="2024-01-31")
    frame = PortfolioSimulator(params).run(returns, BuyAndHold()).frame
    # Month 0: 200 < 500 (skip, cash 200), Month 1: 400 < 500 (skip, cash 400),
    # Month 2: 600 >= 500 (buy 600, cash 0), Month 3: 200 < 500 (skip, cash 200).
    np.testing.assert_allclose(frame["cash"], [200.0, 400.0, 0.0, 200.0])
    assert list(frame["trades"]) == [0, 0, 1, 0]
    np.testing.assert_allclose(frame["w_stocks"], [0.0, 0.0, 1.0, 1.0])


def test_default_params_a0_earmarks_cash_and_buys_bonds_and_gold():
    """Under default Params (1 000 PLN/month, 60/30/10, min_trade = 500 PLN), skipped shares
    are earmarked per class so bonds (300 PLN/month) are bought every 2nd month and gold
    (100 PLN/month) every 5th month instead of being redirected to stocks.
    """
    params = Params()
    returns = make_returns([(0.0, 0.0, 0.0)] * 6, start="2024-01-31")
    frame = PortfolioSimulator(params).run(returns, BuyAndHold()).frame

    # Month 0: all 3 classes bought (cash 0).
    # Month 1: stocks (600), earmarked [0, 300, 100] -> cash 400, trades 1.
    # Month 2: stocks (600) + bonds (600), earmarked [0, 0, 200] -> cash 200, trades 2.
    # Month 3: stocks (600), earmarked [0, 300, 300] -> cash 600, trades 1.
    # Month 4: stocks (600) + bonds (600), earmarked [0, 0, 400] -> cash 400, trades 2.
    # Month 5: stocks (600) + gold (500), earmarked [0, 300, 0] -> cash 300, trades 2.
    assert list(frame["trades"]) == [3, 1, 2, 1, 2, 2]
    np.testing.assert_allclose(frame["cash"], [0.0, 400.0, 200.0, 600.0, 400.0, 300.0])

    invested = frame["value"] - frame["cash"]
    bonds_val = invested * frame["w_bonds"]
    gold_val = invested * frame["w_gold"]
    # Bonds increased in months 2 and 4 (+595 PLN each after 5 PLN min commission).
    assert bonds_val.iloc[2] - bonds_val.iloc[1] == pytest.approx(595.0)
    assert bonds_val.iloc[4] - bonds_val.iloc[3] == pytest.approx(595.0)
    # Gold increased in month 5 (+495 PLN after 5 PLN min commission).
    assert gold_val.iloc[5] - gold_val.iloc[4] == pytest.approx(495.0)


def test_rebalancing_month_clears_earmarks_without_double_counting():
    params = Params(
        initial_capital=100_000.0,
        monthly_contribution=1_000.0,
        commission_rate=0.0,
        commission_min=0.0,
        min_trade=500.0,
        tax_rate=0.0,
    )
    # Nov (m0): initial 100k -> [60k, 30k, 10k].
    # Dec (m1): +1k -> stocks +600, earmarked [0, 300, 100]; stocks +20% -> [72720, 30000, 10000].
    # Jan (m2): +1k -> total wealth 112720 + 400 + 1000 = 114120; Calendar rebalances to exact
    # 60/30/10 ([68472, 34236, 11412]), all three trades exceed 500 PLN so cash becomes 0.
    returns = make_returns(
        [(0.0, 0.0, 0.0), (0.20, 0.0, 0.0), (0.0, 0.0, 0.0)],
        start="2024-11-30",
    )
    frame = PortfolioSimulator(params).run(returns, Calendar()).frame
    assert frame["cash"].iloc[1] == pytest.approx(400.0)
    assert frame["cash"].iloc[2] == pytest.approx(0.0)
    assert frame["value"].iloc[2] == pytest.approx(114_120.0)
    np.testing.assert_allclose(
        frame.loc[frame.index[2], [f"w_{asset}" for asset in ASSETS]],
        [0.6, 0.3, 0.1],
    )


def test_custom_protocol_rule_without_rebalances_method_clears_earmarks():
    class CustomRebalanceOnMonth2:
        code = Rule.A1

        def target_trades(self, date, values, target_weights, cash):
            if date.month == 3 and values.sum() > 0:
                return (values.sum() + cash) * target_weights - values
            return cash * target_weights

    params = Params(
        initial_capital=100_000.0,
        monthly_contribution=1_000.0,
        commission_rate=0.0,
        commission_min=0.0,
        min_trade=500.0,
        tax_rate=0.0,
    )
    returns = make_returns(
        [(0.0, 0.0, 0.0), (0.20, 0.0, 0.0), (0.0, 0.0, 0.0)],
        start="2024-01-31",
    )
    rule = CustomRebalanceOnMonth2()
    frame = PortfolioSimulator(params).run(returns, rule).frame
    assert frame["cash"].iloc[1] == pytest.approx(400.0)
    assert frame["cash"].iloc[2] == pytest.approx(0.0)
    np.testing.assert_allclose(
        frame.loc[frame.index[2], [f"w_{asset}" for asset in ASSETS]],
        [0.6, 0.3, 0.1],
    )


def test_minimum_commission_applies_to_small_trades_and_percentage_to_large():
    params = Params(
        initial_capital=1_000.0,
        monthly_contribution=10_000.0,
        target_weights=(1.0, 0.0, 0.0),
        commission_rate=0.0029,
        commission_min=5.0,
        min_trade=500.0,
        tax_rate=0.0,
    )
    returns = make_returns([(0.0, 0.0, 0.0), (0.0, 0.0, 0.0)], start="2024-01-31")
    frame = PortfolioSimulator(params).run(returns, BuyAndHold()).frame
    # Month 0: 1 000 PLN -> 0.29% is ~2.90 < 5.0 -> minimum commission 5.0 PLN applies.
    assert frame["commission"].iloc[0] == pytest.approx(5.0)
    assert frame["value"].iloc[0] == pytest.approx(995.0)
    # Month 1: 10 000 PLN -> invested = 10 000 / 1.0029, commission = 10 000 - invested (~28.92).
    expected_comm = 10_000.0 - 10_000.0 / 1.0029
    assert frame["commission"].iloc[1] == pytest.approx(expected_comm)
    assert frame["cash"].iloc[1] == pytest.approx(0.0)


def test_zero_capital_and_zero_contribution_produces_clean_zeros():
    params = Params(initial_capital=0.0, monthly_contribution=0.0)
    returns = make_returns([(0.05, 0.02, -0.01)] * 3, start="2024-01-31")
    frame = PortfolioSimulator(params).run(returns, Calendar()).frame
    assert (frame["value"] == 0.0).all()
    assert (frame["net_value"] == 0.0).all()
    assert (frame["cash"] == 0.0).all()
    assert (frame[[f"w_{asset}" for asset in ASSETS]] == 0.0).all().all()
    assert (frame["trades"] == 0).all()


def test_smoke_on_historical_returns():
    returns = load_returns(DEFAULT_RETURNS_PATH)
    params = Params()
    sim = PortfolioSimulator(params)
    for code in Rule:
        history = sim.run(returns, make_rule(code, params))
        frame = history.frame
        assert len(frame) == len(returns)
        assert frame["value"].iloc[-1] > 0
        assert frame["net_value"].iloc[-1] <= frame["value"].iloc[-1]
        assert (frame["cash"] >= 0).all()


def test_partial_sale_after_two_purchases_is_taxed_at_average_cost():
    """Stocks bought twice at different prices, then partly sold in the January rebalance.

    November: 60 000 / 30 000 / 10 000 PLN at price 1, stocks gain 50% (90 000 PLN).
    December: the 10 000 PLN contribution buys 6 000 PLN of stocks at price 1.5, so stocks are
    96 000 PLN with a cost of 66 000 PLN. January: with another 10 000 PLN the total is
    150 000 PLN and A1 sells 6 000 PLN of stocks. Average cost: the sold part costs
    66 000 * 6 / 96 = 4 125 PLN, so the gain is 1 875 PLN and the tax 356.25 PLN (FIFO would
    sell units from the first purchase at cost 4 000 PLN and pay 380 PLN). The sale and the
    contribution fund 15 643.75 PLN of purchases of bonds and gold (12 000 and 4 000 PLN
    intended, scaled down). Afterwards stocks hold 90 000 PLN at a cost of 61 875 PLN, bonds
    and gold sit at cost, so liquidation would cost 0.19 * 28 125 = 5 343.75 PLN.
    """
    params = Params(
        initial_capital=100_000.0,
        monthly_contribution=10_000.0,
        commission_rate=0.0,
        commission_min=0.0,
        min_trade=0.0,
        tax_rate=0.19,
    )
    dates = pd.date_range("2024-11-30", periods=3, freq="ME", name="date")
    returns = pd.DataFrame(
        [(0.5, 0.0, 0.0), (0.0, 0.0, 0.0), (0.0, 0.0, 0.0)], index=dates, columns=list(ASSETS)
    )
    frame = PortfolioSimulator(params).run(returns, Calendar()).frame

    assert frame["tax"].tolist() == pytest.approx([0.0, 0.0, 356.25])
    assert frame["value"].iloc[2] == pytest.approx(150_000.0 - 356.25)
    assert frame["w_stocks"].iloc[2] == pytest.approx(90_000.0 / (150_000.0 - 356.25))
    assert frame["net_value"].iloc[2] == pytest.approx(150_000.0 - 356.25 - 5_343.75)
