import pytest

from swd import PROFILES, MonteCarlo, Params, Rule, synthetic_returns
from swd.calibration import calibrate_delta, evaluate_rules


def test_calibrate_delta_tables_and_monotonic_rebalancing_frequency():
    params = Params(delta=0.05)
    returns = synthetic_returns(months=60, seed=19)
    mc = MonteCarlo(n=4, block=12, months=36, seed=42)
    deltas = (0.02, 0.05, 0.12)
    candidates = (0.02, 0.05, 0.12)

    result = calibrate_delta(
        returns,
        params=params,
        deltas=deltas,
        candidates=candidates,
        montecarlo=mc,
    )

    # 2 accounts x (3 reference rules + 3 deltas) = 12 metric rows.
    assert len(result.metrics) == 2 * (3 + len(deltas))
    # 2 accounts x 3 candidates x 3 profiles x 4 rules = 72 ranking rows.
    assert len(result.ranking) == 2 * len(candidates) * len(PROFILES) * len(Rule)

    reg_a2 = result.metrics[
        (result.metrics["account"] == "regular") & (result.metrics["rule"] == "A2")
    ].sort_values("delta")
    assert list(reg_a2["is_candidate"]) == [True, True, True]
    # Tighter threshold triggers at least as often and keeps lower or equal drift.
    assert reg_a2["rebalances_per_year"].iloc[0] >= reg_a2["rebalances_per_year"].iloc[-1]
    assert reg_a2["k3_mean"].iloc[0] <= reg_a2["k3_mean"].iloc[-1]


def test_calibrate_delta_reuses_precomputed_baseline_identically():
    params = Params(delta=0.05)
    returns = synthetic_returns(months=48, seed=3)
    mc = MonteCarlo(n=3, block=12, months=24, seed=42)
    baseline = {
        "regular": evaluate_rules(returns, params, montecarlo=mc),
        "ike": evaluate_rules(returns, Params(delta=0.05, tax_rate=0.0), montecarlo=mc),
    }

    fresh = calibrate_delta(
        returns, params, deltas=(0.03, 0.05, 0.10), candidates=(0.03, 0.05), montecarlo=mc
    )
    reused = calibrate_delta(
        returns,
        params,
        deltas=(0.03, 0.05, 0.10),
        candidates=(0.03, 0.05),
        montecarlo=mc,
        baseline_by_account=baseline,
    )
    assert fresh.metrics.equals(reused.metrics)
    assert fresh.ranking.equals(reused.ranking)


def test_calibrate_delta_validates_inputs():
    returns = synthetic_returns(months=24, seed=1)
    with pytest.raises(ValueError, match="must not be empty"):
        calibrate_delta(returns, deltas=())
    with pytest.raises(ValueError, match="candidates must belong to deltas"):
        calibrate_delta(returns, deltas=(0.03, 0.05), candidates=(0.03, 0.10))
