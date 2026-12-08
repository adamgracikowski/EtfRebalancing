"""Calibration of the threshold parameter ``delta`` of rebalancing rule A2."""

from collections.abc import Mapping, Sequence
from concurrent.futures import Executor
from dataclasses import dataclass, replace

import numpy as np
import pandas as pd

from swd.ahp import PROFILES, Ahp, Ranker
from swd.calibration.trades import RuleEvaluation, evaluate_rule
from swd.model import Params, Rule
from swd.montecarlo import MonteCarlo

CALIBRATION_DELTAS: tuple[float, ...] = (0.03, 0.05, 0.10)
"""Candidate thresholds (3, 5 and 10 pp) specified in the problem card Z1."""

DELTA_GRID: tuple[float, ...] = (0.02, 0.03, 0.04, 0.05, 0.07, 0.10, 0.15)
"""Extended grid of thresholds for the K1-K3 trade-off curve around the Z1 candidates."""

_DEFAULT_PARAMS = Params()

ACCOUNT_TAX_RATES: dict[str, float] = {"regular": _DEFAULT_PARAMS.tax_rate, "ike": 0.0}
"""Tax rates of the two account types compared during calibration."""

_REFERENCE_RULES: tuple[Rule, ...] = (Rule.A0, Rule.A1, Rule.A3)


@dataclass(frozen=True, eq=False)
class DeltaCalibrationResult:
    """Metrics across ``deltas`` (with reference rules A0, A1, A3) and rankings of candidates."""

    metrics: pd.DataFrame
    ranking: pd.DataFrame


def _matching_delta(value: float, targets: Sequence[float]) -> float | None:
    for target in targets:
        if np.isclose(value, target, rtol=0.0, atol=1e-9):
            return float(target)
    return None


def _metrics_row(
    account: str,
    evaluation: RuleEvaluation,
    delta: float | None,
    is_candidate: bool,
) -> dict[str, object]:
    table = evaluation.summary.summary
    return {
        "account": account,
        "rule": evaluation.rule.value,
        "delta": np.nan if delta is None else float(delta),
        "is_candidate": bool(is_candidate),
        "k1_p10": float(table.at["K1", "p10"]),
        "k1_p50": float(table.at["K1", "p50"]),
        "k1_p90": float(table.at["K1", "p90"]),
        "k2_p50": float(table.at["K2", "p50"]),
        "k2_p90": float(table.at["K2", "p90"]),
        "k3_mean": float(table.at["K3", "mean"]),
        "k4_mean": float(table.at["K4", "mean"]),
        "rebalances_per_year": evaluation.rebalances_per_year,
        "rebalancing_trades_per_year": evaluation.k4_modes["rebalancing_only"],
        "cagr_p50": float(table.at["cagr", "p50"]),
        "sharpe_p50": float(table.at["sharpe", "p50"]),
        "tax_p50": float(table.at["tax", "p50"]),
        "commission_p50": float(table.at["commission", "p50"]),
    }


def calibrate_delta(
    returns: pd.DataFrame,
    params: Params = _DEFAULT_PARAMS,
    deltas: Sequence[float] = DELTA_GRID,
    candidates: Sequence[float] = CALIBRATION_DELTAS,
    accounts: Mapping[str, float] = ACCOUNT_TAX_RATES,
    montecarlo: MonteCarlo | None = None,
    executor: Executor | None = None,
    baseline_by_account: Mapping[str, Mapping[str, RuleEvaluation]] | None = None,
) -> DeltaCalibrationResult:
    """Evaluate A2 across ``deltas`` against A0, A1, A3 and rank each ``candidates`` threshold."""
    if not deltas:
        raise ValueError("deltas must not be empty")
    missing = [c for c in candidates if _matching_delta(c, deltas) is None]
    if missing:
        raise ValueError(f"candidates must belong to deltas; missing: {missing}")

    ref_evals: dict[tuple[str, str], RuleEvaluation] = {}
    a2_evals: dict[tuple[str, float], RuleEvaluation] = {}
    pending_ref: list[tuple[str, Rule, Params]] = []
    pending_a2: list[tuple[str, float, Params]] = []

    for account, tax_rate in accounts.items():
        acc_params = replace(params, tax_rate=tax_rate)
        precomputed = (baseline_by_account or {}).get(account, {})
        for rule in _REFERENCE_RULES:
            if rule.value in precomputed:
                ref_evals[(account, rule.value)] = precomputed[rule.value]
            else:
                pending_ref.append((account, rule, acc_params))
        for delta in deltas:
            delta_val = float(delta)
            if Rule.A2.value in precomputed and np.isclose(
                delta_val, params.delta, rtol=0.0, atol=1e-9
            ):
                a2_evals[(account, delta_val)] = precomputed[Rule.A2.value]
            else:
                pending_a2.append((account, delta_val, replace(acc_params, delta=delta_val)))

    if executor is None:
        for account, rule, run_params in pending_ref:
            ref_evals[(account, rule.value)] = evaluate_rule(returns, run_params, rule, montecarlo)
        for account, delta_val, run_params in pending_a2:
            a2_evals[(account, delta_val)] = evaluate_rule(returns, run_params, Rule.A2, montecarlo)
    else:
        ref_futures = {
            (account, rule.value): executor.submit(
                evaluate_rule, returns, run_params, rule, montecarlo
            )
            for account, rule, run_params in pending_ref
        }
        a2_futures = {
            (account, delta_val): executor.submit(
                evaluate_rule, returns, run_params, Rule.A2, montecarlo
            )
            for account, delta_val, run_params in pending_a2
        }
        for key, future in ref_futures.items():
            ref_evals[key] = future.result()
        for key, future in a2_futures.items():
            a2_evals[key] = future.result()

    metric_rows = []
    ranking_rows = []
    for account in accounts:
        for rule in _REFERENCE_RULES:
            metric_rows.append(_metrics_row(account, ref_evals[(account, rule.value)], None, False))
        for delta in deltas:
            delta_val = float(delta)
            is_cand = _matching_delta(delta_val, candidates) is not None
            metric_rows.append(
                _metrics_row(account, a2_evals[(account, delta_val)], delta_val, is_cand)
            )
        for cand in candidates:
            grid_delta = _matching_delta(cand, deltas)
            assert grid_delta is not None
            variant_map = {
                Rule.A0.value: ref_evals[(account, Rule.A0.value)],
                Rule.A1.value: ref_evals[(account, Rule.A1.value)],
                Rule.A2.value: a2_evals[(account, grid_delta)],
                Rule.A3.value: ref_evals[(account, Rule.A3.value)],
            }
            criteria_df = pd.DataFrame({code: ev.criteria() for code, ev in variant_map.items()}).T
            for profile in PROFILES:
                ranked = Ranker(Ahp.from_profile(profile).weights, params.mdd_limit).rank(
                    criteria_df
                )
                for code in Rule:
                    row = ranked.loc[code.value]
                    ranking_rows.append(
                        {
                            "account": account,
                            "delta": float(cand),
                            "profile": profile,
                            "rule": code.value,
                            "score": float(row["score"]),
                            "rank": int(row["rank"]),
                            "mdd_breach": bool(row["mdd_breach"]),
                        }
                    )

    return DeltaCalibrationResult(
        metrics=pd.DataFrame(metric_rows),
        ranking=pd.DataFrame(ranking_rows),
    )
