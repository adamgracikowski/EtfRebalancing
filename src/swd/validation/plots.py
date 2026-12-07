"""Figures of the validation results (matplotlib, without pyplot), with texts from the locales."""

from contextlib import contextmanager
from functools import cache
from importlib import resources
from pathlib import Path

import matplotlib
import numpy as np
from matplotlib import font_manager
from matplotlib.figure import Figure
from matplotlib.ticker import FuncFormatter

from swd.i18n import t
from swd.metrics import Evaluator
from swd.model import Params, Rule
from swd.ui.theme import PALETTE
from swd.validation.calculator import CALCULATOR_RUNS, CalculatorComparison, CalculatorRun
from swd.validation.scenarios import ScenarioResult

FIGURE_FORMATS: tuple[str, ...] = ("png", "pdf")
"""File formats written by ``save_figure``: PNG for preview, PDF for the LaTeX report."""

FIGURE_WIDTH_CM = 15.0
"""Figure width, equal to the text width of the report, so figures are included at scale 1."""

FONT_FILE = "lmroman10-regular.otf"
"""Latin Modern Roman, the font of the LaTeX documents (package ``lmodern``), shipped in
``swd/validation/fonts/`` under the GUST Font License."""

FONT_SIZE_PT = 9.0
"""Font size of all figure texts, slightly below the 10 pt body text of the report."""

_DPI = 200
_CM = 1 / 2.54


@cache
def _font_name() -> str:
    path = resources.files("swd.validation").joinpath("fonts", FONT_FILE)
    with resources.as_file(path) as font_path:
        font_manager.fontManager.addfont(str(font_path))
        return font_manager.FontProperties(fname=str(font_path)).get_name()


@contextmanager
def report_style():
    """Matplotlib settings of the report figures: Latin Modern Roman at ``FONT_SIZE_PT``.

    Texts are created and laid out both when a figure is built and when it is saved, so both
    ``scenario_figure`` and ``save_figure`` run inside this context.
    """
    style = {
        "font.family": _font_name(),
        "font.size": FONT_SIZE_PT,
        "mathtext.fontset": "cm",
        "axes.unicode_minus": False,
    }
    with matplotlib.rc_context(style):
        yield


def _number(value: float, decimals: int, lang: str) -> str:
    text = f"{value:,.{decimals}f}".replace(",", " ")
    return text.replace(".", ",") if lang == "pl" else text


def scenario_figure(result: ScenarioResult, params: Params, lang: str = "pl") -> Figure:
    """Two panels for one scenario: net value of A0-A3 and the drawdown of the unit value.

    The upper panel shows ``net_value`` in thousands of PLN with the sum of contributions as
    a dashed line. The lower panel shows the drawdown of the unit value (the quantity behind
    K2), ``U_t / max_{s <= t} U_s - 1`` in percent, with the starting value 1 as the first
    peak. There is no title: the report describes figures in their captions.
    """
    evaluator = Evaluator(params)
    with report_style():
        figure = Figure(figsize=(FIGURE_WIDTH_CM * _CM, 11 * _CM), layout="constrained")
        value_axis, drawdown_axis = figure.subplots(2, 1, sharex=True, height_ratios=(3, 2))
        dates = None
        for color, code in zip(PALETTE.rules, Rule, strict=True):
            history = result.histories[code]
            dates = history.frame.index
            label = t(f"rule.{code.value}.name", lang)
            value_axis.plot(dates, history.frame["net_value"] / 1000, color=color, label=label)
            unit = evaluator.unit_value(history).to_numpy()
            peak = np.maximum.accumulate(np.concatenate([[1.0], unit]))[1:]
            drawdown_axis.plot(dates, (unit / peak - 1) * 100, color=color, label=label)
        paid = np.cumsum(evaluator.contributions(len(dates))) / 1000
        value_axis.plot(
            dates,
            paid,
            color=PALETTE.neutral,
            linestyle="--",
            label=t("validation.contributions", lang),
        )
        value_axis.set_ylabel(t("validation.value_axis", lang))
        value_axis.yaxis.set_major_formatter(FuncFormatter(lambda v, _: _number(v, 0, lang)))
        value_axis.legend(loc="upper left")
        drawdown_axis.set_ylabel(t("validation.drawdown_axis", lang))
        drawdown_axis.yaxis.set_major_formatter(FuncFormatter(lambda v, _: _number(v, 0, lang)))
        for axis in (value_axis, drawdown_axis):
            axis.grid(alpha=0.3)
    return figure


def calculator_figure(
    comparison: CalculatorComparison,
    runs: tuple[CalculatorRun, ...] = CALCULATOR_RUNS,
    lang: str = "pl",
) -> Figure:
    """Relative difference of month-end values of our rules and the calculator, in percent.

    End-to-end level: the application's rules on our fund returns against the calculator's
    runs. The upper panel shows the runs without contributions, the lower one the runs with
    monthly contributions. Lines take the color of their rule.
    """
    differences = comparison.differences * 100
    with report_style():
        figure = Figure(figsize=(FIGURE_WIDTH_CM * _CM, 10 * _CM), layout="constrained")
        axes = figure.subplots(2, 1, sharex=True)
        for axis, with_contributions in zip(axes, (False, True), strict=True):
            for run in runs:
                if (run.contribution > 0) != with_contributions:
                    continue
                name = t(f"rule.{run.rule.value}.name", lang)
                if with_contributions:
                    name = t("validation.with_contributions", lang, rule=name)
                color = PALETTE.rules[list(Rule).index(run.rule)]
                axis.plot(differences.index, differences[run.name], color=color, label=name)
            axis.axhline(0.0, color=PALETTE.neutral, linewidth=0.8)
            axis.set_ylabel(t("validation.difference_axis", lang))
            axis.yaxis.set_major_formatter(FuncFormatter(lambda v, _: _number(v, 1, lang)))
            axis.legend(
                loc="lower left",
                bbox_to_anchor=(0.0, 1.0),
                ncols=2,
                frameon=False,
                borderaxespad=0.2,
            )
            axis.grid(alpha=0.3)
    return figure


def save_figure(figure: Figure, stem: Path) -> list[Path]:
    """Write ``figure`` as ``stem`` with each suffix of ``FIGURE_FORMATS``; return the paths.

    The PDF has no creation date, so rerunning on the same data gives identical files.
    """
    stem.parent.mkdir(parents=True, exist_ok=True)
    paths = [stem.with_suffix(f".{fmt}") for fmt in FIGURE_FORMATS]
    with report_style():
        for path in paths:
            metadata = {"CreationDate": None} if path.suffix == ".pdf" else None
            figure.savefig(path, dpi=_DPI, metadata=metadata)
    return paths
