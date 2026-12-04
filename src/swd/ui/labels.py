"""Display names of rules, criteria, measures and pairwise comparisons."""

from dataclasses import dataclass

from swd.ahp import nearest_saaty
from swd.i18n import t
from swd.model import CRITERIA


@dataclass(frozen=True)
class Measure:
    """How a measure is displayed.

    Attributes:
        scale: factor applied before display, 100 for fractions shown in percent.
        decimals: number of decimals shown.
    """

    scale: float
    decimals: int


MEASURES: dict[str, Measure] = {
    "K1": Measure(scale=1.0, decimals=0),
    "K2": Measure(scale=100.0, decimals=1),
    "K3": Measure(scale=100.0, decimals=1),
    "K4": Measure(scale=1.0, decimals=1),
    "cagr": Measure(scale=100.0, decimals=2),
    "sharpe": Measure(scale=1.0, decimals=2),
    "tax": Measure(scale=1.0, decimals=0),
    "commission": Measure(scale=1.0, decimals=0),
}
"""Display of each measure of ``VariantResult.summary()``: fractions in percent or percentage
points, amounts in whole PLN."""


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


def saaty_label(value: float, first: str, second: str, lang: str) -> str:
    """Label of the comparison ``value`` of criteria ``first`` and ``second`` (codes)."""
    value = nearest_saaty(value)
    if value == 1.0:
        return t("pref.equal", lang)
    if value > 1:
        return t("pref.more", lang, code=first, times=round(value))
    return t("pref.more", lang, code=second, times=round(1 / value))
