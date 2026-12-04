from itertools import pairwise

import numpy as np
import pandas as pd
import pytest

from swd import (
    CRITERIA,
    PAIRS,
    PROFILES,
    SAATY_SCALE,
    Ahp,
    Ranker,
    Rule,
    comparison_matrix,
    nearest_saaty,
    saaty_towards,
)
from swd.ahp import CR_THRESHOLD, PROFILE_COMPARISONS, RANDOM_INDEX

RULES = [r.value for r in Rule]


def power_method(matrix: np.ndarray, iterations: int = 1000) -> tuple[np.ndarray, float]:
    """Principal eigenvector (sum 1) and eigenvalue by power iteration, independent of eig."""
    vector = np.full(len(matrix), 1 / len(matrix))
    for _ in range(iterations):
        vector = matrix @ vector
        vector /= vector.sum()
    eigenvalue = float((matrix @ vector).sum() / vector.sum())
    return vector, eigenvalue


def test_consistent_matrix_recovers_weights():
    weights = np.array([0.4, 0.3, 0.2, 0.1])
    ahp = Ahp(np.outer(weights, 1 / weights))
    assert ahp.weights == pytest.approx(weights)
    assert ahp.lambda_max == pytest.approx(4.0)
    assert ahp.cr == pytest.approx(0.0, abs=1e-12)
    assert ahp.is_consistent


def test_equal_comparisons_give_equal_weights():
    ahp = Ahp(np.ones((4, 4)))
    assert ahp.weights == pytest.approx(np.full(4, 0.25))
    assert ahp.cr == pytest.approx(0.0, abs=1e-12)


def test_inconsistent_matrix_matches_power_method():
    # K1 > K2 > K3 but K3 > K1: a strongly intransitive judgement.
    matrix = comparison_matrix([5, 1 / 5, 3, 7, 1, 1 / 2])
    ahp = Ahp(matrix)
    vector, eigenvalue = power_method(matrix)
    assert ahp.weights == pytest.approx(vector, abs=1e-9)
    assert ahp.lambda_max == pytest.approx(eigenvalue, abs=1e-9)
    assert ahp.ci == pytest.approx((eigenvalue - 4) / 3)
    assert ahp.cr == pytest.approx((eigenvalue - 4) / 3 / RANDOM_INDEX[4])
    assert ahp.cr >= CR_THRESHOLD
    assert not ahp.is_consistent


def test_random_index_matches_saaty_table():
    assert {n: RANDOM_INDEX[n] for n in range(3, 8)} == {
        3: 0.58,
        4: 0.90,
        5: 1.12,
        6: 1.24,
        7: 1.32,
    }


@pytest.mark.parametrize("x", [2.0, 3.0, 5.0])
def test_circulant_matrix_has_analytic_eigenvalue_and_cr(x):
    # The reciprocal circulant matrix with first row (1, x, 1, 1/x) has the principal
    # eigenvector of ones and the eigenvalue 1 + x + 1 + 1/x, so the expected values are
    # derived by hand, independently of the implementation and of RANDOM_INDEX.
    row = [1.0, x, 1.0, 1 / x]
    matrix = np.array([np.roll(row, shift) for shift in range(4)])
    ahp = Ahp(matrix)
    lambda_max = 2 + x + 1 / x
    assert ahp.weights == pytest.approx(np.full(4, 0.25))
    assert ahp.lambda_max == pytest.approx(lambda_max)
    assert ahp.ci == pytest.approx((lambda_max - 4) / 3)
    assert ahp.cr == pytest.approx((lambda_max - 4) / 3 / 0.90)


def test_circulant_cr_values():
    # x = 2: CI = 0.5 / 3, CR = 0.185185...
    matrix = np.array([np.roll([1.0, 2.0, 1.0, 0.5], shift) for shift in range(4)])
    assert Ahp(matrix).cr == pytest.approx(0.185185185, abs=1e-9)


def test_ahp_keeps_a_read_only_copy_of_the_matrix():
    matrix = comparison_matrix([2, 3, 4, 2, 3, 2])
    ahp = Ahp(matrix)
    assert ahp.matrix is not matrix
    matrix[0, 1] = 9.0
    assert ahp.matrix[0, 1] == 2.0
    with pytest.raises(ValueError):
        ahp.matrix[0, 1] = 5.0


@pytest.mark.parametrize("name", list(PROFILES))
def test_profiles_are_read_only(name):
    assert Ahp.from_profile(name).matrix is not PROFILES[name]
    with pytest.raises(ValueError):
        PROFILES[name][0, 1] = 9.0


def test_comparison_matrix_layout():
    matrix = comparison_matrix([2, 3, 4, 5, 6, 7])
    index = {code: i for i, code in enumerate(CRITERIA)}
    for (first, second), value in zip(PAIRS, [2, 3, 4, 5, 6, 7], strict=True):
        assert matrix[index[first], index[second]] == value
        assert matrix[index[second], index[first]] == pytest.approx(1 / value)
    assert np.diag(matrix) == pytest.approx(np.ones(4))


