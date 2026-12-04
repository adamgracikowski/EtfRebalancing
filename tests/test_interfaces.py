"""Contract tests: every component returns data in the agreed format.

They hold for the stubs and must keep holding for the real implementations.
"""

import numpy as np
import pandas as pd
import pytest

from swd import (
    ASSETS,
    CRITERIA,
    HISTORY_COLUMNS,
    PERCENTILES,
    PROFILES,
    RANKING_STATISTICS,
    Ahp,
    Evaluator,
    History,
    Metrics,
    MonteCarlo,
    Params,
    Ranker,
    RebalancingRule,
    Rule,
    Simulator,
    StubSimulator,
    VariantResult,
    load_returns,
    make_rule,
    synthetic_returns,
)


@pytest.fixture
def returns() -> pd.DataFrame:
    return synthetic_returns(months=60, seed=1)


@pytest.fixture
def params() -> Params:
    return Params()


def assert_returns_format(frame: pd.DataFrame) -> None:
    assert isinstance(frame.index, pd.DatetimeIndex)
    assert frame.index.name == "date"
    assert frame.index.is_month_end.all()
    assert list(frame.columns) == list(ASSETS)
    assert frame.notna().all().all()


def test_synthetic_returns_format_and_reproducibility():
    frame = synthetic_returns(months=24, seed=7)
    assert_returns_format(frame)
    assert len(frame) == 24
    pd.testing.assert_frame_equal(frame, synthetic_returns(months=24, seed=7))


def test_load_returns_reads_csv(tmp_path, returns):
    path = tmp_path / "returns.csv"
    returns.to_csv(path)
    loaded = load_returns(path)
    assert_returns_format(loaded)
    pd.testing.assert_frame_equal(loaded, returns, check_freq=False)


def test_load_returns_rejects_missing_column(tmp_path, returns):
    path = tmp_path / "returns.csv"
    returns.drop(columns="gold").to_csv(path)
    with pytest.raises(ValueError, match="gold"):
        load_returns(path)


@pytest.mark.parametrize("code", list(Rule))
def test_rules_keep_contract(code, params):
    rule = make_rule(code, params)
    assert isinstance(rule, RebalancingRule)
    assert rule.code == code
    values = np.array([700.0, 200.0, 100.0])
    trades = rule.target_trades(pd.Timestamp("2020-01-31"), values, np.array([0.6, 0.3, 0.1]), 50.0)
    assert trades.shape == (len(ASSETS),)
    assert trades.sum() == pytest.approx(50.0)


def test_make_rule_accepts_string_and_passes_delta():
    rule = make_rule("A2", Params(delta=0.1))
    assert rule.code == Rule.A2
    assert rule.delta == 0.1


@pytest.mark.parametrize("code", list(Rule))
def test_simulator_history_format(code, params, returns):
    simulator = StubSimulator(params)
    assert isinstance(simulator, Simulator)
    history = simulator.run(returns, make_rule(code, params))
    assert isinstance(history, History)
    assert history.rule == code
    frame = history.frame
    assert list(frame.columns) == list(HISTORY_COLUMNS)
    pd.testing.assert_index_equal(frame.index, returns.index)
    weights = frame[[f"w_{asset}" for asset in ASSETS]].sum(axis=1)
    np.testing.assert_allclose(weights, 1.0)
    assert (frame["net_value"] <= frame["value"] + 1e-9).all()
    assert (frame["cash"] <= frame["value"] + 1e-9).all()
    assert (frame[["cash", "trades", "tax", "commission"]] >= 0).all().all()
    assert frame["trades"].iloc[0] > 0


def test_monte_carlo_paths_format_and_reproducibility(returns):
    paths = MonteCarlo(n=3, months=24, seed=5).paths(returns)
    assert len(paths) == 3
    for path in paths:
        assert_returns_format(path)
        assert len(path) == 24
        assert path.index[0] == returns.index[-1] + pd.offsets.MonthEnd(1)
    again = MonteCarlo(n=3, months=24, seed=5).paths(returns)
    for first, second in zip(paths, again, strict=True):
        pd.testing.assert_frame_equal(first, second)
    other = MonteCarlo(n=3, months=24, seed=6).paths(returns)
    assert not paths[0].equals(other[0])


