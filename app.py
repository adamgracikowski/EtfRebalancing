"""Streamlit application: from investor parameters to the ranking of rules A0-A3.

Run with ``uv run streamlit run app.py``. The language is chosen in the sidebar or with the
URL parameter ``?lang=en``. Simulation parameters in the sidebar take effect after the
Recompute button; preferences and the drawdown limit in the main area change the ranking at once.
"""

import logging
from concurrent.futures import ProcessPoolExecutor
from concurrent.futures.process import BrokenProcessPool

import pandas as pd
import streamlit as st

from swd import (
    ASSETS,
    CRITERIA,
    DEFAULT_RETURNS_PATH,
    PAIRS,
    PROFILE_COMPARISONS,
    PROFILES,
    SAATY_SCALE,
    Ahp,
    Evaluator,
    MonteCarlo,
    Params,
    Ranker,
    Rule,
    VariantSummary,
    load_returns,
    nearest_saaty,
    process_pool,
    run_variants,
    synthetic_returns,
    ui,
)
from swd.i18n import DEFAULT_LANGUAGE, LANGUAGE_NAMES, LANGUAGES, t

# Session state key of comparison k (index in PAIRS) started from a profile. A bare string
# literal here would be rendered by Streamlit magic, so this is a comment, not a docstring.
PAIR_KEY = "pair_{k}_{profile}"

# Choice widgets whose option labels depend on the language.
LOCALIZED_CHOICES = ("account", "pref_mode", "profile")

LOGGER = logging.getLogger("swd.app")


@st.cache_data(show_spinner=False)
def get_returns() -> tuple[pd.DataFrame, bool]:
    """Market returns and a flag telling whether synthetic data replaced a missing file."""
    try:
        return load_returns(DEFAULT_RETURNS_PATH), False
    except FileNotFoundError:
        return synthetic_returns(), True


@st.cache_resource(show_spinner=False)
def get_pool() -> ProcessPoolExecutor:
    """Worker processes shared by all sessions, started once: starting them takes about a
    second, longer than the gain on a single rule.
    """
    return process_pool()


# MonteCarlo is a plain class, which Streamlit cannot hash: its settings are the cache key.
@st.cache_data(show_spinner=False, max_entries=32, hash_funcs={MonteCarlo: vars})
def simulate(
    returns: pd.DataFrame, params: Params, montecarlo: MonteCarlo
) -> dict[str, VariantSummary]:
    """Results of rules A0-A3 on the paths of ``montecarlo``, one rule per worker process.

    Only the aggregated tables are cached, not the histories of all paths, so reading the
    cache stays fast. When the pool is broken (e.g. a worker was killed), it is replaced and
    the rules run in this process.
    """
    try:
        return run_variants(returns, params, montecarlo=montecarlo, executor=get_pool())
    except BrokenProcessPool:
        LOGGER.warning("Process pool is broken, running the rules in the server process")
        get_pool.clear()
        return run_variants(returns, params, montecarlo=montecarlo)


def choose_language() -> str:
    requested = st.query_params.get("lang", DEFAULT_LANGUAGE)
    if requested not in LANGUAGES:
        requested = DEFAULT_LANGUAGE
    # After a click the new language is already in the session state.
    current = st.session_state.get("lang") or requested
    lang = st.sidebar.segmented_control(
        f":material/language: {t('app.language', current)}",
        LANGUAGES,
        default=requested,
        format_func=LANGUAGE_NAMES.get,
        key="lang",
    )
    # Clicking the selected option clears the selection; keep the current language then.
    lang = lang or requested
    st.query_params["lang"] = lang
    return lang


def read_params(lang: str) -> Params | None:
    """Simulation parameters from the sidebar form, ``None`` when the weights are invalid."""
    defaults = Params()
    with st.sidebar.form("simulation"):
        st.header(t("app.simulation", lang))
        initial_capital = st.number_input(
            t("param.initial_capital", lang),
            min_value=1_000.0,
            value=defaults.initial_capital,
            step=10_000.0,
            format="%.0f",
            key="initial_capital",
        )
        monthly_contribution = st.number_input(
            t("param.monthly_contribution", lang),
            min_value=0.0,
            value=defaults.monthly_contribution,
            step=100.0,
            format="%.0f",
            key="monthly_contribution",
        )
        horizon_years = st.slider(
            t("param.horizon_years", lang), 10, 20, defaults.horizon_years, key="horizon_years"
        )
        st.markdown(f"**{t('app.weights', lang)}**")
        percent = [
            column.number_input(
                t(f"asset.{asset}", lang),
                min_value=0,
                max_value=100,
                value=round(weight * 100),
                step=5,
                key=f"weight_{asset}",
            )
            for column, asset, weight in zip(
                st.columns(len(ASSETS)), ASSETS, defaults.target_weights, strict=True
            )
        ]
        account = st.radio(
            t("param.account", lang),
            ("regular", "ike"),
            format_func=lambda a: t(f"param.account_{a}", lang, tax=round(defaults.tax_rate * 100)),
            key="account",
        )
        delta = st.slider(t("param.delta", lang), 1, 20, round(defaults.delta * 100), key="delta")
        with st.expander(t("app.costs", lang)):
            commission_rate = st.number_input(
                t("param.commission_rate", lang),
                min_value=0.0,
                max_value=5.0,
                value=defaults.commission_rate * 100,
                step=0.01,
                format="%.2f",
                key="commission_rate",
            )
            commission_min = st.number_input(
                t("param.commission_min", lang),
                min_value=0.0,
                value=defaults.commission_min,
                step=1.0,
                key="commission_min",
            )
            min_trade = st.number_input(
                t("param.min_trade", lang),
                min_value=0.0,
                value=defaults.min_trade,
                step=100.0,
                format="%.0f",
                key="min_trade",
            )
        st.form_submit_button(t("app.recompute", lang), type="primary", key="recompute")
    try:
        return Params(
            initial_capital=initial_capital,
            monthly_contribution=monthly_contribution,
            target_weights=tuple(p / 100 for p in percent),
            horizon_years=horizon_years,
            commission_rate=commission_rate / 100,
            commission_min=commission_min,
            min_trade=min_trade,
            tax_rate=0.0 if account == "ike" else defaults.tax_rate,
            delta=delta / 100,
            mdd_limit=None,
        )
    except ValueError:
        # The other inputs are bounded by their widgets, so only the weights can be invalid.
        st.error(t("app.weights_error", lang, total=sum(percent)))
        return None