def test_from_comparisons_equals_matrix_constructor():
    values = [1 / 3, 1 / 2, 2, 2, 4, 3]
    assert Ahp.from_comparisons(values).weights == pytest.approx(
        Ahp(comparison_matrix(values)).weights
    )


@pytest.mark.parametrize("factor", [1 / 6, 6])
@pytest.mark.parametrize("pair", range(len(PAIRS)))
def test_worst_pair_finds_perturbed_comparison(pair, factor):
    weights = np.array([0.4, 0.3, 0.2, 0.1])
    index = {code: i for i, code in enumerate(CRITERIA)}
    consistent = [weights[index[a]] / weights[index[b]] for a, b in PAIRS]
    comparisons = list(consistent)
    comparisons[pair] = float(np.clip(consistent[pair] * factor, 1 / 9, 9))
    ahp = Ahp.from_comparisons(comparisons)
    worst, suggestion = ahp.worst_pair()
    assert worst == pair
    # The hint moves the comparison back towards the consistent value and lowers CR.
    low, high = sorted([comparisons[pair], consistent[pair]])
    assert low < suggestion < high
    comparisons[pair] = suggestion
    assert Ahp.from_comparisons(comparisons).cr < ahp.cr


def test_worst_pair_of_consistent_matrix_suggests_the_same_value():
    ahp = Ahp.from_comparisons([2, 4, 8, 2, 4, 2])
    worst, suggestion = ahp.worst_pair()
    assert suggestion == pytest.approx([2, 4, 8, 2, 4, 2][worst])


def test_revision_suggests_a_scale_value_towards_the_weights():
    # K1 > K2 > K3 strongly, but K3 > K1: an intransitive set of judgements.
    comparisons = [9, 1 / 9, 4, 9, 3, 2]
    ahp = Ahp.from_comparisons(comparisons)
    assert not ahp.is_consistent
    worst, suggestion = ahp.revision()
    first_worst, consistent = ahp.worst_pair()
    assert worst == first_worst
    assert suggestion in SAATY_SCALE
    assert suggestion != comparisons[worst]
    # The suggestion moves from the current comparison towards the consistent value.
    assert (suggestion > comparisons[worst]) == (consistent > comparisons[worst])


def test_saaty_scale_is_descending_and_reciprocal():
    assert len(SAATY_SCALE) == 17
    assert SAATY_SCALE[0] == 9 and SAATY_SCALE[8] == 1
    assert SAATY_SCALE[-1] == pytest.approx(1 / 9)
    assert all(a > b for a, b in pairwise(SAATY_SCALE))
    for value, mirrored in zip(SAATY_SCALE, reversed(SAATY_SCALE), strict=True):
        assert value * mirrored == pytest.approx(1.0)


@pytest.mark.parametrize(("value", "expected"), [(2.4, 2.0), (0.3, 1 / 3), (12.0, 9.0), (1.1, 1.0)])
def test_nearest_saaty(value, expected):
    assert nearest_saaty(value) == pytest.approx(expected)


def test_scale_values_and_profiles_round_to_themselves():
    for value in SAATY_SCALE:
        assert nearest_saaty(value) == value
    for comparisons in PROFILE_COMPARISONS.values():
        for value in comparisons:
            assert nearest_saaty(value) == pytest.approx(value)


def test_nearest_saaty_rejects_non_positive_values():
    with pytest.raises(ValueError):
        nearest_saaty(0.0)


def test_saaty_towards_rounds_target():
    assert saaty_towards(1.0, 3.2) == 3.0
    assert saaty_towards(2.0, 0.26) == pytest.approx(1 / 4)


def test_saaty_towards_moves_at_least_one_step():
    # 3.3 rounds back to the current 3, so the hint moves one step up the scale.
    assert saaty_towards(3.0, 3.3) == 4.0
    assert saaty_towards(3.0, 2.8) == 2.0
    assert saaty_towards(1 / 2, 0.45) == pytest.approx(1 / 3)
    assert saaty_towards(9.0, 9.5) == 9.0


@pytest.mark.parametrize("name", list(PROFILES))
def test_profiles_are_consistent(name):
    ahp = Ahp.from_profile(name)
    assert ahp.is_consistent
    assert ahp.weights.sum() == pytest.approx(1.0)


def test_profile_weights():
    cautious = Ahp.from_profile("cautious").weights
    balanced = Ahp.from_profile("balanced").weights
    growth = Ahp.from_profile("growth").weights
    # cautious: K2 > K3 > K1 > K4
    assert cautious[1] > cautious[2] > cautious[0] > cautious[3]
    # balanced: K1 == K2 > K3 > K4
    assert balanced[0] == pytest.approx(balanced[1])
    assert balanced[1] > balanced[2] > balanced[3]
    # growth: K1 weighs more than all other criteria together
    assert growth[0] > 0.5
    assert set(PROFILES) == set(PROFILE_COMPARISONS)


