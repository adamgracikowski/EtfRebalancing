"""Presentation layer of the Streamlit application: labels, number formatting, tables, charts.

The modules do not use Streamlit, so they can be tested without running the application.
Every text comes from ``swd.i18n.t``.
"""

from swd.ui.charts import (
    contribution_chart,
    score_contributions,
    value_chart,
    value_chart_data,
    weights_chart,
)
from swd.ui.formatting import format_number
from swd.ui.labels import (
    MEASURES,
    Measure,
    criterion_name,
    measure_label,
    rule_name,
    saaty_label,
)
from swd.ui.tables import criteria_view, distribution_view, ranking_view
from swd.ui.theme import PALETTE, Palette

__all__ = [
    "MEASURES",
    "PALETTE",
    "Measure",
    "Palette",
    "contribution_chart",
    "criteria_view",
    "criterion_name",
    "distribution_view",
    "format_number",
    "measure_label",
    "ranking_view",
    "rule_name",
    "saaty_label",
    "score_contributions",
    "value_chart",
    "value_chart_data",
    "weights_chart",
]
