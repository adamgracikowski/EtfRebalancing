import numpy as np
import pandas as pd
import pytest

from swd import Ahp, Ranker
from swd.i18n import t
from swd.ui.charts import (
    contribution_chart,
    score_contributions,
    value_chart,
    value_chart_data,
    weights_chart,
)
from swd.ui.labels import rule_name
from swd.ui.theme import PALETTE, Palette


def make_bands(months: int, level: float) -> pd.DataFrame:
    p50 = level * np.linspace(1.0, 2.0, months)
    index = pd.date_range("2027-01-31", periods=months, freq="ME")
    return pd.DataFrame({"p10": p50 * 0.8, "p50": p50, "p90": p50 * 1.2}, index=index)


def test_score_contributions_sum_to_score(criteria_table):
    ranker = Ranker(Ahp.from_profile("balanced").weights)
    ranking = ranker.rank(criteria_table)
    contributions = score_contributions(ranker.normalize(criteria_table), ranker.weights)
    assert contributions.sum(axis=1).loc[ranking.index].to_numpy() == pytest.approx(
        ranking["score"].to_numpy()
    )
    assert (contributions >= 0).all().all()


def test_value_chart_data():
    months = 24
    bands = {"A0": make_bands(months, 100.0), "A1": make_bands(months, 110.0)}
    contributions = np.array([1000.0] + [100.0] * (months - 1))
    data = value_chart_data(bands, contributions, "pl")
    assert len(data) == 3 * months
    assert set(data["kind"]) == {"rule", "contributions"}
    a1 = data[data["code"] == "A1"]
    assert a1["year"].to_numpy() == pytest.approx((np.arange(months) + 1) / 12)
    assert a1["p50"].to_numpy() == pytest.approx(bands["A1"]["p50"].to_numpy())
    assert (a1["series"] == rule_name("A1", "pl")).all()
    paid = data[data["kind"] == "contributions"]
    assert paid["p50"].to_numpy() == pytest.approx(np.cumsum(contributions))
    assert (paid["series"] == t("chart.contributions", "pl")).all()


def test_charts_build_valid_specifications(criteria_table):
    months = 12
    bands = {code: make_bands(months, 100.0 + 5 * i) for i, code in enumerate(criteria_table.index)}
    data = value_chart_data(bands, np.full(months, 100.0), "en")
    spec = value_chart(data, "en").to_dict()
    colors = spec["layer"][1]["encoding"]["color"]["scale"]
    assert colors["range"] == [*PALETTE.rules, PALETTE.neutral]
    assert colors["domain"][-1] == t("chart.contributions", "en")

    weights = Ahp.from_profile("growth").weights
    assert weights_chart(weights, "en").to_dict()["layer"]
    contributions = score_contributions(Ranker(weights).normalize(criteria_table), weights)
    spec = contribution_chart(contributions, "en").to_dict()
    assert spec["encoding"]["color"]["scale"]["range"] == list(PALETTE.criteria)
    assert spec["encoding"]["y"]["sort"] == [rule_name(code, "en") for code in contributions.index]


def test_charts_use_the_given_palette(criteria_table):
    palette = Palette(
        rules=("#000001", "#000002", "#000003", "#000004"),
        criteria=("#000011", "#000012", "#000013", "#000014"),
        neutral="#000020",
    )
    weights = Ahp.from_profile("balanced").weights
    spec = weights_chart(weights, "pl", palette).to_dict()
    assert spec["layer"][0]["encoding"]["color"]["scale"]["range"] == list(palette.criteria)
    assert spec["layer"][1]["mark"]["color"] == palette.neutral
    contributions = score_contributions(Ranker(weights).normalize(criteria_table), weights)
    spec = contribution_chart(contributions, "pl", palette).to_dict()
    assert spec["encoding"]["color"]["scale"]["range"] == list(palette.criteria)


def test_rule_and_criterion_colors_are_distinct():
    colors = {*PALETTE.rules, *PALETTE.criteria, PALETTE.neutral}
    assert len(colors) == len(PALETTE.rules) + len(PALETTE.criteria) + 1
