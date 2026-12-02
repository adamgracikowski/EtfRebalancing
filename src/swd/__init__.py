"""Decision support system for choosing an ETF portfolio rebalancing rule (A0-A3)."""

from swd.ahp import CR_THRESHOLD, PAIRS, PROFILES, Ahp, Ranker, comparison_matrix
from swd.data import DEFAULT_RETURNS_PATH, load_returns, synthetic_returns
from swd.metrics import Evaluator
from swd.model import ASSETS, CRITERIA, Params, Rule
from swd.montecarlo import MonteCarlo
from swd.results import (
    HISTORY_COLUMNS,
    PERCENTILES,
    RANKING_STATISTICS,
    History,
    Metrics,
    VariantResult,
)
from swd.rules import BuyAndHold, Calendar, CashFlow, RebalancingRule, Threshold, make_rule
from swd.simulate import Simulator, StubSimulator

__all__ = [
    "ASSETS",
    "CRITERIA",
    "CR_THRESHOLD",
    "DEFAULT_RETURNS_PATH",
    "HISTORY_COLUMNS",
    "PAIRS",
    "PERCENTILES",
    "PROFILES",
    "RANKING_STATISTICS",
    "Ahp",
    "BuyAndHold",
    "Calendar",
    "CashFlow",
    "Evaluator",
    "History",
    "Metrics",
    "MonteCarlo",
    "Params",
    "Ranker",
    "RebalancingRule",
    "Rule",
    "Simulator",
    "StubSimulator",
    "Threshold",
    "VariantResult",
    "comparison_matrix",
    "load_returns",
    "make_rule",
    "synthetic_returns",
]