def keep_widget_state() -> None:
    """Assign the state of choice widgets again, at the start of every run.

    This keeps two kinds of state that Streamlit would lose:

    - the custom comparisons while their sliders are hidden: Streamlit drops the state of a
      keyed widget in a run that does not render it, e.g. after switching to a ready-made
      profile; state assigned by the app survives until the sliders are shown again,
    - choices after a language switch: Streamlit keeps the label of the chosen option, which
      in the new language matches no option, so the widget would show no choice and fall back
      to its default; state assigned by the app is sent again with the new labels.
    """
    for key in list(st.session_state):
        if isinstance(key, str) and (key in LOCALIZED_CHOICES or key.startswith("pair_")):
            st.session_state[key] = st.session_state[key]


def pair_label(first: str, second: str, lang: str) -> str:
    return t(
        "pref.pair",
        lang,
        first=ui.criterion_name(first, lang),
        second=ui.criterion_name(second, lang),
    )


def read_comparisons(mode: str, profile: str, lang: str) -> list[float]:
    """The 6 pairwise comparisons: those of ``profile`` shown as disabled sliders, or the
    investor's own ones, started from ``profile`` and kept separately for each profile.
    """
    comparisons = []
    for k, ((first, second), start) in enumerate(
        zip(PAIRS, PROFILE_COMPARISONS[profile], strict=True)
    ):
        options = {
            "label": pair_label(first, second, lang),
            "options": SAATY_SCALE,
            "format_func": lambda v, a=first, b=second: ui.saaty_label(v, a, b, lang),
        }
        if mode == "profile":
            comparisons.append(
                st.select_slider(**options, value=nearest_saaty(start), disabled=True)
            )
            continue
        key = PAIR_KEY.format(k=k, profile=profile)
        if key not in st.session_state:
            st.session_state[key] = nearest_saaty(start)
        comparisons.append(st.select_slider(**options, key=key))
    return comparisons


def read_mdd_limit(lang: str) -> float | None:
    """Investor's drawdown limit as a fraction, ``None`` when not set."""
    st.subheader(t("app.risk_limit", lang))
    enabled = st.checkbox(t("param.mdd_on", lang), value=True, key="mdd_on")
    default = round(Params().mdd_limit * 100)
    limit = st.slider(
        t("param.mdd_limit", lang), 5, 60, default, disabled=not enabled, key="mdd_limit"
    )
    return limit / 100 if enabled else None


def show_consistency(ahp: Ahp, comparisons: list[float], lang: str) -> None:
    cr = ui.format_number(ahp.cr, 3, lang)
    if ahp.is_consistent:
        st.success(t("pref.consistent", lang, cr=cr))
        return
    worst, suggestion = ahp.revision()
    first, second = PAIRS[worst]
    st.warning(
        t(
            "pref.inconsistent",
            lang,
            cr=cr,
            first=first,
            second=second,
            current=ui.saaty_label(comparisons[worst], first, second, lang),
            suggestion=ui.saaty_label(suggestion, first, second, lang),
        )
    )


def show_preferences(lang: str) -> tuple[Ahp, float | None]:
    """Preference inputs on the left, the resulting weights and CR on the right.

    Returns the AHP weights and the drawdown limit.
    """
    inputs, outputs = st.columns(2, gap="large")
    with inputs:
        mode = st.radio(
            t("pref.mode", lang),
            ("profile", "custom"),
            format_func=lambda m: t(f"pref.mode_{m}", lang),
            horizontal=True,
            key="pref_mode",
        )
        profile = st.selectbox(
            t("param.profile", lang),
            list(PROFILES),
            format_func=lambda p: t(f"profile.{p}", lang),
            key="profile",
        )
        st.caption(t(f"pref.{mode}_help", lang))
        comparisons = read_comparisons(mode, profile, lang)
        mdd_limit = read_mdd_limit(lang)
    ahp = Ahp.from_comparisons(comparisons)
    with outputs:
        st.subheader(t("pref.weights", lang))
        st.altair_chart(ui.weights_chart(ahp.weights, lang), width="stretch")
        show_consistency(ahp, comparisons, lang)
    return ahp, mdd_limit


