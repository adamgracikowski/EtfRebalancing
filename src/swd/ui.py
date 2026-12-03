"""Presentation helpers of the Streamlit application: Saaty scale, display tables and charts.

The functions do not use Streamlit, so they can be tested without running the application.
Every text comes from ``swd.i18n.t``.
"""

import math
from collections.abc import Mapping, Sequence

import altair as alt
import numpy as np
import pandas as pd
from pandas.io.formats.style import Styler

from swd.i18n import t
from swd.model import ASSETS, CRITERIA

SAATY_SCALE: tuple[float, ...] = (
    *(float(k) for k in range(9, 1, -1)),
    1.0,
    *(1 / k for k in range(2, 10)),
)
"""Values of one comparison (Ki, Kj) on the Saaty scale, from "Ki 9 times as important" through
"equally important" to "Kj 9 times as important"."""

MEASURES: dict[str, tuple[float, int]] = {
    "K1": (1.0, 0),
    "K2": (100.0, 1),
    "K3": (100.0, 1),
    "K4": (1.0, 1),
    "cagr": (100.0, 2),
    "sharpe": (1.0, 2),
    "tax": (1.0, 0),
    "commission": (1.0, 0),
}
"""Display scale and number of decimals of each measure: fractions are shown in percent or
percentage points, amounts in whole PLN."""

RULE_COLORS: tuple[str, ...] = ("#257de0", "#f47230", "#00b894", "#f2a600")
"""Colors of rules A0-A3, in this order on every chart."""

CRITERION_COLORS: tuple[str, ...] = ("#6a4ce2", "#ee7fac", "#008a17", "#ec4647")
"""Colors of criteria K1-K4, distinct from the rule colors."""

NEUTRAL_COLOR = "#8c8c8c"
"""Color of reference lines that are not an alternative, e.g. the sum of contributions."""

UNIT_TICKS: list[float] = [0.0, 0.2, 0.4, 0.6, 0.8, 1.0]
"""Ticks of axes running from 0 to 1 (weights, score contributions)."""

AXIS_SPACE = 110
"""Height in pixels taken by the x axis and a bottom legend: Streamlit fits the whole chart,
not only the plot, into the given height."""


def nearest_saaty(value: float) -> float:
    """Value of ``SAATY_SCALE`` closest to a positive ``value`` on a logarithmic scale."""
    if value <= 0:
        raise ValueError("value must be positive")
    return min(SAATY_SCALE, key=lambda s: abs(math.log(s / value)))


def saaty_towards(current: float, target: float) -> float:
    """``target`` rounded to ``SAATY_SCALE``, at least one step away from ``current``.

    Used to suggest a revised comparison: when rounding gives back the current value, the
    suggestion is the neighbouring scale value in the direction of ``target``.
    """
    current = nearest_saaty(current)
    suggestion = nearest_saaty(target)
    if suggestion != current or math.isclose(target, current):
        return suggestion
    position = SAATY_SCALE.index(current)
    # The scale is descending, so a larger value is one position to the left.
    position += -1 if target > current else 1
    return SAATY_SCALE[min(max(position, 0), len(SAATY_SCALE) - 1)]


def saaty_label(value: float, first: str, second: str, lang: str) -> str:
    """Label of the comparison ``value`` of criteria ``first`` and ``second`` (codes)."""
    value = nearest_saaty(value)
    if value == 1.0:
        return t("pref.equal", lang)
    if value > 1:
        return t("pref.more", lang, code=first, times=round(value))
    return t("pref.more", lang, code=second, times=round(1 / value))


def target_weights(percent: Sequence[float]) -> tuple[float, ...]:
    """Target weights as fractions from percentages in ``ASSETS`` order summing to 100."""
    if len(percent) != len(ASSETS):
        raise ValueError(f"expected {len(ASSETS)} weights, one per asset class")
    if any(p < 0 for p in percent):
        raise ValueError("weights must be non-negative")
    if not math.isclose(sum(percent), 100.0, abs_tol=1e-9):
        raise ValueError("weights must sum to 100%")
    return tuple(p / 100 for p in percent)


def rule_name(code: str, lang: str) -> str:
    """Display name of rule ``code`` (A0-A3)."""
    return t(f"rule.{code}.name", lang)


