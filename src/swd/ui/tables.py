"""Display tables: criteria, their distribution across paths and the ranking."""

from collections.abc import Mapping

import pandas as pd
from pandas.io.formats.style import Styler

from swd.i18n import t
from swd.model import CRITERIA
from swd.ui.formatting import style_table
from swd.ui.labels import MEASURES, measure_label, rule_name


def criteria_view(criteria: pd.DataFrame, lang: str) -> Styler:
    """Criteria K1-K4 of each rule in display units.

    ``criteria`` has one row per rule (index A0-A3) and the columns ``K1``-``K4`` as they
    enter the ranking. The result has rule names as index and ``measure_label`` columns.
    """
    table = pd.DataFrame(
        {measure_label(code, lang): criteria[code] * MEASURES[code].scale for code in CRITERIA}
    )
    table.index = [rule_name(code, lang) for code in criteria.index]
    decimals = {measure_label(code, lang): MEASURES[code].decimals for code in CRITERIA}
    return style_table(table, decimals, lang)


def distribution_view(summaries: Mapping[str, pd.DataFrame], lang: str) -> Styler:
    """Percentiles and means of every measure across paths, for each rule.

    ``summaries`` maps rule codes to ``VariantResult.summary()`` tables. Rows of the result
    are (measure, rule) pairs, columns the 10th percentile, median, 90th percentile and mean.
    """
    columns = {key: t(f"dist.{key}", lang) for key in ("p10", "p50", "p90", "mean")}
    blocks = {}
    for code, measure in MEASURES.items():
        rows = {
            rule_name(rule, lang): table.loc[code] * measure.scale
            for rule, table in summaries.items()
        }
        block = pd.DataFrame(rows).T
        blocks[measure_label(code, lang)] = block[list(columns)].rename(columns=columns)
    table = pd.concat(blocks)
    decimals = {measure_label(code, lang): measure.decimals for code, measure in MEASURES.items()}
    return style_table(table, decimals, lang, rows=True)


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
    return style_table(table, {score: 3}, lang)
