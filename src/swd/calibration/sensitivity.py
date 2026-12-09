"""Sensitivity analysis of the A0-A3 ranking: costs, taxes, AHP weights, MC seeds and K4."""

from collections.abc import Mapping, Sequence
from concurrent.futures import Executor
from dataclasses import dataclass, replace

import numpy as np
import pandas as pd

from swd.ahp import PROFILES, Ahp, Ranker
from swd.calibration.trades import K4_MODES, RuleEvaluation, evaluate_rule, evaluate_rules
from swd.model import CRITERIA, Params, Rule
from swd.montecarlo import MonteCarlo

_DEFAULT_PARAMS = Params()
_DEFAULT_MC = MonteCarlo()

AHP_FACTORS: tuple[float, ...] = (0.90, 1.10)
"""Relative multipliers (-10% and +10%) applied one criterion at a time to AHP weights."""

CALIBRATION_SEEDS: tuple[int, ...] = (42, 7, 123, 2026, 9999)
"""Monte Carlo seeds compared in the seed sensitivity check (42 is the default seed)."""


@dataclass(frozen=True)
class CostTaxCase:
    """One combination of account tax rate and broker commission parameters."""

    key: str
    account: str
    tax_rate: float
    commission_rate: float
    commission_min: float

    def apply(self, params: Params) -> Params:
        """Return ``params`` with this case's tax and commission settings."""
        return replace(
            params,
            tax_rate=self.tax_rate,
            commission_rate=self.commission_rate,
            commission_min=self.commission_min,
        )


COST_TAX_CASES: tuple[CostTaxCase, ...] = (
    CostTaxCase(
        "regular_commission",
        "regular",
        _DEFAULT_PARAMS.tax_rate,
        _DEFAULT_PARAMS.commission_rate,
        _DEFAULT_PARAMS.commission_min,
    ),
    CostTaxCase("regular_zero_commission", "regular", _DEFAULT_PARAMS.tax_rate, 0.0, 0.0),
    CostTaxCase(
        "ike_commission",
        "ike",
        0.0,
        _DEFAULT_PARAMS.commission_rate,
        _DEFAULT_PARAMS.commission_min,
    ),
    CostTaxCase("ike_zero_commission", "ike", 0.0, 0.0, 0.0),
)
"""2 x 2 grid of account tax (19% vs 0% IKE) and broker commission (0.29% min 5 PLN vs 0%)."""


@dataclass(frozen=True, eq=False)
class CostTaxResult:
    """Metrics, profile rankings and underlying ``RuleEvaluation`` objects across cost/tax cases."""

    metrics: pd.DataFrame
    ranking: pd.DataFrame
    evaluations: dict[str, dict[str, RuleEvaluation]]


def criteria_frame(
    evaluations: Mapping[str, RuleEvaluation],
    k4_mode: str = "card",
) -> pd.DataFrame:
    """Build the 4 x 4 criteria table (rows A0-A3, columns K1-K4) for ``Ranker``."""
    return pd.DataFrame({code.value: evaluations[code.value].criteria(k4_mode) for code in Rule}).T


def _ranking_order(ranked: pd.DataFrame) -> tuple[tuple[str, int], ...]:
    return tuple((code.value, int(ranked.at[code.value, "rank"])) for code in Rule)


def _winner(ranked: pd.DataFrame) -> str:
    return str(ranked.index[0])


def perturb_weight(weights: np.ndarray, criterion_index: int, factor: float) -> np.ndarray:
    """Scale ``weights[criterion_index]`` by ``factor`` and renormalize the vector to sum 1."""
    weights = np.asarray(weights, dtype=float)
    if weights.shape != (len(CRITERIA),):
        raise ValueError(f"weights must have {len(CRITERIA)} values")
    if not (0 <= criterion_index < len(CRITERIA)):
        raise ValueError(f"criterion_index out of range: {criterion_index}")
    if factor <= 0:
        raise ValueError("factor must be positive")
    perturbed = weights.copy()
    perturbed[criterion_index] *= factor
    total = float(perturbed.sum())
    if total <= 0:
        raise ValueError("perturbed weights must have a positive sum")
    return perturbed / total