def criterion_name(code: str, lang: str) -> str:
    """Display name of criterion ``code`` (K1-K4)."""
    return t(f"criterion.{code}.name", lang)


def measure_label(code: str, lang: str) -> str:
    """Name and unit of a measure of ``MEASURES``, e.g. ``K2. Drawdown risk [%]``."""
    if code in CRITERIA:
        return f"{criterion_name(code, lang)} [{t(f'criterion.{code}.unit', lang)}]"
    return t(f"metric.{code}", lang)


def format_number(value: float, digits: int, lang: str) -> str:
    """``value`` rounded to ``digits`` decimals with the separators of ``lang``."""
    text = f"{value:,.{digits}f}"
    if lang == "pl":
        text = text.replace(",", " ").replace(".", ",")
    return text


def _style(table: pd.DataFrame, decimals: Mapping[object, int], lang: str, rows: bool) -> Styler:
    decimal, thousands = (",", " ") if lang == "pl" else (".", ",")
    styler = table.style
    for label, digits in decimals.items():
        subset = pd.IndexSlice[label, :] if rows else [label]
        styler = styler.format(
            precision=digits, decimal=decimal, thousands=thousands, subset=subset
        )
    return styler


def criteria_view(criteria: pd.DataFrame, lang: str) -> Styler:
    """Criteria K1-K4 of each rule in display units.

    ``criteria`` has one row per rule (index A0-A3) and the columns ``K1``-``K4`` as they
    enter the ranking. The result has rule names as index and ``measure_label`` columns.
    """
    table = pd.DataFrame(
        {measure_label(code, lang): criteria[code] * MEASURES[code][0] for code in CRITERIA}
    )
    table.index = [rule_name(code, lang) for code in criteria.index]
    decimals = {measure_label(code, lang): MEASURES[code][1] for code in CRITERIA}
    return _style(table, decimals, lang, rows=False)


def distribution_view(summaries: Mapping[str, pd.DataFrame], lang: str) -> Styler:
    """Percentiles and means of every measure across paths, for each rule.

    ``summaries`` maps rule codes to ``VariantResult.summary()`` tables. Rows of the result
    are (measure, rule) pairs, columns the 10th percentile, median, 90th percentile and mean.
    """
    columns = {key: t(f"dist.{key}", lang) for key in ("p10", "p50", "p90", "mean")}
    blocks = {}
    for code, (scale, _) in MEASURES.items():
        rows = {rule_name(rule, lang): table.loc[code] * scale for rule, table in summaries.items()}
        block = pd.DataFrame(rows).T
        blocks[measure_label(code, lang)] = block[list(columns)].rename(columns=columns)
    table = pd.concat(blocks)
    decimals = {measure_label(code, lang): digits for code, (_, digits) in MEASURES.items()}
    return _style(table, decimals, lang, rows=True)


def ranking_view(ranking: pd.DataFrame, lang: str, with_limit: bool) -> Styler:
    """``Ranker.rank`` result with display names, the MDD flag only when a limit is set."""
    score = t("result.score", lang)
    table = pd.DataFrame(
        {
            t("result.rank", lang): ranking["rank"].to_numpy(),
            score: ranking["score"].to_numpy(),
        },
        index=[rule_name(code, lang) for code in ranking.index],
    )
    if with_limit:
        table[t("result.mdd_breach", lang)] = ranking["mdd_breach"].to_numpy()
    table.index.name = t("result.rule", lang)
    return _style(table, {score: 3}, lang, rows=False)


def score_contributions(normalized: pd.DataFrame, weights: np.ndarray) -> pd.DataFrame:
    """Contribution of each criterion to the score: weight times the normalized value.

    ``normalized`` is ``Ranker.normalize`` output, so each row sums to that rule's score.
    """
    return normalized[list(CRITERIA)] * np.asarray(weights, dtype=float)


def _localized(expression: str, lang: str) -> str:
    """Vega expression giving the text of a number formatted by ``expression`` in ``lang``.

    Vega formats numbers the English way, so for Polish the thousands separator becomes a
    space and the decimal point a comma.
    """
    if lang != "pl":
        return expression
    return f"replace(replace({expression}, /,/g, ' '), /[.]/g, ',')"


def _axis(lang: str, number_format: str, **kwargs: object) -> alt.Axis:
    """Axis with numbers formatted by ``number_format`` and the separators of ``lang``."""
    return alt.Axis(format=number_format, labelExpr=_localized("datum.label", lang), **kwargs)


