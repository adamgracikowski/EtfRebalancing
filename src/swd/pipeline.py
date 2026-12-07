"""Evaluation of rules A0-A3 on Monte Carlo paths, optionally one rule per worker process.

One run of a rule simulates it on every Monte Carlo path with ``PortfolioSimulator``,
evaluates each history with ``Evaluator`` and keeps only the aggregated tables
(``VariantSummary``). Rules are independent, so several of them can run in parallel in a
process pool; each worker draws the paths itself from the same seed, so all rules still see
identical scenarios.
"""

import multiprocessing
import os
from collections.abc import Iterable
from concurrent.futures import Executor, ProcessPoolExecutor

import pandas as pd

from swd.metrics import Evaluator
from swd.model import Params, Rule
from swd.montecarlo import MonteCarlo
from swd.results import VariantResult, VariantSummary
from swd.rules import make_rule
from swd.simulate import PortfolioSimulator

MAX_WORKERS = 4
"""Default upper bound of worker processes: one per rule A0-A3."""


def run_variant(
    returns: pd.DataFrame,
    params: Params,
    code: Rule | str,
    montecarlo: MonteCarlo | None = None,
) -> VariantSummary:
    """Simulate and evaluate rule ``code`` on the Monte Carlo paths drawn from ``returns``.

    ``montecarlo`` defaults to ``MonteCarlo(months=params.months)`` (500 paths, 12-month
    blocks, seed 42). Only the aggregated tables are returned, not the histories of all paths.
    """
    code = Rule(code)
    if montecarlo is None:
        montecarlo = MonteCarlo(months=params.months)
    simulator = PortfolioSimulator(params)
    evaluator = Evaluator(params)
    rule = make_rule(code, params)
    histories = [simulator.run(path, rule) for path in montecarlo.paths(returns)]
    metrics = [evaluator.evaluate(history) for history in histories]
    return VariantResult(code, histories, metrics).aggregate()


def run_variants(
    returns: pd.DataFrame,
    params: Params,
    codes: Iterable[Rule | str] = tuple(Rule),
    montecarlo: MonteCarlo | None = None,
    executor: Executor | None = None,
) -> dict[str, VariantSummary]:
    """``run_variant`` for every rule in ``codes``, keyed by the rule code in that order.

    Without ``executor`` the rules run one after another in this process. With an executor
    (e.g. ``process_pool()``) every rule is one task, so the rules run in parallel.
    """
    codes = [Rule(code) for code in codes]
    if executor is None:
        return {code.value: run_variant(returns, params, code, montecarlo) for code in codes}
    futures = {
        code.value: executor.submit(run_variant, returns, params, code, montecarlo)
        for code in codes
    }
    return {code: future.result() for code, future in futures.items()}


def process_pool(workers: int | None = None) -> ProcessPoolExecutor:
    """Process pool for ``run_variants``, ``min(MAX_WORKERS, CPU count)`` workers by default.

    Workers are started with the ``spawn`` method on every system. ``fork``, the default on
    Linux, copies a process that may run other threads (e.g. a Streamlit server), which can
    deadlock and is deprecated in that case.
    """
    if workers is None:
        workers = min(MAX_WORKERS, os.cpu_count() or 1)
    return ProcessPoolExecutor(max_workers=workers, mp_context=multiprocessing.get_context("spawn"))
