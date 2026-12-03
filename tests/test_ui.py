from itertools import pairwise

import numpy as np
import pandas as pd
import pytest

from swd import CRITERIA, Ahp, Ranker, ui
from swd.ahp import PROFILE_COMPARISONS
from swd.i18n import LANGUAGES, t

CRITERIA_TABLE = pd.DataFrame(
    {
        "K1": [781_101.4, 727_119.0, 750_000.0, 760_000.0],
        "K2": [0.209, 0.207, 0.25, 0.30],
        "K3": [0.098, 0.009, 0.03, 0.05],
        "K4": [1.0, 3.2, 1.5, 1.1],
    },
    index=["A0", "A1", "A2", "A3"],
)


def make_summary(offset: float) -> pd.DataFrame:
    index = [*CRITERIA, "cagr", "sharpe", "tax", "commission"]
    base = np.arange(1, len(index) + 1, dtype=float) + offset
    return pd.DataFrame(
        {"p10": base * 0.5, "p50": base, "p90": base * 1.5, "mean": base * 1.1}, index=index
    )


def test_saaty_scale_is_descending_and_reciprocal():
    scale = ui.SAATY_SCALE
    assert len(scale) == 17
    assert scale[0] == 9 and scale[8] == 1 and scale[-1] == pytest.approx(1 / 9)
    assert all(a > b for a, b in pairwise(scale))
    for value, mirrored in zip(scale, reversed(scale), strict=True):
        assert value * mirrored == pytest.approx(1.0)


@pytest.mark.parametrize(("value", "expected"), [(2.4, 2.0), (0.3, 1 / 3), (12.0, 9.0), (1.1, 1.0)])
def test_nearest_saaty(value, expected):
    assert ui.nearest_saaty(value) == pytest.approx(expected)


def test_scale_values_and_profiles_round_to_themselves():
    for value in ui.SAATY_SCALE:
        assert ui.nearest_saaty(value) == value
    for comparisons in PROFILE_COMPARISONS.values():
        for value in comparisons:
            assert ui.nearest_saaty(value) == pytest.approx(value)


def test_nearest_saaty_rejects_non_positive_values():
    with pytest.raises(ValueError):
        ui.nearest_saaty(0.0)


def test_saaty_towards_rounds_target():
    assert ui.saaty_towards(1.0, 3.2) == 3.0
    assert ui.saaty_towards(2.0, 0.26) == pytest.approx(1 / 4)


def test_saaty_towards_moves_at_least_one_step():
    # 3.3 rounds back to the current 3, so the hint moves one step up the scale.
    assert ui.saaty_towards(3.0, 3.3) == 4.0
    assert ui.saaty_towards(3.0, 2.8) == 2.0
    assert ui.saaty_towards(1 / 2, 0.45) == pytest.approx(1 / 3)
    assert ui.saaty_towards(9.0, 9.5) == 9.0


@pytest.mark.parametrize("lang", LANGUAGES)
def test_saaty_label(lang):
    assert ui.saaty_label(1.0, "K1", "K2", lang) == t("pref.equal", lang)
    assert ui.saaty_label(3.0, "K1", "K2", lang) == t("pref.more", lang, code="K1", times=3)
    assert ui.saaty_label(1 / 4, "K1", "K2", lang) == t("pref.more", lang, code="K2", times=4)


def test_saaty_label_texts():
    assert ui.saaty_label(5.0, "K1", "K3", "pl") == "K1 5x ważniejsze"
    assert ui.saaty_label(1 / 7, "K2", "K4", "en") == "K4 7x more important"


def test_target_weights():
    assert ui.target_weights([60, 30, 10]) == pytest.approx((0.6, 0.3, 0.1))
    assert ui.target_weights([100, 0, 0]) == pytest.approx((1.0, 0.0, 0.0))


@pytest.mark.parametrize("percent", [[60, 30, 5], [70, 40, -10], [60, 40]])
def test_target_weights_rejects_invalid_input(percent):
    with pytest.raises(ValueError):
        ui.target_weights(percent)


def test_format_number_follows_language():
    assert ui.format_number(781101.4, 0, "pl") == "781 101"
    assert ui.format_number(781101.4, 0, "en") == "781,101"
    assert ui.format_number(0.2094, 3, "pl") == "0,209"
    assert ui.format_number(1234.5, 1, "en") == "1,234.5"


@pytest.mark.parametrize("lang", LANGUAGES)
def test_criteria_view_uses_display_units(lang):
    styler = ui.criteria_view(CRITERIA_TABLE, lang)
    table = styler.data
    assert list(table.columns) == [ui.measure_label(code, lang) for code in CRITERIA]
    assert list(table.index) == [ui.rule_name(code, lang) for code in CRITERIA_TABLE.index]
    k2 = ui.measure_label("K2", lang)
    assert table[k2].to_numpy() == pytest.approx(CRITERIA_TABLE["K2"].to_numpy() * 100)
    html = styler.to_html()
    assert ("781 101" if lang == "pl" else "781,101") in html
    assert ("20,9" if lang == "pl" else "20.9") in html


