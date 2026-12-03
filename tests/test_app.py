from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from swd import ui
from swd.i18n import LANGUAGES, t

APP = Path(__file__).resolve().parents[1] / "app.py"


def start(lang: str = "pl") -> AppTest:
    app = AppTest.from_file(str(APP), default_timeout=180)
    app.query_params["lang"] = lang
    app.run()
    assert not app.exception
    return app


@pytest.mark.parametrize("lang", LANGUAGES)
def test_app_runs_in_each_language(lang):
    app = start(lang)
    assert app.title[0].value == t("app.title", lang)
    assert [tab.label for tab in app.tabs] == [
        t(f"app.tab_{name}", lang) for name in ("preferences", "results", "ranking")
    ]
    # Criteria, distribution across paths and ranking.
    assert len(app.dataframe) == 3
    recommendation = app.success[0].value
    assert any(ui.rule_name(code, lang) in recommendation for code in ("A0", "A1", "A2", "A3"))
    assert t("pref.consistent", lang, cr="").split(":")[0] in app.success[1].value


def test_custom_comparisons_show_cr_and_keep_ranking():
    app = start()
    app.radio(key="pref_mode").set_value("custom").run()
    assert not app.exception
    assert len(app.select_slider) == 6
    # Profile "cautious" is the default; its comparisons are consistent.
    assert not app.warning

    # K1 > K2 > K3 strongly but K3 > K1: an intransitive set of judgements.
    app.select_slider(key="pair_0_cautious").set_value(9.0)
    app.select_slider(key="pair_3_cautious").set_value(9.0)
    app.select_slider(key="pair_1_cautious").set_value(ui.SAATY_SCALE[-1])
    app.run()
    assert not app.exception
    warning = app.warning[0].value
    heading = t("pref.inconsistent", "pl", cr="", first="", second="", current="", suggestion="")
    assert warning.startswith(heading.split(":")[0])
    assert "CR =" in warning
    # The ranking is still computed.
    assert len(app.dataframe) == 3


def test_mdd_limit_can_be_switched_off():
    app = start()
    breach = t("result.mdd_breach", "pl")
    assert breach in app.dataframe[-1].value.columns
    app.checkbox(key="mdd_on").uncheck().run()
    assert not app.exception
    assert breach not in app.dataframe[-1].value.columns


def test_recommendation_warns_about_mdd_breach():
    app = start("en")
    assert not app.warning
    # Every alternative has a drawdown above 5%.
    app.slider(key="mdd_limit").set_value(5).run()
    assert not app.exception
    warning = app.warning[0].value
    assert "5%" in warning
    assert t("app.none_within_limit", "en") in warning
    assert app.dataframe[-1].value[t("result.mdd_breach", "en")].all()


def test_weights_must_sum_to_100():
    app = start()
    app.number_input(key="weight_stocks").set_value(50)
    app.button(key="recompute").click().run()
    assert not app.exception
    assert app.error[0].value == t("app.weights_error", "pl", total=90)
    assert len(app.dataframe) == 0
