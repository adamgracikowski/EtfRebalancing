"""Command ``swd-validate``: engine validation and historical scenarios as CSV and figures."""

import argparse
from pathlib import Path

from swd.data import DEFAULT_RETURNS_PATH, load_returns
from swd.model import Params
from swd.montecarlo import MonteCarlo
from swd.validation.invariants import InvariantAudit
from swd.validation.plots import save_figure, scenario_figure
from swd.validation.reference import reference_gaps
from swd.validation.scenarios import SCENARIOS, ScenarioRunner, scenario_summary

DEFAULT_OUT_DIR = Path("wyniki/validation")
"""Default directory of the validation outputs."""

FLOAT_FORMAT = "%.10g"
"""Format of floats in the CSV outputs."""


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="swd-validate",
        description=(
            "Validate the simulation engine (reference implementation without costs, invariants"
            " on Monte Carlo paths) and run rules A0-A3 in historical crisis scenarios with the"
            " default parameters."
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
        help="number of Monte Carlo paths of the invariant audit (default: %(default)s)",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> None:
    """Run the validation with the command line arguments ``argv`` (``sys.argv`` when None).

    Writes to the output directory: ``reference.csv`` (``reference_gaps`` on the historical
    returns), ``invariants.csv`` (``InvariantAudit`` on Monte Carlo paths with the default
    seed), ``scenarios/summary.csv`` (``scenario_summary`` of ``SCENARIOS``) and one figure
    per scenario in ``scenarios/``.
    """
    args = parse_args(argv)
    params = Params()
    returns = load_returns(args.data_dir / DEFAULT_RETURNS_PATH.name)
    out_dir = args.out_dir
    out_dir.mkdir(parents=True, exist_ok=True)

    reference_gaps(returns, params).to_csv(out_dir / "reference.csv", float_format=FLOAT_FORMAT)

    paths = MonteCarlo(n=args.paths, months=params.months).paths(returns)
    audit = InvariantAudit(params).run(paths)
    audit.to_csv(out_dir / "invariants.csv")
    print(f"invariants: {int(audit.to_numpy().sum())} violations on {len(paths)} paths")

    runner = ScenarioRunner(params)
    results = [runner.run(returns, scenario) for scenario in SCENARIOS]
    scenario_dir = out_dir / "scenarios"
    scenario_dir.mkdir(parents=True, exist_ok=True)
    scenario_summary(results).to_csv(
        scenario_dir / "summary.csv", index=False, float_format=FLOAT_FORMAT
    )
    for result in results:
        save_figure(scenario_figure(result, params), scenario_dir / result.scenario.key)
    print(f"wrote validation outputs to {out_dir.as_posix()}")
