import pandas as pd
import pytest

from swd import MonteCarlo, Params, Rule, synthetic_returns
from swd.calibration import (
    ahead_counts,
    ahp_winner_changes,
    costs_tax_sensitivity,
    run_seed,
    run_seeds,
    seed_mean,
    stack,
    winner_counts,
)


def _ranking(rows):
    return pd.DataFrame(rows, columns=["seed", "profile", "rule", "rank"])


def test_winner_counts_counts_seeds_per_group():
    ranking = _ranking(
        [
            (1, "p", "A0", 1),
            (1, "p", "A1", 2),
            (1, "p", "A2", 3),
            (1, "p", "A3", 4),
            (2, "p", "A0", 2),
            (2, "p", "A1", 3),
            (2, "p", "A2", 4),
            (2, "p", "A3", 1),
            (3, "p", "A0", 1),
            (3, "p", "A1", 2),
            (3, "p", "A2", 3),
            (3, "p", "A3", 4),
        ]
    )
    counts = winner_counts(ranking, ["profile"]).set_index("rule")
    assert counts["wins"].to_dict() == {"A0": 2, "A1": 0, "A2": 0, "A3": 1}
    assert (counts["seeds"] == 3).all()


def test_ahead_counts_compares_two_rules_per_seed():
    ranking = _ranking(
        [
            (1, "p", "A1", 2),
            (1, "p", "A2", 1),
            (2, "p", "A1", 1),
            (2, "p", "A2", 3),
            (3, "p", "A1", 4),
            (3, "p", "A2", 2),
        ]
    )
    counts = ahead_counts(ranking, ["profile"], "A2", "A1")
    assert counts.to_dict("records") == [{"profile": "p", "ahead": 2, "seeds": 3}]


def test_seed_mean_averages_numeric_columns_over_seeds():
    frame = pd.DataFrame(
        {
            "seed": [1, 2, 1, 2],
            "rule": ["A0", "A0", "A1", "A1"],
            "score": [0.2, 0.4, 0.6, 1.0],
            "flag": [True, False, True, True],
        }
    )
    mean = seed_mean(frame, ["rule"])
    assert list(mean.columns) == ["rule", "score"]
    assert mean.set_index("rule")["score"].to_dict() == pytest.approx({"A0": 0.3, "A1": 0.8})


def test_run_seeds_repeats_every_analysis_and_matches_single_seed_run():
    params = Params()
    returns = synthetic_returns(months=48, seed=5)
    deltas = (0.03, 0.05, 0.10)
    runs = run_seeds(
        returns, params, seeds=(42, 7), n_paths=3, block=12, deltas=deltas, candidates=deltas
    )
    assert [run.seed for run in runs] == [42, 7]

    # A seed run equals the standalone analysis on a MonteCarlo with the same seed.
    mc = MonteCarlo(n=3, block=12, months=params.months, seed=7)
    direct = costs_tax_sensitivity(returns, params, montecarlo=mc)
    pd.testing.assert_frame_equal(runs[1].cost_tax.ranking, direct.ranking)

    single = run_seed(
        returns, params, seed=42, n_paths=3, block=12, deltas=deltas, candidates=deltas
    )
    pd.testing.assert_frame_equal(single.delta.ranking, runs[0].delta.ranking)

    ranking = stack(runs, "delta.ranking")
    assert list(ranking.columns[:1]) == ["seed"]
    assert len(ranking) == len(runs[0].delta.ranking) + len(runs[1].delta.ranking)
    # Different seeds draw different paths.
    k1 = stack(runs, "cost_tax.metrics").pivot_table(
        index=["case", "rule"], columns="seed", values="k1_p50"
    )
    assert not (k1[42] == k1[7]).all()

    changes = ahp_winner_changes(stack(runs, "ahp"))
    assert len(changes) == 2 * 2 * 3
    assert set(changes["winner"]) <= {code.value for code in Rule}
    assert changes["winner_changes"].between(0, 8).all()


def test_run_seeds_rejects_empty_seeds():
    with pytest.raises(ValueError, match="seeds"):
        run_seeds(synthetic_returns(months=24, seed=1), seeds=())
