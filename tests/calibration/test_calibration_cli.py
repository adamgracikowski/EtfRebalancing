import pandas as pd

from swd import PROFILES, Rule, synthetic_returns
from swd.calibration import (
    CALIBRATION_DELTAS,
    CALIBRATION_SEEDS,
    COST_TAX_CASES,
    DELTA_GRID,
    K4_MODES,
    cli,
)


def test_cli_main_writes_all_csvs_and_figures(tmp_path, capsys):
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    synthetic_returns(months=264, start="2004-12-31").to_csv(data_dir / "returns.csv")
    out_dir = tmp_path / "out"

    cli.main(
        [
            "--data-dir",
            str(data_dir),
            "--out-dir",
            str(out_dir),
            "--paths",
            "2",
            "--workers",
            "1",
        ]
    )

    delta_metrics = pd.read_csv(out_dir / "delta_metrics.csv")
    assert len(delta_metrics) == 2 * (3 + len(DELTA_GRID))
    delta_ranking = pd.read_csv(out_dir / "delta_ranking.csv")
    assert len(delta_ranking) == 2 * len(CALIBRATION_DELTAS) * len(PROFILES) * len(Rule)

    ct_metrics = pd.read_csv(out_dir / "costs_tax_metrics.csv")
    assert len(ct_metrics) == len(COST_TAX_CASES) * len(Rule)
    ct_ranking = pd.read_csv(out_dir / "costs_tax_ranking.csv")
    assert len(ct_ranking) == len(COST_TAX_CASES) * len(PROFILES) * len(Rule)

    ahp_df = pd.read_csv(out_dir / "ahp_weights.csv")
    assert len(ahp_df) == 2 * len(PROFILES) * 9 * len(Rule)

    seeds_df = pd.read_csv(out_dir / "seeds.csv")
    assert len(seeds_df) == len(CALIBRATION_SEEDS) * len(PROFILES) * len(Rule)

    k4_df = pd.read_csv(out_dir / "k4_definitions.csv")
    assert len(k4_df) == 2 * len(PROFILES) * len(K4_MODES) * len(Rule)

    for stem in (
        "delta_calibration",
        "costs_tax_sensitivity",
        "ahp_sensitivity",
        "k4_sensitivity",
    ):
        assert (out_dir / f"{stem}.png").exists()
        assert (out_dir / f"{stem}.pdf").exists()

    assert "wrote calibration outputs" in capsys.readouterr().out