@pytest.mark.parametrize(
    "matrix",
    [
        np.ones((3, 3)),
        -np.ones((4, 4)),
        np.full((4, 4), 2.0),
        comparison_matrix([2, 1, 1, 1, 1, 1]) * np.array([[1, 1, 1, 1]] * 3 + [[1, 1, 2, 1]]),
        comparison_matrix([10, 1, 1, 1, 1, 1]),
    ],
    ids=["shape", "negative", "diagonal", "not-reciprocal", "off-scale"],
)
def test_ahp_rejects_invalid_matrix(matrix):
    with pytest.raises(ValueError):
        Ahp(matrix)


@pytest.mark.parametrize("values", [[1, 1, 1, 1, 1], [0, 1, 1, 1, 1, 1]])
def test_comparison_matrix_rejects_invalid_values(values):
    with pytest.raises(ValueError):
        comparison_matrix(values)


@pytest.fixture
def results():
    return pd.DataFrame(
        {
            "K1": [150_000.0, 160_000.0, 158_000.0, 155_000.0],
            "K2": [0.40, 0.30, 0.25, 0.35],
            "K3": [0.08, 0.01, 0.02, 0.04],
            "K4": [3.0, 9.0, 4.0, 12.0],
        },
        index=RULES,
    )


def test_normalize_directions(results):
    normalized = Ranker(np.full(4, 0.25)).normalize(results)
    assert normalized["K1"].to_dict() == pytest.approx({"A0": 0.0, "A1": 1.0, "A2": 0.8, "A3": 0.5})
    assert normalized["K2"].to_dict() == pytest.approx(
        {"A0": 0.0, "A1": 2 / 3, "A2": 1.0, "A3": 1 / 3}
    )
    assert normalized["K3"].to_dict() == pytest.approx(
        {"A0": 0.0, "A1": 1.0, "A2": 6 / 7, "A3": 4 / 7}
    )
    assert normalized["K4"].to_dict() == pytest.approx(
        {"A0": 1.0, "A1": 1 / 3, "A2": 8 / 9, "A3": 0.0}
    )


def test_rank_by_weighted_sum(results):
    weights = np.array([0.4, 0.3, 0.2, 0.1])
    ranking = Ranker(weights).rank(results)
    normalized = Ranker(weights).normalize(results)
    expected = normalized.to_numpy() @ weights
    assert ranking.loc[RULES, "score"].to_numpy() == pytest.approx(expected)
    assert list(ranking.index) == ["A2", "A1", "A3", "A0"]
    assert list(ranking["rank"]) == [1, 2, 3, 4]


def test_single_criterion_weight_follows_that_criterion(results):
    ranking = Ranker(np.array([0.0, 0.0, 0.0, 1.0])).rank(results)
    assert list(ranking.index) == ["A0", "A2", "A1", "A3"]
    ranking = Ranker(np.array([1.0, 0.0, 0.0, 0.0])).rank(results)
    assert list(ranking.index) == ["A1", "A2", "A3", "A0"]


def test_constant_criterion_does_not_change_order(results):
    weights = np.array([0.4, 0.3, 0.2, 0.1])
    constant = results.assign(K4=5.0)
    ranking = Ranker(weights).rank(constant)
    without = Ranker(np.array([0.4, 0.3, 0.2, 0.0]) / 0.9).rank(results)
    assert list(ranking.index) == list(without.index)
    assert (Ranker(weights).normalize(constant)["K4"] == 1.0).all()


def test_criterion_equal_up_to_rounding_is_constant(results):
    noisy = results.assign(K2=[0.2, 0.2 + 1e-15, 0.2, 0.2])
    normalized = Ranker(np.full(4, 0.25)).normalize(noisy)
    assert (normalized["K2"] == 1.0).all()


def test_equal_scores_share_rank():
    results = pd.DataFrame(
        {"K1": [1.0, 2.0, 2.0, 0.5], "K2": 0.2, "K3": 0.01, "K4": 1.0}, index=RULES
    )
    ranking = Ranker(np.full(4, 0.25)).rank(results)
    assert ranking["rank"].to_dict() == {"A1": 1, "A2": 1, "A0": 3, "A3": 4}


def test_mdd_breach_is_only_a_warning(results):
    weights = np.full(4, 0.25)
    with_limit = Ranker(weights, mdd_limit=0.30).rank(results)
    without_limit = Ranker(weights).rank(results)
    assert with_limit["mdd_breach"].to_dict() == {
        "A0": True,
        "A1": False,
        "A2": False,
        "A3": True,
    }
    assert not without_limit["mdd_breach"].any()
    pd.testing.assert_series_equal(with_limit["score"], without_limit["score"])


def test_rank_rejects_missing_values(results):
    with pytest.raises(ValueError):
        Ranker(np.full(4, 0.25)).rank(results.drop(columns="K3"))
    with pytest.raises(ValueError):
        Ranker(np.full(4, 0.25)).rank(results.assign(K1=np.nan))


def test_ranker_rejects_negative_weights():
    with pytest.raises(ValueError):
        Ranker(np.array([1.5, -0.5, 0.0, 0.0]))