def test_measure_label_adds_criterion_unit():
    assert ui.measure_label("K2", "pl") == "K2. Ryzyko obsunięcia [%]"
    assert ui.measure_label("cagr", "en") == t("metric.cagr", "en")


def test_distribution_view_rows_and_scaling():
    summaries = {"A0": make_summary(0.0), "A1": make_summary(10.0)}
    table = ui.distribution_view(summaries, "en").data
    assert table.shape == (len(ui.MEASURES) * 2, 4)
    assert list(table.columns) == [t(f"dist.{k}", "en") for k in ("p10", "p50", "p90", "mean")]
    row = (ui.measure_label("K2", "en"), ui.rule_name("A1", "en"))
    expected = summaries["A1"].loc["K2", ["p10", "p50", "p90", "mean"]].to_numpy() * 100
    assert table.loc[row].to_numpy() == pytest.approx(expected)
    row = (ui.measure_label("K1", "en"), ui.rule_name("A0", "en"))
    assert table.loc[row].to_numpy() == pytest.approx(
        summaries["A0"].loc["K1", ["p10", "p50", "p90", "mean"]].to_numpy()
    )


def test_ranking_view_shows_limit_column_only_with_limit():
    ranking = Ranker(np.full(4, 0.25), mdd_limit=0.22).rank(CRITERIA_TABLE)
    styler = ui.ranking_view(ranking, "pl", with_limit=True)
    with_limit = styler.data
    without = ui.ranking_view(ranking, "pl", with_limit=False).data
    breach = t("result.mdd_breach", "pl")
    assert breach in with_limit.columns
    assert breach not in without.columns
    assert list(with_limit.index) == [ui.rule_name(code, "pl") for code in ranking.index]
    assert with_limit[t("result.rank", "pl")].tolist() == ranking["rank"].tolist()
    best = ui.format_number(ranking["score"].iloc[0], 3, "pl")
    assert best in styler.to_html()


def test_score_contributions_sum_to_score():
    ranker = Ranker(Ahp.from_profile("balanced").weights)
    ranking = ranker.rank(CRITERIA_TABLE)
    contributions = ui.score_contributions(ranker.normalize(CRITERIA_TABLE), ranker.weights)
    assert contributions.sum(axis=1).loc[ranking.index].to_numpy() == pytest.approx(
        ranking["score"].to_numpy()
    )
    assert (contributions >= 0).all().all()


def make_bands(months: int, level: float) -> pd.DataFrame:
    p50 = level * np.linspace(1.0, 2.0, months)
    index = pd.date_range("2027-01-31", periods=months, freq="ME")
    return pd.DataFrame({"p10": p50 * 0.8, "p50": p50, "p90": p50 * 1.2}, index=index)


def test_value_chart_data():
    months = 24
    bands = {"A0": make_bands(months, 100.0), "A1": make_bands(months, 110.0)}
    contributions = np.array([1000.0] + [100.0] * (months - 1))
    data = ui.value_chart_data(bands, contributions, "pl")
    assert len(data) == 3 * months
    assert set(data["kind"]) == {"rule", "contributions"}
    a1 = data[data["code"] == "A1"]
    assert a1["year"].to_numpy() == pytest.approx((np.arange(months) + 1) / 12)
    assert a1["p50"].to_numpy() == pytest.approx(bands["A1"]["p50"].to_numpy())
    assert (a1["series"] == ui.rule_name("A1", "pl")).all()
    paid = data[data["kind"] == "contributions"]
    assert paid["p50"].to_numpy() == pytest.approx(np.cumsum(contributions))
    assert (paid["series"] == t("chart.contributions", "pl")).all()


def test_charts_build_valid_specifications():
    months = 12
    bands = {code: make_bands(months, 100.0 + 5 * i) for i, code in enumerate(CRITERIA_TABLE.index)}
    data = ui.value_chart_data(bands, np.full(months, 100.0), "en")
    spec = ui.value_chart(data, "en").to_dict()
    colors = spec["layer"][1]["encoding"]["color"]["scale"]
    assert colors["range"] == [*ui.RULE_COLORS, ui.NEUTRAL_COLOR]
    assert colors["domain"][-1] == t("chart.contributions", "en")

    weights = Ahp.from_profile("growth").weights
    assert ui.weights_chart(weights, "en").to_dict()["layer"]
    contributions = ui.score_contributions(Ranker(weights).normalize(CRITERIA_TABLE), weights)
    spec = ui.contribution_chart(contributions, "en").to_dict()
    assert spec["encoding"]["color"]["scale"]["range"] == list(ui.CRITERION_COLORS)
    assert spec["encoding"]["y"]["sort"] == [
        ui.rule_name(code, "en") for code in contributions.index
    ]


def test_rule_and_criterion_colors_are_distinct():
    assert len(set(ui.RULE_COLORS) | set(ui.CRITERION_COLORS) | {ui.NEUTRAL_COLOR}) == 9
