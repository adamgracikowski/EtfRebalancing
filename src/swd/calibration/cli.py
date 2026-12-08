"""Command ``swd-calibrate``: threshold calibration and ranking sensitivity as CSV and figures."""

import argparse
from contextlib import nullcontext
from pathlib import Path

from swd.calibration.delta import calibrate_delta
from swd.calibration.plots import (
    ahp_figure,
    costs_tax_figure,
    delta_figure,
    k4_figure,
    save_figure,
)
from swd.calibration.sensitivity import (
    ahp_sensitivity,
    costs_tax_sensitivity,
    k4_sensitivity,
    seed_sensitivity,
)
from swd.data import DEFAULT_RETURNS_PATH, load_returns
from swd.model import Params
from swd.montecarlo import MonteCarlo
from swd.pipeline import process_pool

DEFAULT_OUT_DIR = Path("wyniki/calibration")
"""Default directory of the calibration and sensitivity outputs."""

FLOAT_FORMAT = "%.10g"
"""Format of floats in the CSV outputs."""


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="swd-calibrate",
        description=(
            "Calibrate the A2 threshold delta (3, 5 and 10 pp on an extended grid) and run"
            " sensitivity analyses of the A0-A3 ranking (taxes, commissions, +/-10% AHP weights,"
            " Monte Carlo seeds and alternative K4 definitions)."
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
        help="number of Monte Carlo paths per configuration (default: %(default)s)",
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
    montecarlo = MonteCarlo(n=args.paths, months=params.months)

    pool_cm = nullcontext(None) if args.workers == 1 else process_pool(args.workers)
    with pool_cm as executor:
        cost_tax = costs_tax_sensitivity(returns, params, montecarlo=montecarlo, executor=executor)
        by_account = {
            "regular": cost_tax.evaluations["regular_commission"],
            "ike": cost_tax.evaluations["ike_commission"],
        }
        delta_result = calibrate_delta(
            returns,
            params,
            montecarlo=montecarlo,
            executor=executor,
            baseline_by_account=by_account,
        )
        seeds_table = seed_sensitivity(
            returns,
            params,
            n_paths=args.paths,
            block=montecarlo.block,
            executor=executor,
            baseline_evaluations=by_account["regular"],
        )

    ahp_table = ahp_sensitivity(by_account, mdd_limit=params.mdd_limit)
    k4_table = k4_sensitivity(by_account, mdd_limit=params.mdd_limit)

    delta_result.metrics.to_csv(
        out_dir / "delta_metrics.csv", index=False, float_format=FLOAT_FORMAT
    )
    delta_result.ranking.to_csv(
        out_dir / "delta_ranking.csv", index=False, float_format=FLOAT_FORMAT
    )
    cost_tax.metrics.to_csv(
        out_dir / "costs_tax_metrics.csv", index=False, float_format=FLOAT_FORMAT
    )
    cost_tax.ranking.to_csv(
        out_dir / "costs_tax_ranking.csv", index=False, float_format=FLOAT_FORMAT
    )
    ahp_table.to_csv(out_dir / "ahp_weights.csv", index=False, float_format=FLOAT_FORMAT)
    seeds_table.to_csv(out_dir / "seeds.csv", index=False, float_format=FLOAT_FORMAT)
    k4_table.to_csv(out_dir / "k4_definitions.csv", index=False, float_format=FLOAT_FORMAT)

    save_figure(delta_figure(delta_result), out_dir / "delta_calibration")
    save_figure(costs_tax_figure(cost_tax), out_dir / "costs_tax_sensitivity")
    save_figure(ahp_figure(ahp_table), out_dir / "ahp_sensitivity")
    save_figure(k4_figure(k4_table), out_dir / "k4_sensitivity")

    print(f"wrote calibration outputs to {out_dir.as_posix()}")
