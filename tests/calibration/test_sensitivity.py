import numpy as np
import pytest

from swd import PROFILES, Ahp, MonteCarlo, Params, Rule, synthetic_returns
from swd.calibration import (
    COST_TAX_CASES,
    K4_MODES,
    ahp_sensitivity,
    costs_tax_sensitivity,
    k4_sensitivity,
    perturb_weight,
    seed_sensitivity,
)


def test_perturb_weight_renormalizes_and_preserves_other_ratios():
    weights = np.array([0.4, 0.3, 0.2, 0.1])
    up = perturb_weight(weights, 0, 1.10)
    assert up.sum() == pytest.approx(1.0)
    assert up[0] > weights[0]
    assert up[1] / up[2] == pytest.approx(weights[1] / weights[2])
    assert up[2] / up[3] == pytest.approx(weights[2] / weights[3])

    with pytest.raises(ValueError):
        perturb_weight(np.array([0.5, 0.5]), 0, 1.1)
    with pytest.raises(ValueError):
        perturb_weight(weights, 4, 1.1)
    with pytest.raises(ValueError):
        perturb_weight(weights, 0, 0.0)


def test_costs_tax_ahp_k4_and_seed_sensitivity():
    params = Params()
    returns = synthetic_returns(months=48, seed=21)
    mc = MonteCarlo(n=3, block=12, months=24, seed=42)

    cost_tax = costs_tax_sensitivity(returns, params, montecarlo=mc)
    assert len(cost_tax.metrics) == len(COST_TAX_CASES) * len(Rule)
    assert len(cost_tax.ranking) == len(COST_TAX_CASES) * len(PROFILES) * len(Rule)

    zero_friction = cost_tax.metrics[cost_tax.metrics["case"] == "ike_zero_commission"]
    assert (zero_friction["tax_p50"] == 0.0).all()
    assert (zero_friction["commission_p50"] == 0.0).all()

    ref_rank = cost_tax.ranking[cost_tax.ranking["case"] == COST_TAX_CASES[0].key]
    assert not ref_rank["winner_changed"].any()
    assert not ref_rank["order_changed"].any()

    by_account = {
        "regular": cost_tax.evaluations["regular_commission"],
        "ike": cost_tax.evaluations["ike_commission"],
    }

    ahp_df = ahp_sensitivity(by_account, mdd_limit=params.mdd_limit)
    # 2 accounts x 3 profiles x (1 baseline + 4 * 2 perturbations) x 4 rules = 216 rows.
    assert len(ahp_df) == 2 * len(PROFILES) * 9 * len(Rule)
    weight_sums = ahp_df[["w_K1", "w_K2", "w_K3", "w_K4"]].sum(axis=1)
    assert np.allclose(weight_sums, 1.0)
    base_rows = ahp_df[ahp_df["criterion"] == "baseline"]
    assert not base_rows["order_changed"].any()
    for profile in PROFILES:
        prof_row = base_rows[
            (base_rows["account"] == "regular") & (base_rows["profile"] == profile)
        ].iloc[0]
        assert np.allclose(
            [prof_row["w_K1"], prof_row["w_K2"], prof_row["w_K3"], prof_row["w_K4"]],
            Ahp.from_profile(profile).weights,
        )

    k4_df = k4_sensitivity(by_account, mdd_limit=params.mdd_limit)
    assert len(k4_df) == 2 * len(PROFILES) * len(K4_MODES) * len(Rule)
    contrib_sums = k4_df[["contrib_K1", "contrib_K2", "contrib_K3", "contrib_K4"]].sum(axis=1)
    assert np.allclose(contrib_sums, k4_df["score"])
    reb_only = k4_df[(k4_df["account"] == "regular") & (k4_df["k4_mode"] == "rebalancing_only")]
    assert (reb_only[reb_only["rule"].isin(["A0", "A3"])]["k4_value"] == 0.0).all()
    act_only = k4_df[(k4_df["account"] == "regular") & (k4_df["k4_mode"] == "active_decisions")]
    assert (act_only[act_only["rule"] == "A0"]["k4_value"] == 0.0).all()
    assert (act_only[act_only["rule"] == "A3"]["k4_value"] > 0.0).all()

    seeds_df = seed_sensitivity(
        returns,
        params,
        seeds=(42, 7),
        n_paths=3,
        block=12,
        baseline_evaluations=by_account["regular"],
    )
    assert len(seeds_df) == 2 * len(PROFILES) * len(Rule)
    assert not seeds_df[seeds_df["seed"] == 42]["order_changed"].any()
    k1_42 = seeds_df[(seeds_df["seed"] == 42) & (seeds_df["profile"] == "cautious")]["k1_p50"]
    k1_7 = seeds_df[(seeds_df["seed"] == 7) & (seeds_df["profile"] == "cautious")]["k1_p50"]
    assert not np.allclose(k1_42.to_numpy(), k1_7.to_numpy())
