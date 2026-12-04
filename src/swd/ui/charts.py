"""Altair charts: net value over time, criteria weights and contributions to the score."""

from collections.abc import Mapping

import altair as alt
import numpy as np
import pandas as pd

from swd.i18n import t
from swd.model import CRITERIA
from swd.ui.formatting import format_number, number_axis, number_texts
from swd.ui.labels import criterion_name, rule_name
from swd.ui.theme import PALETTE, Palette

UNIT_TICKS: list[float] = [0.0, 0.2, 0.4, 0.6, 0.8, 1.0]
"""Ticks of axes running from 0 to 1 (weights, score contributions)."""

AXIS_SPACE = 110
"""Height in pixels taken by the x axis and a bottom legend: Streamlit fits the whole chart,
not only the plot, into the given height."""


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


def value_chart(data: pd.DataFrame, lang: str, palette: Palette = PALETTE) -> alt.LayerChart:
    """Median net value of each rule with the band between the 10th and 90th percentiles.

    ``data`` comes from ``value_chart_data``. Clicking a legend entry highlights that series,
    hovering shows the values at the nearest month.
    """
    rules = list(dict.fromkeys(data.loc[data["kind"] == "rule", "series"]))
    contributions = t("chart.contributions", lang)
    domain = [*rules, contributions]
    colors = [*palette.rules[: len(rules)], palette.neutral]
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
            y=alt.Y("p10:Q", title=y_title, axis=number_axis(lang, ",.0f")),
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
            **number_texts(lang, year_text="year:.2f", p10_text="p10:,.0f", p50_text="p50:,.0f")
        )
        .transform_calculate(**number_texts(lang, p90_text="p90:,.0f"))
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
        .mark_rule(color=palette.neutral, strokeWidth=1)
        .encode(x="year:Q")
        .transform_filter(hover)
    )
    last = data["year"].max()
    labels = (
        alt.Chart(data)
        .transform_filter((alt.datum.kind == "rule") & (alt.datum.year == last))
        .mark_text(align="left", dx=6, fontSize=11, color=palette.neutral)
        .encode(x="year:Q", y="p50:Q", text="code:N")
    )
    return (
        alt.layer(band, line, crosshair, points, labels).add_params(legend).properties(height=380)
    )


def weights_chart(weights: np.ndarray, lang: str, palette: Palette = PALETTE) -> alt.LayerChart:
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
            axis=number_axis(lang, ".1f", values=UNIT_TICKS),
        ),
    )
    bars = base.mark_bar(height=20, cornerRadiusEnd=4).encode(
        color=alt.Color(
            "criterion:N",
            sort=names,
            scale=alt.Scale(domain=names, range=list(palette.criteria)),
            legend=None,
        ),
        tooltip=[
            alt.Tooltip("criterion:N", title=t("chart.criterion", lang)),
            alt.Tooltip("text:N", title=t("chart.weight", lang)),
        ],
    )
    values = base.mark_text(align="left", dx=4, color=palette.neutral).encode(text="text:N")
    return alt.layer(bars, values).properties(height=40 * len(names) + AXIS_SPACE // 2)


def score_contributions(normalized: pd.DataFrame, weights: np.ndarray) -> pd.DataFrame:
    """Contribution of each criterion to the score: weight times the normalized value.

    ``normalized`` is ``Ranker.normalize`` output, so each row sums to that rule's score.
    """
    return normalized[list(CRITERIA)] * np.asarray(weights, dtype=float)


def contribution_chart(
    contributions: pd.DataFrame, lang: str, palette: Palette = PALETTE
) -> alt.Chart:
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
                axis=number_axis(lang, ".1f", values=UNIT_TICKS),
            ),
            color=alt.Color(
                "criterion:N",
                title=None,
                sort=names,
                scale=alt.Scale(domain=names, range=list(palette.criteria)),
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
