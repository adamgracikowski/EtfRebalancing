"""Streamlit application: from investor parameters to the ranking of rules A0-A3.

Run with ``uv run streamlit run app.py``. The language is chosen in the sidebar or with the
URL parameter ``?lang=en``.
"""

from dataclasses import replace

import pandas as pd
import streamlit as st

from swd import (
    CRITERIA,
    DEFAULT_RETURNS_PATH,
    PROFILES,
    Ahp,
    Evaluator,
    MonteCarlo,
    Params,
    Ranker,
    Rule,
    StubSimulator,
    VariantResult,
    load_returns,
    make_rule,
    synthetic_returns,
)
from swd.i18n import DEFAULT_LANGUAGE, LANGUAGES, t


@st.cache_data
def get_returns() -> tuple[pd.DataFrame, bool]:
    """Market returns and a flag telling whether synthetic data replaced a missing file."""
    try:
        return load_returns(DEFAULT_RETURNS_PATH), False
    except FileNotFoundError:
        return synthetic_returns(), True


@st.cache_data
def run_variant(returns: pd.DataFrame, params: Params, code: str) -> VariantResult:
    """Simulate and evaluate one rule on the Monte Carlo paths (the same for every rule)."""
    paths = MonteCarlo(months=params.months).paths(returns)
    simulator = StubSimulator(params)
    evaluator = Evaluator(params)
    rule = make_rule(code, params)
    histories = [simulator.run(path, rule) for path in paths]
    return VariantResult(Rule(code), histories, [evaluator.evaluate(h) for h in histories])


def run_variants(returns: pd.DataFrame, params: Params) -> dict[str, VariantResult]:
    """Results of every rule. Parameters a rule does not use are reset before the cached call,
    so changing the MDD limit reruns nothing and changing delta reruns only A2.
    """
    variants = {}
    for code in Rule:
        key = replace(params, mdd_limit=None)
        if code != Rule.A2:
            key = replace(key, delta=Params().delta)
        variants[code.value] = run_variant(returns, key, code.value)
    return variants


def choose_language() -> str:
    requested = st.query_params.get("lang", DEFAULT_LANGUAGE)
    if requested not in LANGUAGES:
        requested = DEFAULT_LANGUAGE
    lang = st.sidebar.selectbox(
        "Język / Language", LANGUAGES, index=LANGUAGES.index(requested), format_func=str.upper
    )
    st.query_params["lang"] = lang
    return lang


def read_params(lang: str) -> tuple[Params, str]:
    sidebar = st.sidebar
    sidebar.header(t("app.parameters", lang))
    defaults = Params()
    params = Params(
        initial_capital=sidebar.number_input(
            t("param.initial_capital", lang), min_value=0.0, value=defaults.initial_capital
        ),
        monthly_contribution=sidebar.number_input(
            t("param.monthly_contribution", lang),
            min_value=0.0,
            value=defaults.monthly_contribution,
        ),
        horizon_years=sidebar.slider(
            t("param.horizon_years", lang), 10, 20, defaults.horizon_years
        ),
        tax_rate=0.0 if sidebar.checkbox(t("param.ike", lang)) else defaults.tax_rate,
        delta=sidebar.slider(t("param.delta", lang), 1, 20, round(defaults.delta * 100)) / 100,
        mdd_limit=sidebar.slider(t("param.mdd_limit", lang), 5, 60, round(defaults.mdd_limit * 100))
        / 100,
    )
    sidebar.header(t("app.preferences", lang))
    profile = sidebar.selectbox(
        t("param.profile", lang), list(PROFILES), format_func=lambda p: t(f"profile.{p}", lang)
    )
    return params, profile


def main() -> None:
    lang = choose_language()
    st.title(t("app.title", lang))
    st.info(t("app.stub_notice", lang))
    params, profile = read_params(lang)

    returns, synthetic = get_returns()
    if synthetic:
        st.warning(t("app.synthetic_data", lang, path=DEFAULT_RETURNS_PATH.as_posix()))
    variants = run_variants(returns, params)

    def rule_name(code: str) -> str:
        return t(f"rule.{code}.name", lang)

    st.subheader(t("app.value_chart", lang))
    chart = pd.DataFrame({rule_name(code): v.value_bands()["p50"] for code, v in variants.items()})
    st.line_chart(chart)

    results = pd.DataFrame({code: v.criteria() for code, v in variants.items()}).T
    results = results[list(CRITERIA)]
    st.subheader(t("app.criteria_table", lang))
    st.dataframe(results.rename(index=rule_name, columns=lambda k: t(f"criterion.{k}.name", lang)))

    ranking = Ranker(Ahp.from_profile(profile).weights, params.mdd_limit).rank(results)
    st.subheader(t("app.ranking", lang))
    st.dataframe(
        ranking.rename(index=rule_name, columns=lambda c: t(f"result.{c}", lang)),
    )


main()