def costs_tax_sensitivity(
    returns: pd.DataFrame,
    params: Params = _DEFAULT_PARAMS,
    cases: Sequence[CostTaxCase] = COST_TAX_CASES,
    montecarlo: MonteCarlo | None = None,
    executor: Executor | None = None,
) -> CostTaxResult:
    """Evaluate A0-A3 and their AHP rankings across ``cases`` (reference: ``cases[0]``)."""
    if not cases:
        raise ValueError("cases must not be empty")

    evaluations: dict[str, dict[str, RuleEvaluation]] = {case.key: {} for case in cases}
    if executor is None:
        for case in cases:
            evaluations[case.key] = evaluate_rules(returns, case.apply(params), Rule, montecarlo)
    else:
        futures = {
            (case.key, code.value): executor.submit(
                evaluate_rule, returns, case.apply(params), code, montecarlo
            )
            for case in cases
            for code in Rule
        }
        for (case_key, code), future in futures.items():
            evaluations[case_key][code] = future.result()

    ref_key = cases[0].key
    ref_criteria = criteria_frame(evaluations[ref_key])
    ref_orders: dict[str, tuple[tuple[str, int], ...]] = {}
    ref_winners: dict[str, str] = {}
    for profile in PROFILES:
        ref_ranked = Ranker(Ahp.from_profile(profile).weights, params.mdd_limit).rank(ref_criteria)
        ref_orders[profile] = _ranking_order(ref_ranked)
        ref_winners[profile] = _winner(ref_ranked)

    metric_rows = []
    ranking_rows = []
    for case in cases:
        case_evals = evaluations[case.key]
        for code in Rule:
            ev = case_evals[code.value]
            table = ev.summary.summary
            metric_rows.append(
                {
                    "case": case.key,
                    "account": case.account,
                    "tax_rate": case.tax_rate,
                    "commission_rate": case.commission_rate,
                    "rule": code.value,
                    "k1_p50": float(table.at["K1", "p50"]),
                    "k2_p50": float(table.at["K2", "p50"]),
                    "k3_mean": float(table.at["K3", "mean"]),
                    "k4_mean": float(table.at["K4", "mean"]),
                    "rebalances_per_year": ev.rebalances_per_year,
                    "rebalancing_trades_per_year": ev.k4_modes["rebalancing_only"],
                    "cagr_p50": float(table.at["cagr", "p50"]),
                    "sharpe_p50": float(table.at["sharpe", "p50"]),
                    "tax_p50": float(table.at["tax", "p50"]),
                    "commission_p50": float(table.at["commission", "p50"]),
                }
            )
        crit = criteria_frame(case_evals)
        for profile in PROFILES:
            ranked = Ranker(Ahp.from_profile(profile).weights, params.mdd_limit).rank(crit)
            winner = _winner(ranked)
            order_changed = _ranking_order(ranked) != ref_orders[profile]
            winner_changed = winner != ref_winners[profile]
            for code in Rule:
                row = ranked.loc[code.value]
                ranking_rows.append(
                    {
                        "case": case.key,
                        "account": case.account,
                        "tax_rate": case.tax_rate,
                        "commission_rate": case.commission_rate,
                        "profile": profile,
                        "rule": code.value,
                        "score": float(row["score"]),
                        "rank": int(row["rank"]),
                        "mdd_breach": bool(row["mdd_breach"]),
                        "winner": winner,
                        "winner_changed": winner_changed,
                        "order_changed": order_changed,
                    }
                )

    return CostTaxResult(
        metrics=pd.DataFrame(metric_rows),
        ranking=pd.DataFrame(ranking_rows),
        evaluations=evaluations,
    )


def ahp_sensitivity(
    evaluations_by_account: Mapping[str, Mapping[str, RuleEvaluation]],
    factors: Sequence[float] = AHP_FACTORS,
    mdd_limit: float | None = _DEFAULT_PARAMS.mdd_limit,
) -> pd.DataFrame:
    """Test sensitivity of the ranking to relative perturbations of each AHP criterion weight."""
    criteria_codes = list(CRITERIA)
    rows = []
    for account, evaluations in evaluations_by_account.items():
        crit = criteria_frame(evaluations)
        for profile in PROFILES:
            base_weights = Ahp.from_profile(profile).weights
            base_ranked = Ranker(base_weights, mdd_limit).rank(crit)
            base_order = _ranking_order(base_ranked)
            base_winner = _winner(base_ranked)

            perturbations: list[tuple[str, float, np.ndarray]] = [
                ("baseline", 1.0, base_weights),
            ]
            for idx, crit_code in enumerate(criteria_codes):
                for factor in factors:
                    perturbations.append(
                        (crit_code, float(factor), perturb_weight(base_weights, idx, factor))
                    )

            for crit_label, factor, weights in perturbations:
                ranked = Ranker(weights, mdd_limit).rank(crit)
                winner = _winner(ranked)
                order_changed = _ranking_order(ranked) != base_order
                winner_changed = winner != base_winner
                for code in Rule:
                    row = ranked.loc[code.value]
                    rows.append(
                        {
                            "account": account,
                            "profile": profile,
                            "criterion": crit_label,
                            "factor": factor,
                            "w_K1": float(weights[0]),
                            "w_K2": float(weights[1]),
                            "w_K3": float(weights[2]),
                            "w_K4": float(weights[3]),
                            "rule": code.value,
                            "score": float(row["score"]),
                            "rank": int(row["rank"]),
                            "winner": winner,
                            "winner_changed": winner_changed,
                            "order_changed": order_changed,
                        }
                    )
    return pd.DataFrame(rows)


