import pytest

from swd import (
    MonteCarlo,
    Params,
    PortfolioSimulator,
    Rule,
    make_rule,
    run_variant,
    synthetic_returns,
)
from swd.calibration import K4_MODES, RecordedRule, evaluate_rule, evaluate_rules


def test_recorded_rule_tracks_rebalancing_dates_without_altering_history():
    params = Params(delta=0.03)
    returns = synthetic_returns(months=36, seed=7)
    simulator = PortfolioSimulator(params)

    for code in Rule:
        plain_history = simulator.run(returns, make_rule(code, params))
        recorded = RecordedRule(make_rule(code, params))
        rec_history = simulator.run(returns, recorded)
        assert rec_history.rule == plain_history.rule
        assert rec_history.frame.equals(plain_history.frame)

        if code in (Rule.A0, Rule.A3):
            assert recorded.rebalanced == set()
        elif code == Rule.A1:
            assert all(ts.month == 1 for ts in recorded.rebalanced)
            assert len(recorded.rebalanced) >= 2


def test_evaluate_rule_matches_pipeline_and_computes_k4_modes():
    params = Params()
    returns = synthetic_returns(months=48, seed=11)
    mc = MonteCarlo(n=4, block=12, months=36, seed=42)

    evaluations = evaluate_rules(returns, params, montecarlo=mc)
    assert list(evaluations) == ["A0", "A1", "A2", "A3"]

    for code in Rule:
        ev = evaluations[code.value]
        expected = run_variant(returns, params, code, montecarlo=mc)
        assert ev.summary.summary.equals(expected.summary)
        assert ev.criteria("card").equals(expected.criteria())
        assert set(ev.k4_modes) == set(K4_MODES)

    assert evaluations["A0"].rebalances_per_year == 0.0
    assert evaluations["A0"].k4_modes["rebalancing_only"] == 0.0
    assert evaluations["A0"].k4_modes["active_decisions"] == 0.0

    assert evaluations["A3"].rebalances_per_year == 0.0
    assert evaluations["A3"].k4_modes["rebalancing_only"] == 0.0
    assert evaluations["A3"].k4_modes["active_decisions"] > 10.0

    for active_code in ("A1", "A2"):
        ev = evaluations[active_code]
        assert ev.rebalances_per_year > 0.0
        assert ev.k4_modes["rebalancing_only"] > 0.0
        assert ev.k4_modes["rebalancing_only"] == pytest.approx(ev.k4_modes["active_decisions"])
        assert ev.k4_modes["rebalancing_only"] < ev.k4_modes["card"]


def test_a3_active_decisions_zero_without_monthly_contributions():
    params = Params(monthly_contribution=0.0)
    returns = synthetic_returns(months=36, seed=5)
    mc = MonteCarlo(n=2, block=12, months=24, seed=42)
    ev = evaluate_rule(returns, params, Rule.A3, montecarlo=mc)
    assert ev.k4_modes["active_decisions"] == 0.0

    with pytest.raises(ValueError, match="unknown k4_mode"):
        ev.criteria("nonexistent")