def test_monte_carlo_rejects_non_positive_sizes():
    with pytest.raises(ValueError):
        MonteCarlo(n=0)


def test_evaluator_returns_metrics(params, returns):
    history = StubSimulator(params).run(returns, make_rule(Rule.A0, params))
    metrics = Evaluator(params).evaluate(history)
    assert isinstance(metrics, Metrics)
    assert list(metrics.criteria()) == list(CRITERIA)
    assert np.isfinite(metrics.as_series().to_numpy(dtype=float)).all()
    assert metrics.k1 == pytest.approx(history.frame["net_value"].iloc[-1])


def test_ahp_weights_and_profiles():
    for name in PROFILES:
        ahp = Ahp.from_profile(name)
        assert ahp.weights.shape == (len(CRITERIA),)
        assert ahp.weights.sum() == pytest.approx(1.0)
        assert ahp.cr >= 0
        assert isinstance(ahp.is_consistent, bool)


def test_ahp_rejects_wrong_shape():
    with pytest.raises(ValueError):
        Ahp(np.ones((3, 3)))


def test_ranker_output_format():
    results = pd.DataFrame(
        {
            "K1": [3.0, 4.0, 5.0, 6.0],
            "K2": [0.1, 0.3, 0.2, 0.4],
            "K3": [0.01, 0.02, 0.03, 0.04],
            "K4": 1.0,
        },
        index=[r.value for r in Rule],
    )
    ranking = Ranker(np.full(4, 0.25), mdd_limit=0.25).rank(results)
    assert set(ranking.index) == {r.value for r in Rule}
    assert list(ranking.columns) == ["score", "rank", "mdd_breach"]
    assert sorted(ranking["rank"]) == [1, 2, 3, 4]
    assert ranking["rank"].is_monotonic_increasing
    assert ranking["score"].between(0, 1).all()
    assert ranking["mdd_breach"].to_dict() == {"A0": False, "A1": True, "A2": False, "A3": True}


def test_ranker_rejects_bad_weights():
    with pytest.raises(ValueError):
        Ranker(np.array([0.5, 0.5, 0.5, 0.5]))


def test_full_pipeline(params, returns):
    """Smoke test of the whole flow: scenarios, simulation, metrics, AHP and ranking."""
    paths = MonteCarlo(n=5, months=36, seed=3).paths(returns)
    simulator = StubSimulator(params)
    evaluator = Evaluator(params)
    variants = {}
    for code in Rule:
        rule = make_rule(code, params)
        histories = [simulator.run(path, rule) for path in paths]
        variants[code] = VariantResult(code, histories, [evaluator.evaluate(h) for h in histories])

    summary = variants[Rule.A1].summary()
    assert list(summary.columns) == [*PERCENTILES, "mean"]
    assert set(CRITERIA) <= set(summary.index)
    assert (summary["p10"] <= summary["p50"]).all()
    assert (summary["p50"] <= summary["p90"]).all()

    criteria = variants[Rule.A1].criteria()
    assert list(criteria.index) == list(CRITERIA)
    for code, stat in RANKING_STATISTICS.items():
        assert criteria[code] == pytest.approx(summary.at[code, stat])

    bands = variants[Rule.A1].value_bands()
    assert list(bands.columns) == list(PERCENTILES)
    pd.testing.assert_index_equal(bands.index, paths[0].index)

    aggregated = variants[Rule.A1].aggregate()
    assert aggregated.rule == Rule.A1
    pd.testing.assert_frame_equal(aggregated.summary, summary)
    pd.testing.assert_frame_equal(aggregated.value_bands, bands)
    pd.testing.assert_series_equal(aggregated.criteria(), criteria)

    results = pd.DataFrame({code.value: v.criteria() for code, v in variants.items()}).T
    ranking = Ranker(Ahp.from_profile("balanced").weights, params.mdd_limit).rank(results)
    assert set(ranking.index) == {r.value for r in Rule}
