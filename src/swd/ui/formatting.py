"""Numbers formatted with the separators of the display language, in pandas and in Vega.

Polish uses a space as the thousands separator and a decimal comma, English a comma and a
decimal point.
"""

from collections.abc import Mapping

import altair as alt
import pandas as pd
from pandas.io.formats.style import Styler


def separators(lang: str) -> tuple[str, str]:
    """Decimal and thousands separators of ``lang``."""
    return (",", " ") if lang == "pl" else (".", ",")


def format_number(value: float, digits: int, lang: str) -> str:
    """``value`` rounded to ``digits`` decimals with the separators of ``lang``."""
    text = f"{value:,.{digits}f}"
    if lang == "pl":
        text = text.replace(",", " ").replace(".", ",")
    return text


def style_table(
    table: pd.DataFrame, decimals: Mapping[object, int], lang: str, rows: bool = False
) -> Styler:
    """``table`` with numbers formatted per column (or per first index level when ``rows``).

    ``decimals`` maps column labels (or first-level row labels) to the number of decimals.
    """
    decimal, thousands = separators(lang)
    styler = table.style
    for label, digits in decimals.items():
        subset = pd.IndexSlice[label, :] if rows else [label]
        styler = styler.format(
            precision=digits, decimal=decimal, thousands=thousands, subset=subset
        )
    return styler


def vega_number(expression: str, lang: str) -> str:
    """Vega expression giving the text of a number formatted by ``expression`` in ``lang``.

    Vega formats numbers the English way, so for Polish the thousands separator becomes a
    space and the decimal point a comma.
    """
    if lang != "pl":
        return expression
    return f"replace(replace({expression}, /,/g, ' '), /[.]/g, ',')"


def number_axis(lang: str, number_format: str, **kwargs: object) -> alt.Axis:
    """Axis with numbers formatted by ``number_format`` and the separators of ``lang``."""
    return alt.Axis(format=number_format, labelExpr=vega_number("datum.label", lang), **kwargs)


def number_texts(lang: str, **fields: str) -> dict[str, str]:
    """``transform_calculate`` arguments: ``name=field:format`` becomes formatted text."""
    texts = {}
    for name, spec in fields.items():
        field, number_format = spec.split(":")
        texts[name] = vega_number(f"format(datum['{field}'], '{number_format}')", lang)
    return texts
