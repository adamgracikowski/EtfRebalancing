import numpy as np
import pandas as pd
import pytest

from swd import BuyAndHold, Calendar, CashFlow, Params, Rule, Threshold, make_rule

TARGET = np.array([0.6, 0.3, 0.1])
JAN = pd.Timestamp("2025-01-31")
FEB = pd.Timestamp("2025-02-28")


def test_buy_and_hold_splits_cash_by_target_without_sales():
    rule = BuyAndHold()
    values = np.array([72_000.0, 30_000.0, 9_500.0])
    trades = rule.target_trades(JAN, values, TARGET, 1_000.0)
    np.testing.assert_allclose(trades, [600.0, 300.0, 100.0])
    assert (trades >= 0).all()


def test_calendar_rebalances_only_in_january():
    rule = Calendar()
    values = np.array([72_000.0, 30_000.0, 9_500.0])

    jan_trades = rule.target_trades(JAN, values, TARGET, 0.0)
    np.testing.assert_allclose(jan_trades, [-5_100.0, 3_450.0, 1_650.0])

    feb_trades = rule.target_trades(FEB, values, TARGET, 1_000.0)
    np.testing.assert_allclose(feb_trades, [600.0, 300.0, 100.0])
    assert (feb_trades >= 0).all()


def test_calendar_invests_initial_capital_by_target_even_in_january():
    rule = Calendar()
    trades = rule.target_trades(JAN, np.zeros(3), TARGET, 100_000.0)
    np.testing.assert_allclose(trades, [60_000.0, 30_000.0, 10_000.0])


def test_threshold_validates_delta():
    with pytest.raises(ValueError, match="delta"):
        Threshold(0.0)
    with pytest.raises(ValueError, match="delta"):
        Threshold(1.0)
    with pytest.raises(ValueError, match="delta"):
        Threshold(-0.05)


def test_threshold_skips_rebalance_at_or_below_delta():
    rule = Threshold(delta=0.05)
    # Problem card example: stocks 64.6%, bonds 26.9%, gold 8.5% -> max drift 4.6 p.p. <= 5 p.p.
    card_values = np.array([72_000.0, 30_000.0, 9_500.0])
    np.testing.assert_allclose(rule.target_trades(FEB, card_values, TARGET, 0.0), [0.0, 0.0, 0.0])
    np.testing.assert_allclose(
        rule.target_trades(FEB, card_values, TARGET, 1_000.0), [600.0, 300.0, 100.0]
    )

    # Exact boundary: drift == 0.05 does not trigger rebalancing.
    boundary_values = np.array([65_000.0, 25_000.0, 10_000.0])
    np.testing.assert_allclose(
        rule.target_trades(FEB, boundary_values, TARGET, 0.0), [0.0, 0.0, 0.0]
    )


def test_threshold_rebalances_above_delta():
    rule = Threshold(delta=0.05)
    # Stocks 66%, bonds 24%, gold 10% -> drift 6 p.p. > 5 p.p.
    values = np.array([66_000.0, 24_000.0, 10_000.0])
    trades = rule.target_trades(FEB, values, TARGET, 0.0)
    np.testing.assert_allclose(trades, [-6_000.0, 6_000.0, 0.0])

    # With cash available, rebalances total (values + cash) to target weights.
    trades_with_cash = rule.target_trades(FEB, values, TARGET, 1_000.0)
    np.testing.assert_allclose(trades_with_cash, [-5_400.0, 6_300.0, 100.0])


def test_threshold_invests_initial_capital_by_target():
    rule = Threshold(delta=0.05)
    trades = rule.target_trades(FEB, np.zeros(3), TARGET, 100_000.0)
    np.testing.assert_allclose(trades, [60_000.0, 30_000.0, 10_000.0])


def test_cash_flow_invests_initial_capital_by_target():
    rule = CashFlow()
    trades = rule.target_trades(FEB, np.zeros(3), TARGET, 100_000.0)
    np.testing.assert_allclose(trades, [60_000.0, 30_000.0, 10_000.0])


def test_cash_flow_directs_entire_cash_to_most_underweight_class():
    rule = CashFlow()
    # Problem card example: bonds underweight by 3.1 p.p., gold by 1.5 p.p.
    values = np.array([72_000.0, 30_000.0, 9_500.0])
    trades = rule.target_trades(FEB, values, TARGET, 1_000.0)
    np.testing.assert_allclose(trades, [0.0, 1_000.0, 0.0])
    assert (trades >= 0).all()


def test_cash_flow_returns_zeros_when_no_cash():
    rule = CashFlow()
    values = np.array([72_000.0, 30_000.0, 9_500.0])
    trades = rule.target_trades(FEB, values, TARGET, 0.0)
    np.testing.assert_allclose(trades, [0.0, 0.0, 0.0])


@pytest.mark.parametrize("code", list(Rule))
def test_all_rules_sum_to_cash_across_months(code):
    rule = make_rule(code, Params(delta=0.05))
    values = np.array([72_000.0, 30_000.0, 9_500.0])
    for date in (JAN, FEB):
        for cash in (0.0, 1_000.0):
            trades = rule.target_trades(date, values, TARGET, cash)
            assert trades.sum() == pytest.approx(cash)


def test_rebalances_flag_matches_rule_conditions():
    drifted = np.array([66_000.0, 24_000.0, 10_000.0])
    within_delta = np.array([64_000.0, 26_000.0, 10_000.0])

    assert not BuyAndHold().rebalances(JAN, drifted, TARGET)
    assert not CashFlow().rebalances(JAN, drifted, TARGET)

    cal = Calendar()
    assert not cal.rebalances(JAN, np.zeros(3), TARGET)
    assert cal.rebalances(JAN, within_delta, TARGET)
    assert not cal.rebalances(FEB, drifted, TARGET)

    thr = Threshold(0.05)
    assert not thr.rebalances(JAN, np.zeros(3), TARGET)
    assert not thr.rebalances(JAN, within_delta, TARGET)
    assert thr.rebalances(FEB, drifted, TARGET)
