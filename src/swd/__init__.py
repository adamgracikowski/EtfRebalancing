"""Decision support system for choosing an ETF portfolio rebalancing rule (A0-A3)."""

from swd.ahp import (
    CR_THRESHOLD,
    PAIRS,
    PROFILE_COMPARISONS,
    PROFILES,
    SAATY_SCALE,
    Ahp,
    Ranker,
    comparison_matrix,
    nearest_saaty,
    saaty_towards,
)
from swd.data import DEFAULT_RETURNS_PATH, load_returns, synthetic_returns
from swd.metrics import Evaluator
from swd.model import ASSETS, CRITERIA, Params, Rule
from swd.montecarlo import MonteCarlo
from swd.pipeline import process_pool, run_variant, run_variants
from swd.results import (
    HISTORY_COLUMNS,
    PERCENTILES,
    RANKING_STATISTICS,
    History,
    Metrics,
    VariantResult,
    VariantSummary,
    ranking_criteria,
)
from swd.rules import BuyAndHold, Calendar, CashFlow, RebalancingRule, Threshold, make_rule
from swd.simulate import PortfolioSimulator, Simulator, StubSimulator

__all__ = [
    "ASSETS",
    "CRITERIA",
    "CR_THRESHOLD",
    "DEFAULT_RETURNS_PATH",
    "HISTORY_COLUMNS",
    "PAIRS",
    "PERCENTILES",
    "PROFILES",
    "PROFILE_COMPARISONS",
    "RANKING_STATISTICS",
    "SAATY_SCALE",
    "Ahp",
    "BuyAndHold",
    "Calendar",
    "CashFlow",
    "Evaluator",
    "History",
    "Metrics",
    "MonteCarlo",
    "Params",
    "PortfolioSimulator",
    "Ranker",
    "RebalancingRule",
    "Rule",
    "Simulator",
    "StubSimulator",
    "Threshold",
    "VariantResult",
    "VariantSummary",
    "comparison_matrix",
    "load_returns",
    "make_rule",
    "nearest_saaty",
    "process_pool",
    "ranking_criteria",
    "run_variant",
    "run_variants",
    "saaty_towards",
    "synthetic_returns",
]
