import numpy as np
import pandas as pd
import pytest

from swd import CRITERIA, Ranker
from swd.i18n import LANGUAGES, t
from swd.ui.formatting import format_number
from swd.ui.labels import MEASURES, measure_label, rule_name
from swd.ui.tables import criteria_view, distribution_view, ranking_view


def make_summary(offset: float) -> pd.DataFrame:
    index = [*CRITERIA, "cagr", "sharpe", "tax", "commission"]
    base = np.arange(1, len(index) + 1, dtype=float) + offset
    return pd.DataFrame(
        {"p10": base * 0.5, "p50": base, "p90": base * 1.5, "mean": base * 1.1}, index=index
    )


@pytest.mark.parametrize("lang", LANGUAGES)
def test_criteria_view_uses_display_units(criteria_table, lang):
    styler = criteria_view(criteria_table, lang)
    table = styler.data
    assert list(table.columns) == [measure_label(code, lang) for code in CRITERIA]
    assert list(table.index) == [rule_name(code, lang) for code in criteria_table.index]
    k2 = measure_label("K2", lang)
    assert table[k2].to_numpy() == pytest.approx(criteria_table["K2"].to_numpy() * 100)
    html = styler.to_html()
    assert ("781 101" if lang == "pl" else "781,101") in html
    assert ("20,9" if lang == "pl" else "20.9") in html


def test_distribution_view_rows_and_scaling():
    summaries = {"A0": make_summary(0.0), "A1": make_summary(10.0)}
    table = distribution_view(summaries, "en").data
    assert table.shape == (len(MEASURES) * 2, 4)
    assert list(table.columns) == [t(f"dist.{k}", "en") for k in ("p10", "p50", "p90", "mean")]
    row = (measure_label("K2", "en"), rule_name("A1", "en"))
    expected = summaries["A1"].loc["K2", ["p10", "p50", "p90", "mean"]].to_numpy() * 100
    assert table.loc[row].to_numpy() == pytest.approx(expected)
    row = (measure_label("K1", "en"), rule_name("A0", "en"))
    assert table.loc[row].to_numpy() == pytest.approx(
        summaries["A0"].loc["K1", ["p10", "p50", "p90", "mean"]].to_numpy()
    )


def test_ranking_view_shows_limit_column_only_with_limit(criteria_table):
    ranking = Ranker(np.full(4, 0.25), mdd_limit=0.22).rank(criteria_table)
    styler = ranking_view(ranking, "pl", with_limit=True)
    with_limit = styler.data
    without = ranking_view(ranking, "pl", with_limit=False).data
    breach = t("result.mdd_breach", "pl")
    assert breach in with_limit.columns
    assert breach not in without.columns
    assert list(with_limit.index) == [rule_name(code, "pl") for code in ranking.index]
    assert with_limit[t("result.rank", "pl")].tolist() == ranking["rank"].tolist()
    best = format_number(ranking["score"].iloc[0], 3, "pl")
    assert best in styler.to_html()