def _texts(lang: str, **fields: str) -> dict[str, str]:
    """``transform_calculate`` arguments: ``name=field:format`` becomes formatted text."""
    texts = {}
    for name, spec in fields.items():
        field, number_format = spec.split(":")
        texts[name] = _localized(f"format(datum['{field}'], '{number_format}')", lang)
    return texts


def value_chart_data(
    bands: Mapping[str, pd.DataFrame], contributions: np.ndarray, lang: str
) -> pd.DataFrame:
    """Long table for ``value_chart``.

    ``bands`` maps rule codes to ``VariantResult.value_bands()`` and ``contributions`` holds
    the amounts paid in each month. Columns: ``year`` (years since the start, at the end of
    each month), ``series`` (display name), ``code`` (rule code, empty for contributions),
    ``kind`` (``rule`` or ``contributions``), ``p10``, ``p50``, ``p90``.
    """
    frames = []
    for code, band in bands.items():
        frame = band.reset_index(drop=True)[["p10", "p50", "p90"]]
        frame.insert(0, "year", (np.arange(len(band)) + 1) / 12)
        frames.append(frame.assign(series=rule_name(code, lang), code=code, kind="rule"))
    paid = np.cumsum(np.asarray(contributions, dtype=float))
    frames.append(
        pd.DataFrame(
            {
                "year": (np.arange(len(paid)) + 1) / 12,
                "p10": paid,
                "p50": paid,
                "p90": paid,
                "series": t("chart.contributions", lang),
                "code": "",
                "kind": "contributions",
            }
        )
    )
    return pd.concat(frames, ignore_index=True)


def value_chart(data: pd.DataFrame, lang: str) -> alt.LayerChart:
    """Median net value of each rule with the band between the 10th and 90th percentiles.

    ``data`` comes from ``value_chart_data``. Clicking a legend entry highlights that series,
    hovering shows the values at the nearest month.
    """
    rules = list(dict.fromkeys(data.loc[data["kind"] == "rule", "series"]))
    contributions = t("chart.contributions", lang)
    domain = [*rules, contributions]
    colors = [*RULE_COLORS[: len(rules)], NEUTRAL_COLOR]
    scale = alt.Scale(domain=domain, range=colors)
    color = alt.Color(
        "series:N",
        title=None,
        sort=domain,
        scale=scale,
        legend=alt.Legend(
            orient="bottom",
            columns=3,
            labelLimit=320,
            symbolType="stroke",
            symbolStrokeWidth=3,
            symbolOpacity=1,
        ),
    )
    legend = alt.selection_point(fields=["series"], bind="legend")
    hover = alt.selection_point(
        fields=["year"], nearest=True, on="pointerover", clear="pointerout", empty=False
    )
    x = alt.X("year:Q", title=t("chart.year", lang), scale=alt.Scale(nice=False))
    y_title = t("chart.value", lang)
    base = alt.Chart(data).encode(x=x)

    band = (
        base.transform_filter(alt.datum.kind == "rule")
        .mark_area()
        .encode(
            y=alt.Y("p10:Q", title=y_title, axis=_axis(lang, ",.0f")),
            y2="p90:Q",
            color=color,
            opacity=alt.when(legend).then(alt.value(0.1)).otherwise(alt.value(0.02)),
        )
    )
    line = base.mark_line(strokeWidth=2).encode(
        y=alt.Y("p50:Q", title=y_title),
        color=color,
        strokeDash=alt.when(alt.datum.kind == "contributions")
        .then(alt.value([6, 4]))
        .otherwise(alt.value([1, 0])),
        opacity=alt.when(legend).then(alt.value(1.0)).otherwise(alt.value(0.2)),
    )
    points = (
        base.transform_calculate(
            **_texts(lang, year_text="year:.2f", p10_text="p10:,.0f", p50_text="p50:,.0f")
        )
        .transform_calculate(**_texts(lang, p90_text="p90:,.0f"))
        .mark_point(size=64, filled=True)
        .encode(
            y="p50:Q",
            color=color,
            opacity=alt.when(hover).then(alt.value(1.0)).otherwise(alt.value(0.0)),
            tooltip=[
                alt.Tooltip("series:N", title=t("chart.series", lang)),
                alt.Tooltip("year_text:N", title=t("chart.year", lang)),
                alt.Tooltip("p10_text:N", title=t("dist.p10", lang)),
                alt.Tooltip("p50_text:N", title=t("dist.p50", lang)),
                alt.Tooltip("p90_text:N", title=t("dist.p90", lang)),
            ],
        )
        .add_params(hover)
    )
    crosshair = (
        alt.Chart(data)
        .mark_rule(color=NEUTRAL_COLOR, strokeWidth=1)
        .encode(x="year:Q")
        .transform_filter(hover)
    )
    last = data["year"].max()
    labels = (
        alt.Chart(data)
        .transform_filter((alt.datum.kind == "rule") & (alt.datum.year == last))
        .mark_text(align="left", dx=6, fontSize=11, color=NEUTRAL_COLOR)
        .encode(x="year:Q", y="p50:Q", text="code:N")
    )
    return (
        alt.layer(band, line, crosshair, points, labels).add_params(legend).properties(height=380)
    )


