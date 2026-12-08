"""Repetition of the calibration and sensitivity analyses across Monte Carlo seeds.

One seed of 500 paths is not enough to separate alternatives whose criteria differ by less
than the Monte Carlo noise (e.g. the K1 medians of A1 and A2 differ by about 0.1%). Every
analysis is therefore run for each seed of ``CALIBRATION_SEEDS`` and each conclusion is
stated with the number of seeds in which it holds.
"""

from collections.abc import Sequence
from concurrent.futures import Executor
from dataclasses import dataclass

import pandas as pd

from swd.calibration.delta import (
    CALIBRATION_DELTAS,
    DELTA_GRID,
    DeltaCalibrationResult,
    calibrate_delta,
)
from swd.calibration.sensitivity import (
    CALIBRATION_SEEDS,
    CostTaxResult,
    ahp_sensitivity,
    costs_tax_sensitivity,
    k4_sensitivity,
)
from swd.model import Params, Rule
from swd.montecarlo import MonteCarlo

_DEFAULT_PARAMS = Params()
_DEFAULT_MC = MonteCarlo()


@dataclass(frozen=True, eq=False)
class SeedRun:
    """Results of all analyses for one Monte Carlo seed."""

    seed: int
    cost_tax: CostTaxResult
    delta: DeltaCalibrationResult
    ahp: pd.DataFrame
    k4: pd.DataFrame


def run_seed(
    returns: pd.DataFrame,
    params: Params = _DEFAULT_PARAMS,
    seed: int = _DEFAULT_MC.seed,
    n_paths: int = _DEFAULT_MC.n,
    block: int = _DEFAULT_MC.block,
    deltas: Sequence[float] = DELTA_GRID,
    candidates: Sequence[float] = CALIBRATION_DELTAS,
    executor: Executor | None = None,
) -> SeedRun:
    """Run the cost/tax, threshold, AHP and K4 analyses on the paths of one ``seed``."""
    montecarlo = MonteCarlo(n=n_paths, block=block, months=params.months, seed=int(seed))
    cost_tax = costs_tax_sensitivity(returns, params, montecarlo=montecarlo, executor=executor)
    by_account = {
        "regular": cost_tax.evaluations["regular_commission"],
        "ike": cost_tax.evaluations["ike_commission"],
    }
    delta = calibrate_delta(
        returns,
        params,
        deltas=deltas,
        candidates=candidates,
        montecarlo=montecarlo,
        executor=executor,
        baseline_by_account=by_account,
    )
    return SeedRun(
        seed=int(seed),
        cost_tax=cost_tax,
        delta=delta,
        ahp=ahp_sensitivity(by_account, mdd_limit=params.mdd_limit),
        k4=k4_sensitivity(by_account, mdd_limit=params.mdd_limit),
    )


def run_seeds(
    returns: pd.DataFrame,
    params: Params = _DEFAULT_PARAMS,
    seeds: Sequence[int] = CALIBRATION_SEEDS,
    n_paths: int = _DEFAULT_MC.n,
    block: int = _DEFAULT_MC.block,
    deltas: Sequence[float] = DELTA_GRID,
    candidates: Sequence[float] = CALIBRATION_DELTAS,
    executor: Executor | None = None,
) -> list[SeedRun]:
    """``run_seed`` for every seed in ``seeds``, in that order."""
    if not seeds:
        raise ValueError("seeds must not be empty")
    return [
        run_seed(returns, params, seed, n_paths, block, deltas, candidates, executor)
        for seed in seeds
    ]


def stack(runs: Sequence[SeedRun], table: str) -> pd.DataFrame:
    """Concatenate one table of every run with a leading ``seed`` column.

    ``table`` is one of ``cost_tax.metrics``, ``cost_tax.ranking``, ``delta.metrics``,
    ``delta.ranking``, ``ahp`` and ``k4``.
    """
    frames = []
    for run in runs:
        frame = run
        for part in table.split("."):
            frame = getattr(frame, part)
        frames.append(frame.assign(seed=run.seed))
    result = pd.concat(frames, ignore_index=True)
    return result[["seed", *[c for c in result.columns if c != "seed"]]]


def winner_counts(ranking: pd.DataFrame, group_cols: Sequence[str]) -> pd.DataFrame:
    """Number of seeds in which each rule ranks first, per group of ``group_cols``.

    ``ranking`` has the columns ``seed``, ``rule``, ``rank`` and ``group_cols``. Returns one
    row per group and rule with the columns ``group_cols``, ``rule``, ``wins`` and ``seeds``.
    """
    group_cols = list(group_cols)
    n_seeds = ranking.groupby(group_cols)["seed"].nunique()
    firsts = ranking[ranking["rank"] == 1]
    wins = firsts.groupby([*group_cols, "rule"])["seed"].nunique()
    rows = []
    for key, seeds in n_seeds.items():
        key = key if isinstance(key, tuple) else (key,)
        for code in Rule:
            rows.append(
                {
                    **dict(zip(group_cols, key, strict=True)),
                    "rule": code.value,
                    "wins": int(wins.get((*key, code.value), 0)),
                    "seeds": int(seeds),
                }
            )
    return pd.DataFrame(rows)


def ahead_counts(
    ranking: pd.DataFrame,
    group_cols: Sequence[str],
    first: str,
    second: str,
) -> pd.DataFrame:
    """Number of seeds in which rule ``first`` ranks ahead of rule ``second``, per group.

    Returns the columns ``group_cols``, ``ahead`` and ``seeds``.
    """
    group_cols = list(group_cols)
    ranks = ranking.pivot_table(index=[*group_cols, "seed"], columns="rule", values="rank")
    ahead = (ranks[first] < ranks[second]).groupby(level=group_cols)
    return pd.DataFrame(
        {"ahead": ahead.sum().astype(int), "seeds": ahead.size().astype(int)}
    ).reset_index()


def ahp_winner_changes(ahp: pd.DataFrame) -> pd.DataFrame:
    """Baseline winner and the number of +/-10% weight perturbations changing it, per seed.

    Returns one row per seed, account and profile with the columns ``winner``,
    ``perturbations`` and ``winner_changes``.
    """
    rows = ahp[ahp["rule"] == Rule.A0.value]
    base = rows[rows["criterion"] == "baseline"].set_index(["seed", "account", "profile"])
    perturbed = rows[rows["criterion"] != "baseline"]
    grouped = perturbed.groupby(["seed", "account", "profile"])["winner_changed"]
    result = pd.DataFrame(
        {
            "winner": base["winner"],
            "perturbations": grouped.size(),
            "winner_changes": grouped.sum().astype(int),
        }
    )
    return result.reset_index()


def seed_mean(frame: pd.DataFrame, keys: Sequence[str]) -> pd.DataFrame:
    """Mean of the numeric columns over seeds, per combination of ``keys`` (order kept).

    Used for figures, which show the average across seeds instead of a single seed.
    """
    keys = list(keys)
    numeric = [
        c
        for c in frame.columns
        if c not in keys
        and c != "seed"
        and pd.api.types.is_numeric_dtype(frame[c])
        and not pd.api.types.is_bool_dtype(frame[c])
    ]
    return frame.groupby(keys, sort=False, dropna=False)[numeric].mean().reset_index()