def seed_sensitivity(
    returns: pd.DataFrame,
    params: Params = _DEFAULT_PARAMS,
    seeds: Sequence[int] = CALIBRATION_SEEDS,
    n_paths: int = _DEFAULT_MC.n,
    block: int = _DEFAULT_MC.block,
    executor: Executor | None = None,
    baseline_evaluations: Mapping[str, RuleEvaluation] | None = None,
    evaluations_by_seed: Mapping[int, Mapping[str, RuleEvaluation]] | None = None,
) -> pd.DataFrame:
    """Compare criteria K1-K4 and profile rankings across independent Monte Carlo seeds.

    Evaluations already computed for a seed can be passed in ``evaluations_by_seed`` (or, for
    the default seed only, in ``baseline_evaluations``); the remaining seeds are simulated.
    """
    if not seeds:
        raise ValueError("seeds must not be empty")

    default_seed = MonteCarlo().seed
    known: dict[int, Mapping[str, RuleEvaluation]] = dict(evaluations_by_seed or {})
    if baseline_evaluations is not None:
        known.setdefault(default_seed, baseline_evaluations)
    evals_by_seed: dict[int, dict[str, RuleEvaluation]] = {}
    pending: list[tuple[int, Rule, MonteCarlo]] = []
    for seed in seeds:
        seed_int = int(seed)
        if seed_int in known:
            evals_by_seed[seed_int] = dict(known[seed_int])
        else:
            evals_by_seed[seed_int] = {}
            mc = MonteCarlo(n=n_paths, block=block, months=params.months, seed=seed_int)
            for code in Rule:
                pending.append((seed_int, code, mc))

    if executor is None:
        for seed_int, code, mc in pending:
            evals_by_seed[seed_int][code.value] = evaluate_rule(returns, params, code, mc)
    else:
        futures = {
            (seed_int, code.value): executor.submit(evaluate_rule, returns, params, code, mc)
            for seed_int, code, mc in pending
        }
        for (seed_int, code_str), future in futures.items():
            evals_by_seed[seed_int][code_str] = future.result()

    ref_seed = int(seeds[0])
    ref_crit = criteria_frame(evals_by_seed[ref_seed])
    ref_orders: dict[str, tuple[tuple[str, int], ...]] = {}
    ref_winners: dict[str, str] = {}
    for profile in PROFILES:
        ref_ranked = Ranker(Ahp.from_profile(profile).weights, params.mdd_limit).rank(ref_crit)
        ref_orders[profile] = _ranking_order(ref_ranked)
        ref_winners[profile] = _winner(ref_ranked)

    rows = []
    for seed in seeds:
        seed_int = int(seed)
        crit = criteria_frame(evals_by_seed[seed_int])
        for profile in PROFILES:
            ranked = Ranker(Ahp.from_profile(profile).weights, params.mdd_limit).rank(crit)
            winner = _winner(ranked)
            order_changed = _ranking_order(ranked) != ref_orders[profile]
            winner_changed = winner != ref_winners[profile]
            for code in Rule:
                row = ranked.loc[code.value]
                c_row = crit.loc[code.value]
                rows.append(
                    {
                        "seed": seed_int,
                        "profile": profile,
                        "rule": code.value,
                        "k1_p50": float(c_row["K1"]),
                        "k2_p50": float(c_row["K2"]),
                        "k3_mean": float(c_row["K3"]),
                        "k4_mean": float(c_row["K4"]),
                        "score": float(row["score"]),
                        "rank": int(row["rank"]),
                        "winner": winner,
                        "winner_changed": winner_changed,
                        "order_changed": order_changed,
                    }
                )
    return pd.DataFrame(rows)


def k4_sensitivity(
    evaluations_by_account: Mapping[str, Mapping[str, RuleEvaluation]],
    modes: Sequence[str] = K4_MODES,
    mdd_limit: float | None = _DEFAULT_PARAMS.mdd_limit,
) -> pd.DataFrame:
    """Compare rankings and criterion score contributions across alternative K4 definitions."""
    if not modes:
        raise ValueError("modes must not be empty")
    ref_mode = modes[0]
    rows = []
    for account, evaluations in evaluations_by_account.items():
        ref_crit = criteria_frame(evaluations, ref_mode)
        for profile in PROFILES:
            weights = Ahp.from_profile(profile).weights
            ranker = Ranker(weights, mdd_limit)
            ref_ranked = ranker.rank(ref_crit)
            ref_order = _ranking_order(ref_ranked)
            ref_winner = _winner(ref_ranked)

            for mode in modes:
                crit = criteria_frame(evaluations, mode)
                normalized = ranker.normalize(crit)
                ranked = ranker.rank(crit)
                winner = _winner(ranked)
                order_changed = _ranking_order(ranked) != ref_order
                winner_changed = winner != ref_winner
                for code in Rule:
                    row = ranked.loc[code.value]
                    norm_row = normalized.loc[code.value]
                    rows.append(
                        {
                            "account": account,
                            "profile": profile,
                            "k4_mode": mode,
                            "rule": code.value,
                            "k4_value": float(crit.at[code.value, "K4"]),
                            "contrib_K1": float(norm_row["K1"] * weights[0]),
                            "contrib_K2": float(norm_row["K2"] * weights[1]),
                            "contrib_K3": float(norm_row["K3"] * weights[2]),
                            "contrib_K4": float(norm_row["K4"] * weights[3]),
                            "score": float(row["score"]),
                            "rank": int(row["rank"]),
                            "winner": winner,
                            "winner_changed": winner_changed,
                            "order_changed": order_changed,
                        }
                    )
    return pd.DataFrame(rows)
