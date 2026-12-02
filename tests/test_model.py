import pytest

from swd import ASSETS, CRITERIA, Params, Rule


def test_default_params_are_valid():
    params = Params()
    assert params.months == 180
    assert list(params.weights.index) == list(ASSETS)
    assert params.weights.sum() == pytest.approx(1.0)


@pytest.mark.parametrize(
    "overrides",
    [
        {"target_weights": (0.5, 0.3, 0.1)},
        {"target_weights": (0.6, 0.4)},
        {"target_weights": (1.2, -0.3, 0.1)},
        {"initial_capital": -1.0},
        {"monthly_contribution": -1.0},
        {"horizon_years": 0},
        {"tax_rate": 1.5},
        {"delta": 0.0},
        {"mdd_limit": 0.0},
    ],
)
def test_invalid_params_raise(overrides):
    with pytest.raises(ValueError):
        Params(**overrides)


def test_params_allow_ike_and_no_mdd_limit():
    params = Params(tax_rate=0.0, mdd_limit=None)
    assert params.tax_rate == 0.0
    assert params.mdd_limit is None


def test_params_are_hashable():
    assert hash(Params()) == hash(Params())


def test_rule_accepts_strings():
    assert Rule("A1") is Rule.A1
    assert Rule.A2 == "A2"
    assert [r.value for r in Rule] == ["A0", "A1", "A2", "A3"]


def test_criteria_directions():
    assert list(CRITERIA) == ["K1", "K2", "K3", "K4"]
    assert CRITERIA["K1"] == "max"