def show_results(
    results: dict[str, VariantSummary], criteria: pd.DataFrame, params: Params, lang: str
) -> None:
    st.subheader(t("app.value_chart", lang))
    bands = {code: result.value_bands for code, result in results.items()}
    contributions = Evaluator(params).contributions(params.months)
    data = ui.value_chart_data(bands, contributions, lang)
    st.altair_chart(ui.value_chart(data, lang), width="stretch")
    st.caption(t("app.value_chart_help", lang))

    st.subheader(t("app.criteria_table", lang))
    st.dataframe(ui.criteria_view(criteria, lang))
    with st.expander(t("app.distribution", lang)):
        summaries = {code: result.summary for code, result in results.items()}
        st.dataframe(ui.distribution_view(summaries, lang))
    with st.expander(t("app.rule_descriptions", lang)):
        for code in Rule:
            st.markdown(f"**{ui.rule_name(code, lang)}**: {t(f'rule.{code}.description', lang)}")


def show_ranking(ranker: Ranker, ranking: pd.DataFrame, criteria: pd.DataFrame, lang: str) -> None:
    st.subheader(t("app.ranking", lang))
    st.dataframe(ui.ranking_view(ranking, lang, with_limit=ranker.mdd_limit is not None))
    st.subheader(t("app.contribution", lang))
    normalized = ranker.normalize(criteria).loc[ranking.index]
    contributions = ui.score_contributions(normalized, ranker.weights)
    st.altair_chart(ui.contribution_chart(contributions, lang), width="stretch")
    weights = ", ".join(
        f"{code} {ui.format_number(w, 3, lang)}"
        for code, w in zip(CRITERIA, ranker.weights, strict=True)
    )
    st.caption(t("app.weights_used", lang, weights=weights))


def show_recommendation(
    ranking: pd.DataFrame, criteria: pd.DataFrame, mdd_limit: float | None, lang: str
) -> None:
    best = ranking.index[0]
    score = ui.format_number(ranking.at[best, "score"], 3, lang)
    st.success(t("app.recommendation", lang, rule=ui.rule_name(best, lang), score=score))
    if mdd_limit is None or not ranking.at[best, "mdd_breach"]:
        return
    message = t(
        "app.recommendation_breach",
        lang,
        rule=ui.rule_name(best, lang),
        k2=ui.format_number(criteria.at[best, "K2"] * 100, 1, lang),
        limit=ui.format_number(mdd_limit * 100, 0, lang),
    )
    within = ranking.index[~ranking["mdd_breach"].to_numpy(dtype=bool)]
    if len(within):
        message += " " + t("app.best_within_limit", lang, rule=ui.rule_name(within[0], lang))
    else:
        message += " " + t("app.none_within_limit", lang)
    st.warning(message)


def main() -> None:
    st.set_page_config(page_title="SWD ETF", layout="wide")
    lang = choose_language()
    st.title(t("app.title", lang))
    keep_widget_state()
    params = read_params(lang)
    if params is None:
        st.stop()

    returns, synthetic = get_returns()
    if synthetic:
        st.warning(t("app.synthetic_data", lang, path=DEFAULT_RETURNS_PATH.as_posix()))
    montecarlo = MonteCarlo(months=params.months)
    st.caption(
        t(
            "app.data_notice",
            lang,
            n=montecarlo.n,
            years=params.horizon_years,
            block=montecarlo.block,
            start=f"{returns.index[0]:%m.%Y}",
            end=f"{returns.index[-1]:%m.%Y}",
            months=len(returns),
        )
    )
    with st.spinner(t("app.running", lang, n=montecarlo.n)):
        results = simulate(returns, params, montecarlo)
    criteria = pd.DataFrame({code: result.criteria() for code, result in results.items()}).T[
        list(CRITERIA)
    ]

    recommendation = st.container()
    preferences_tab, results_tab, ranking_tab = st.tabs(
        [t(f"app.tab_{name}", lang) for name in ("preferences", "results", "ranking")]
    )
    with preferences_tab:
        ahp, mdd_limit = show_preferences(lang)
    ranker = Ranker(ahp.weights, mdd_limit)
    ranking = ranker.rank(criteria)
    with results_tab:
        show_results(results, criteria, params, lang)
    with ranking_tab:
        show_ranking(ranker, ranking, criteria, lang)
    with recommendation:
        show_recommendation(ranking, criteria, mdd_limit, lang)


# Streamlit runs this script as the __main__ module, so worker processes started with spawn
# import it as their main module too (under the name __mp_main__). The guard keeps them from
# running the application.
if __name__ == "__main__":
    main()
