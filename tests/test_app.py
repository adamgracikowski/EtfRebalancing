import logging
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from swd import (
    DEFAULT_RETURNS_PATH,
    PROFILE_COMPARISONS,
    SAATY_SCALE,
    MonteCarlo,
    Params,
    load_returns,
    ui,
)
from swd.i18n import LANGUAGE_NAMES, LANGUAGES, t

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


@pytest.mark.parametrize("lang", LANGUAGES)
def test_app_describes_the_data(lang):
    app = start(lang)
    returns = load_returns(DEFAULT_RETURNS_PATH)
    montecarlo = MonteCarlo()
    notice = t(
        "app.data_notice",
        lang,
        n=montecarlo.n,
        years=Params().horizon_years,
        block=montecarlo.block,
        start=f"{returns.index[0]:%m.%Y}",
        end=f"{returns.index[-1]:%m.%Y}",
        months=len(returns),
    )
    assert notice in [caption.value for caption in app.caption]


def test_rules_run_in_worker_processes(caplog):
    app = start()
    # Parameters not used by other tests, so the rules are not read from the cache.
    app.number_input(key="monthly_contribution").set_value(1_234.0)
    with caplog.at_level(logging.WARNING, logger="swd.app"):
        app.button(key="recompute").click().run()
    assert not app.exception
    assert not [r for r in caplog.records if r.name == "swd.app"]


def test_ike_account_raises_net_value():
    app = start()
    k1 = ui.measure_label("K1", "pl")
    regular = app.dataframe[0].value[k1]
    app.radio(key="account").set_value("ike")
    app.button(key="recompute").click().run()
    assert not app.exception
    ike = app.dataframe[0].value[k1]
    # Without tax the net value cannot be lower, and the rules that sell gain from it.
    assert (ike >= regular).all()
    assert (ike > regular).any()


def test_language_switch():
    app = start()
    app.selectbox(key="profile").set_value("growth").run()
    app.radio(key="pref_mode").set_value("custom").run()
    switch = app.segmented_control(key="lang")
    assert switch.value == "pl"
    assert list(switch.options) == [LANGUAGE_NAMES[lang] for lang in LANGUAGES]
    switch.set_value("en").run()
    assert not app.exception
    assert app.title[0].value == t("app.title", "en")
    assert app.segmented_control(key="lang").label.endswith(t("app.language", "en"))
    # Choices survive the switch although their labels change.
    assert app.selectbox(key="profile").value == "growth"
    assert app.radio(key="pref_mode").value == "custom"
    assert app.query_params["lang"] == "en"


def test_profile_mode_shows_profile_comparisons_disabled():
    app = start()
    sliders = app.select_slider
    assert len(sliders) == 6
    assert all(slider.disabled for slider in sliders)
    assert [slider.value for slider in sliders] == pytest.approx(PROFILE_COMPARISONS["cautious"])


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
    app.select_slider(key="pair_1_cautious").set_value(SAATY_SCALE[-1])
    app.run()
    assert not app.exception
    warning = app.warning[0].value
    heading = t("pref.inconsistent", "pl", cr="", first="", second="", current="", suggestion="")
    assert warning.startswith(heading.split(":")[0])
    assert "CR =" in warning
    # The ranking is still computed.
    assert len(app.dataframe) == 3


def test_custom_comparisons_survive_mode_and_profile_changes():
    app = start()
    app.radio(key="pref_mode").set_value("custom").run()
    app.select_slider(key="pair_0_cautious").set_value(9.0).run()

    app.radio(key="pref_mode").set_value("profile").run()
    assert not app.exception
    assert app.select_slider[0].value == pytest.approx(PROFILE_COMPARISONS["cautious"][0])
    app.radio(key="pref_mode").set_value("custom").run()
    assert app.select_slider(key="pair_0_cautious").value == 9.0

    # Another profile starts from its own comparisons, the first one keeps the changes.
    app.selectbox(key="profile").set_value("growth").run()
    assert app.select_slider(key="pair_0_growth").value == PROFILE_COMPARISONS["growth"][0]
    app.selectbox(key="profile").set_value("cautious").run()
    assert not app.exception
    assert app.select_slider(key="pair_0_cautious").value == 9.0
    # Only the consistency warning, no Streamlit warning about the widget state.
    assert [w.value.split(":")[0] for w in app.warning] == [
        t("pref.inconsistent", "pl", cr="", first="", second="", current="", suggestion="").split(
            ":"
        )[0]
    ]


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
