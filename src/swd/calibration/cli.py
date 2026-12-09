"""Command ``swd-calibrate``: threshold calibration and ranking sensitivity as CSV and figures.

Every analysis runs on each Monte Carlo seed of ``CALIBRATION_SEEDS``. The per-seed tables
have a leading ``seed`` column, the ``robustness_*.csv`` tables count in how many seeds a
result holds, and the figures show means across seeds.
"""

import argparse
from contextlib import nullcontext
from pathlib import Path

from swd.calibration.delta import DeltaCalibrationResult
from swd.calibration.plots import (
    ahp_figure,
    costs_tax_figure,
    delta_figure,
    k4_figure,
    save_figure,
)
from swd.calibration.robustness import (
    ahead_counts,
    ahp_winner_changes,
    run_seeds,
    seed_mean,
    stack,
    winner_counts,
)
from swd.calibration.sensitivity import CALIBRATION_SEEDS, CostTaxResult, seed_sensitivity
from swd.data import DEFAULT_RETURNS_PATH, load_returns
from swd.model import Params, Rule
from swd.montecarlo import MonteCarlo
from swd.pipeline import process_pool

DEFAULT_OUT_DIR = Path("data/results/calibration")
"""Default directory of the calibration and sensitivity outputs."""

FLOAT_FORMAT = "%.10g"
"""Format of floats in the CSV outputs."""


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="swd-calibrate",
        description=(
            "Calibrate the A2 threshold delta (3, 5 and 10 pp on an extended grid) and run"
            " sensitivity analyses of the A0-A3 ranking (taxes, commissions, +/-10% AHP weights"
            " and alternative K4 definitions), each repeated for several Monte Carlo seeds."
        ),
    )
    parser.add_argument(
        "--data-dir",
        type=Path,
        default=DEFAULT_RETURNS_PATH.parent,
        help="directory with returns.csv (default: %(default)s)",
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=DEFAULT_OUT_DIR,
        help="output directory (default: %(default)s)",
    )
    parser.add_argument(
        "--paths",
        type=int,
        default=MonteCarlo().n,
        help="number of Monte Carlo paths per configuration and seed (default: %(default)s)",
    )
    parser.add_argument(
        "--seeds",
        type=int,
        nargs="+",
        default=list(CALIBRATION_SEEDS),
        help="Monte Carlo seeds (default: %(default)s)",
    )
    parser.add_argument(
        "--workers",
        type=int,
        default=None,
        help="number of worker processes (1 runs sequentially in-process; default: auto)",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> None:
    """Run calibration and sensitivity experiments and write CSVs and figures to ``--out-dir``."""
    args = parse_args(argv)
    if args.workers is not None and args.workers < 1:
        raise ValueError("--workers must be at least 1")

    params = Params()
    returns = load_returns(args.data_dir / DEFAULT_RETURNS_PATH.name)
    out_dir = args.out_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    block = MonteCarlo().block

    pool_cm = nullcontext(None) if args.workers == 1 else process_pool(args.workers)
    with pool_cm as executor:
        runs = run_seeds(
            returns, params, seeds=args.seeds, n_paths=args.paths, block=block, executor=executor
        )
    seeds_table = seed_sensitivity(
        returns,
        params,
        seeds=args.seeds,
        n_paths=args.paths,
        block=block,
        evaluations_by_seed={
            run.seed: run.cost_tax.evaluations["regular_commission"] for run in runs
        },
    )

    tables = {
        "delta_metrics": stack(runs, "delta.metrics"),
        "delta_ranking": stack(runs, "delta.ranking"),
        "costs_tax_metrics": stack(runs, "cost_tax.metrics"),
        "costs_tax_ranking": stack(runs, "cost_tax.ranking"),
        "ahp_weights": stack(runs, "ahp"),
        "k4_definitions": stack(runs, "k4"),
        "seeds": seeds_table,
    }
    delta_ranking = tables["delta_ranking"]
    tables["robustness_delta_vs_a1"] = ahead_counts(
        delta_ranking, ["account", "delta", "profile"], Rule.A2.value, Rule.A1.value
    )
    tables["robustness_delta_winners"] = winner_counts(
        delta_ranking, ["account", "delta", "profile"]
    )
    tables["robustness_costs_tax_winners"] = winner_counts(
        tables["costs_tax_ranking"], ["case", "profile"]
    )
    tables["robustness_k4_winners"] = winner_counts(
        tables["k4_definitions"], ["account", "k4_mode", "profile"]
    )
    tables["robustness_ahp_changes"] = ahp_winner_changes(tables["ahp_weights"])

    for name, table in tables.items():
        table.to_csv(out_dir / f"{name}.csv", index=False, float_format=FLOAT_FORMAT)

    mean_delta = DeltaCalibrationResult(
        metrics=seed_mean(tables["delta_metrics"], ["account", "rule", "delta", "is_candidate"]),
        ranking=seed_mean(delta_ranking, ["account", "delta", "profile", "rule"]),
    )
    mean_cost_tax = CostTaxResult(
        metrics=seed_mean(tables["costs_tax_metrics"], ["case", "account", "rule"]),
        ranking=seed_mean(tables["costs_tax_ranking"], ["case", "account", "profile", "rule"]),
        evaluations={},
    )
    mean_ahp = seed_mean(
        tables["ahp_weights"], ["account", "profile", "criterion", "factor", "rule"]
    )
    mean_k4 = seed_mean(tables["k4_definitions"], ["account", "profile", "k4_mode", "rule"])

    save_figure(delta_figure(mean_delta), out_dir / "delta_calibration")
    save_figure(costs_tax_figure(mean_cost_tax), out_dir / "costs_tax_sensitivity")
    save_figure(ahp_figure(mean_ahp), out_dir / "ahp_sensitivity")
    save_figure(k4_figure(mean_k4), out_dir / "k4_sensitivity")

    print(f"wrote calibration outputs for seeds {args.seeds} to {out_dir.as_posix()}")
