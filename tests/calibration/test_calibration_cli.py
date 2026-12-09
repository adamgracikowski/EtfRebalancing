import pandas as pd

from swd import PROFILES, Rule, synthetic_returns
from swd.calibration import (
    CALIBRATION_DELTAS,
    COST_TAX_CASES,
    DELTA_GRID,
    K4_MODES,
    cli,
)

SEEDS = (42, 7)


def test_cli_main_writes_per_seed_tables_counts_and_figures(tmp_path, capsys):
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
            "--seeds",
            *[str(seed) for seed in SEEDS],
            "--workers",
            "1",
        ]
    )
    n = len(SEEDS)

    delta_metrics = pd.read_csv(out_dir / "delta_metrics.csv")
    assert list(delta_metrics.columns[:1]) == ["seed"]
    assert sorted(delta_metrics["seed"].unique()) == sorted(SEEDS)
    assert len(delta_metrics) == n * 2 * (3 + len(DELTA_GRID))
    delta_ranking = pd.read_csv(out_dir / "delta_ranking.csv")
    assert len(delta_ranking) == n * 2 * len(CALIBRATION_DELTAS) * len(PROFILES) * len(Rule)

    ct_metrics = pd.read_csv(out_dir / "costs_tax_metrics.csv")
    assert len(ct_metrics) == n * len(COST_TAX_CASES) * len(Rule)
    ct_ranking = pd.read_csv(out_dir / "costs_tax_ranking.csv")
    assert len(ct_ranking) == n * len(COST_TAX_CASES) * len(PROFILES) * len(Rule)

    ahp_df = pd.read_csv(out_dir / "ahp_weights.csv")
    assert len(ahp_df) == n * 2 * len(PROFILES) * 9 * len(Rule)

    seeds_df = pd.read_csv(out_dir / "seeds.csv")
    assert len(seeds_df) == n * len(PROFILES) * len(Rule)
    # seeds.csv reuses the regular-account evaluations of the per-seed runs.
    regular = ct_ranking[ct_ranking["case"] == "regular_commission"]
    merged = seeds_df.merge(regular, on=["seed", "profile", "rule"], suffixes=("", "_ct"))
    assert (merged["score"] - merged["score_ct"]).abs().max() < 1e-9

    k4_df = pd.read_csv(out_dir / "k4_definitions.csv")
    assert len(k4_df) == n * 2 * len(PROFILES) * len(K4_MODES) * len(Rule)

    vs_a1 = pd.read_csv(out_dir / "robustness_delta_vs_a1.csv")
    assert len(vs_a1) == 2 * len(CALIBRATION_DELTAS) * len(PROFILES)
    assert (vs_a1["seeds"] == n).all()
    assert vs_a1["ahead"].between(0, n).all()

    for name, groups in (
        ("robustness_delta_winners", 2 * len(CALIBRATION_DELTAS) * len(PROFILES)),
        ("robustness_costs_tax_winners", len(COST_TAX_CASES) * len(PROFILES)),
        ("robustness_k4_winners", 2 * len(K4_MODES) * len(PROFILES)),
    ):
        table = pd.read_csv(out_dir / f"{name}.csv")
        assert len(table) == groups * len(Rule)
        group_cols = [c for c in table.columns if c not in ("rule", "wins", "seeds")]
        # Ties may give two winners, but every seed has at least one.
        assert (table.groupby(group_cols)["wins"].sum() >= n).all()

    changes = pd.read_csv(out_dir / "robustness_ahp_changes.csv")
    assert len(changes) == n * 2 * len(PROFILES)
    assert (changes["perturbations"] == 8).all()

    for stem in (
        "delta_calibration",
        "costs_tax_sensitivity",
        "ahp_sensitivity",
        "k4_sensitivity",
    ):
        assert (out_dir / f"{stem}.png").exists()
        assert (out_dir / f"{stem}.pdf").exists()

    assert "wrote calibration outputs" in capsys.readouterr().out