def weights_chart(weights: np.ndarray, lang: str) -> alt.LayerChart:
    """Horizontal bars of the criteria weights K1-K4 with their values."""
    names = [criterion_name(code, lang) for code in CRITERIA]
    weights = np.asarray(weights, dtype=float)
    data = pd.DataFrame(
        {
            "criterion": names,
            "weight": weights,
            "text": [format_number(w, 3, lang) for w in weights],
        }
    )
    base = alt.Chart(data).encode(
        y=alt.Y("criterion:N", sort=names, title=None, axis=alt.Axis(labelLimit=320)),
        x=alt.X(
            "weight:Q",
            title=t("chart.weight", lang),
            scale=alt.Scale(domain=[0, 1]),
            axis=_axis(lang, ".1f", values=UNIT_TICKS),
        ),
    )
    bars = base.mark_bar(height=20, cornerRadiusEnd=4).encode(
        color=alt.Color(
            "criterion:N",
            sort=names,
            scale=alt.Scale(domain=names, range=list(CRITERION_COLORS)),
            legend=None,
        ),
        tooltip=[
            alt.Tooltip("criterion:N", title=t("chart.criterion", lang)),
            alt.Tooltip("text:N", title=t("chart.weight", lang)),
        ],
    )
    values = base.mark_text(align="left", dx=4, color=NEUTRAL_COLOR).encode(text="text:N")
    return alt.layer(bars, values).properties(height=40 * len(names) + AXIS_SPACE // 2)


def contribution_chart(contributions: pd.DataFrame, lang: str) -> alt.Chart:
    """Stacked bars of the criteria contributions to the score of each rule.

    ``contributions`` comes from ``score_contributions``, its rows in ranking order.
    """
    rules = [rule_name(code, lang) for code in contributions.index]
    names = [criterion_name(code, lang) for code in CRITERIA]
    data = contributions.copy()
    data.index = rules
    data.columns = names
    data = data.reset_index(names="rule").melt(
        id_vars="rule", var_name="criterion", value_name="value"
    )
    data["order"] = data["criterion"].map({name: i for i, name in enumerate(names)})
    data["text"] = [format_number(v, 3, lang) for v in data["value"]]
    return (
        alt.Chart(data)
        .mark_bar(height=22)
        .encode(
            y=alt.Y("rule:N", sort=rules, title=None, axis=alt.Axis(labelLimit=320)),
            x=alt.X(
                "sum(value):Q",
                stack="zero",
                title=t("chart.contribution", lang),
                scale=alt.Scale(domain=[0, 1]),
                axis=_axis(lang, ".1f", values=UNIT_TICKS),
            ),
            color=alt.Color(
                "criterion:N",
                title=None,
                sort=names,
                scale=alt.Scale(domain=names, range=list(CRITERION_COLORS)),
                legend=alt.Legend(orient="bottom", columns=2, labelLimit=320),
            ),
            order=alt.Order("order:Q"),
            tooltip=[
                alt.Tooltip("rule:N", title=t("result.rule", lang)),
                alt.Tooltip("criterion:N", title=t("chart.criterion", lang)),
                alt.Tooltip("text:N", title=t("chart.contribution", lang)),
            ],
        )
        .properties(height=40 * len(rules) + AXIS_SPACE)
    )
