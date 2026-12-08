"""Figures of the calibration and sensitivity analysis, styled for the LaTeX report."""

from collections.abc import Sequence

import numpy as np
import pandas as pd
from matplotlib.figure import Figure
from matplotlib.ticker import FuncFormatter

from swd.ahp import PROFILES
from swd.calibration.delta import DeltaCalibrationResult
from swd.calibration.sensitivity import AHP_FACTORS, COST_TAX_CASES, CostTaxResult
from swd.calibration.trades import K4_MODES
from swd.i18n import t
from swd.model import CRITERIA, Rule
from swd.ui.formatting import format_number
from swd.ui.theme import PALETTE
from swd.validation.plots import (
    FIGURE_FORMATS,
    FIGURE_WIDTH_CM,
    FONT_SIZE_PT,
    report_style,
    save_figure,
)

_CM = 1 / 2.54
_REFERENCE_CODES: tuple[Rule, ...] = (Rule.A0, Rule.A1, Rule.A3)


def _rule_color(code: Rule | str) -> str:
    return PALETTE.rules[list(Rule).index(Rule(code))]


def delta_figure(
    result: DeltaCalibrationResult,
    account: str = "regular",
    lang: str = "pl",
) -> Figure:
    """Four-panel trade-off of threshold ``delta`` in A2 against A0, A1 and A3."""
    sub = result.metrics[result.metrics["account"] == account]
    if sub.empty:
        raise ValueError(f"no metrics for account {account!r}")
    a2 = sub[sub["rule"] == Rule.A2.value].sort_values("delta")
    candidates = a2[a2["is_candidate"]]
    refs = {code: sub[sub["rule"] == code.value].iloc[0] for code in _REFERENCE_CODES}

    panels = (
        ("calibration.k1_axis", lambda df: df["k1_p50"] / 1000.0, 0),
        ("calibration.k3_axis", lambda df: df["k3_mean"] * 100.0, 1),
        (
            "calibration.friction_axis",
            lambda df: (df["tax_p50"] + df["commission_p50"]) / 1000.0,
            1,
        ),
        ("calibration.rebalances_axis", lambda df: df["rebalances_per_year"], 1),
    )

    with report_style():
        figure = Figure(figsize=(FIGURE_WIDTH_CM * _CM, 11.4 * _CM), layout="constrained")
        axes = figure.subplots(2, 2, sharex=True)
        x_vals = a2["delta"].to_numpy(dtype=float) * 100.0
        x_cand = candidates["delta"].to_numpy(dtype=float) * 100.0

        for idx, (axis_key, extractor, decimals) in enumerate(panels):
            axis = axes[idx // 2, idx % 2]
            for ref_code in _REFERENCE_CODES:
                ref_row = pd.DataFrame([refs[ref_code]])
                ref_y = float(extractor(ref_row).iloc[0])
                axis.axhline(
                    ref_y,
                    color=_rule_color(ref_code),
                    linestyle="--",
                    linewidth=1.0,
                    alpha=0.85,
                    label=t(f"rule.{ref_code.value}.name", lang) if idx == 0 else None,
                )
            y_vals = extractor(a2).to_numpy(dtype=float)
            y_cand = extractor(candidates).to_numpy(dtype=float)
            a2_color = _rule_color(Rule.A2)
            axis.plot(
                x_vals,
                y_vals,
                color=a2_color,
                marker="o",
                markersize=3.2,
                linewidth=1.3,
                label=t("rule.A2.name", lang) if idx == 0 else None,
            )
            axis.scatter(x_cand, y_cand, color=a2_color, s=28, zorder=4)
            axis.set_ylabel(t(axis_key, lang))
            axis.yaxis.set_major_formatter(
                FuncFormatter(lambda v, _, d=decimals: format_number(v, d, lang))
            )
            axis.xaxis.set_major_formatter(FuncFormatter(lambda v, _: format_number(v, 0, lang)))
            axis.grid(alpha=0.3)
            if idx // 2 == 1:
                axis.set_xlabel(t("calibration.delta_axis", lang))

        handles, labels = axes[0, 0].get_legend_handles_labels()
        order = [
            labels.index(t(f"rule.{code.value}.name", lang))
            for code in Rule
            if t(f"rule.{code.value}.name", lang) in labels
        ]
        figure.legend(
            [handles[i] for i in order],
            [labels[i] for i in order],
            loc="outside upper center",
            ncols=2,
            frameon=False,
        )
    return figure


def _grouped_score_bars(
    figure: Figure,
    table: pd.DataFrame,
    group_col: str,
    groups: Sequence[str],
    group_labels: Sequence[str],
    lang: str,
) -> None:
    axes = figure.subplots(1, len(PROFILES), sharey=True)
    x = np.arange(len(groups), dtype=float)
    width = 0.19
    offsets = (np.arange(len(Rule)) - (len(Rule) - 1) / 2.0) * width

    for p_idx, profile in enumerate(PROFILES):
        axis = axes[p_idx]
        sub = table[table["profile"] == profile]
        for r_idx, code in enumerate(Rule):
            rule_sub = sub[sub["rule"] == code.value].set_index(group_col)
            scores = [float(rule_sub.at[g, "score"]) for g in groups]
            axis.bar(
                x + offsets[r_idx],
                scores,
                width=width,
                color=_rule_color(code),
                label=t(f"rule.{code.value}.name", lang) if p_idx == 0 else None,
            )
        axis.set_title(t(f"profile.{profile}", lang), fontsize=FONT_SIZE_PT)
        axis.set_xticks(x, group_labels)
        axis.tick_params(axis="x", labelsize=FONT_SIZE_PT - 1.0)
        axis.set_ylim(0.0, 1.05)
        axis.yaxis.set_major_formatter(FuncFormatter(lambda v, _: format_number(v, 1, lang)))
        axis.grid(axis="y", alpha=0.3)
        if p_idx == 0:
            axis.set_ylabel(t("calibration.score_axis", lang))

    handles, labels = axes[0].get_legend_handles_labels()
    figure.legend(handles, labels, loc="outside upper center", ncols=2, frameon=False)


def costs_tax_figure(result: CostTaxResult, lang: str = "pl") -> Figure:
    """Scores of A0-A3 in the 3 investor profiles across the 4 account/commission regimes."""
    groups = [case.key for case in COST_TAX_CASES if case.key in set(result.ranking["case"])]
    labels = [t(f"calibration.case_{key}", lang) for key in groups]
    with report_style():
        figure = Figure(figsize=(FIGURE_WIDTH_CM * _CM, 6.8 * _CM), layout="constrained")
        _grouped_score_bars(figure, result.ranking, "case", groups, labels, lang)
    return figure


def ahp_figure(
    table: pd.DataFrame,
    account: str = "regular",
    lang: str = "pl",
) -> Figure:
    """Scores of A0-A3 across one-at-a-time +/-10% AHP weight perturbations in each profile."""
    sub_acc = table[table["account"] == account]
    if sub_acc.empty:
        raise ValueError(f"no AHP sensitivity rows for account {account!r}")

    steps: list[tuple[str, float, str]] = [
        ("baseline", 1.0, t("calibration.baseline_short", lang)),
    ]
    for crit_code in CRITERIA:
        for factor in sorted(AHP_FACTORS):
            sign = "-" if factor < 1.0 else "+"
            steps.append((crit_code, factor, f"{crit_code}{sign}"))

    with report_style():
        figure = Figure(figsize=(FIGURE_WIDTH_CM * _CM, 6.8 * _CM), layout="constrained")
        axes = figure.subplots(1, len(PROFILES), sharey=True)
        x = np.arange(len(steps), dtype=float)
        tick_labels = [label for _, _, label in steps]

        for p_idx, profile in enumerate(PROFILES):
            axis = axes[p_idx]
            prof_df = sub_acc[sub_acc["profile"] == profile]
            for code in Rule:
                rule_df = prof_df[prof_df["rule"] == code.value]
                scores = []
                for crit_label, factor, _ in steps:
                    match = rule_df[
                        (rule_df["criterion"] == crit_label) & np.isclose(rule_df["factor"], factor)
                    ]
                    scores.append(float(match["score"].iloc[0]))
                color = _rule_color(code)
                axis.axhline(scores[0], color=color, linestyle=":", linewidth=0.8, alpha=0.7)
                axis.plot(
                    x,
                    scores,
                    color=color,
                    marker="o",
                    markersize=3.0,
                    linewidth=1.1,
                    label=t(f"rule.{code.value}.name", lang) if p_idx == 0 else None,
                )
            axis.set_title(t(f"profile.{profile}", lang), fontsize=FONT_SIZE_PT)
            axis.set_xticks(x, tick_labels, rotation=45)
            axis.tick_params(axis="x", labelsize=FONT_SIZE_PT - 1.0)
            axis.set_ylim(0.0, 1.05)
            axis.set_xlabel(t("calibration.perturbation_axis", lang))
            axis.yaxis.set_major_formatter(FuncFormatter(lambda v, _: format_number(v, 1, lang)))
            axis.grid(alpha=0.3)
            if p_idx == 0:
                axis.set_ylabel(t("calibration.score_axis", lang))

        handles, labels = axes[0].get_legend_handles_labels()
        figure.legend(handles, labels, loc="outside upper center", ncols=2, frameon=False)
    return figure


def k4_figure(
    table: pd.DataFrame,
    account: str = "regular",
    lang: str = "pl",
) -> Figure:
    """Scores of A0-A3 under the 3 definitions of K4 in each investor profile."""
    sub = table[table["account"] == account]
    if sub.empty:
        raise ValueError(f"no K4 sensitivity rows for account {account!r}")
    groups = [mode for mode in K4_MODES if mode in set(sub["k4_mode"])]
    labels = [t(f"calibration.k4_{mode}", lang) for mode in groups]
    with report_style():
        figure = Figure(figsize=(FIGURE_WIDTH_CM * _CM, 6.5 * _CM), layout="constrained")
        _grouped_score_bars(figure, sub, "k4_mode", groups, labels, lang)
    return figure


__all__ = [
    "FIGURE_FORMATS",
    "FIGURE_WIDTH_CM",
    "ahp_figure",
    "costs_tax_figure",
    "delta_figure",
    "k4_figure",
    "save_figure",
]
