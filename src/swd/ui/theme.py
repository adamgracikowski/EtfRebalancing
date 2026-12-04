"""Colors of the charts.

The widget colors live in ``.streamlit/config.toml``; its ``primaryColor`` is the first rule
color, so both places share one palette.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Palette:
    """Chart colors.

    Attributes:
        rules: colors of rules A0-A3, in this order on every chart.
        criteria: colors of criteria K1-K4, distinct from the rule colors.
        neutral: color of marks that are not an alternative or a criterion, e.g. the sum of
            contributions, the crosshair and value labels. Readable on light and dark
            backgrounds.
    """

    rules: tuple[str, ...]
    criteria: tuple[str, ...]
    neutral: str


PALETTE = Palette(
    rules=("#257de0", "#f47230", "#00b894", "#f2a600"),
    criteria=("#6a4ce2", "#ee7fac", "#008a17", "#ec4647"),
    neutral="#8c8c8c",
)
"""Palette used in the light and the dark theme."""
