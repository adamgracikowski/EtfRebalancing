import pandas as pd
import pytest

from swd import (
    CRITERIA,
    Evaluator,
    MonteCarlo,
    Params,
    PortfolioSimulator,
    Rule,
    VariantResult,
    make_rule,
    process_pool,
    run_variant,
    run_variants,
    synthetic_returns,
)

MONTECARLO = MonteCarlo(n=5, months=24, seed=3)
PARAMS = Params(horizon_years=2)


@pytest.fixture(scope="module")
def returns() -> pd.DataFrame:
    return synthetic_returns()


def assert_same(first, second):
    assert first.rule == second.rule
    pd.testing.assert_frame_equal(first.summary, second.summary)
    pd.testing.assert_frame_equal(first.value_bands, second.value_bands)


def test_run_variant_matches_manual_evaluation(returns):
    rule = make_rule(Rule.A2, PARAMS)
    simulator, evaluator = PortfolioSimulator(PARAMS), Evaluator(PARAMS)
    histories = [simulator.run(path, rule) for path in MONTECARLO.paths(returns)]
    expected = VariantResult(Rule.A2, histories, [evaluator.evaluate(h) for h in histories])
    result = run_variant(returns, PARAMS, "A2", MONTECARLO)
    assert_same(result, expected.aggregate())
    assert list(result.criteria().index) == list(CRITERIA)


def test_run_variant_draws_paths_for_the_horizon(returns):
    result = run_variant(returns, Params(horizon_years=1), Rule.A0)
    assert len(result.value_bands) == 12


def test_run_variants_keeps_the_order_of_codes(returns):
    results = run_variants(returns, PARAMS, ("A3", "A1"), MONTECARLO)
    assert list(results) == ["A3", "A1"]
    assert [result.rule for result in results.values()] == [Rule.A3, Rule.A1]
    assert list(run_variants(returns, PARAMS, montecarlo=MONTECARLO)) == [r.value for r in Rule]


def test_process_pool_gives_the_same_results(returns):
    sequential = run_variants(returns, PARAMS, montecarlo=MONTECARLO)
    with process_pool(2) as pool:
        parallel = run_variants(returns, PARAMS, montecarlo=MONTECARLO, executor=pool)
    assert list(parallel) == list(sequential)
    for code, result in sequential.items():
        assert_same(parallel[code], result)
