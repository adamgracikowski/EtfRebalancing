import pandas as pd

from swd import synthetic_returns
from swd.validation import SCENARIOS, cli


def test_main_writes_all_outputs(tmp_path, capsys):
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    synthetic_returns(months=264, start="2004-12-31").to_csv(data_dir / "returns.csv")
    out_dir = tmp_path / "out"
    cli.main(["--data-dir", str(data_dir), "--out-dir", str(out_dir), "--paths", "2"])

    reference = pd.read_csv(out_dir / "reference.csv", index_col="rule")
    assert list(reference.index) == ["A0", "A1", "A2", "A3"]
    invariants = pd.read_csv(out_dir / "invariants.csv", index_col="invariant")
    assert (invariants == 0).all().all()
    summary = pd.read_csv(out_dir / "scenarios" / "summary.csv")
    assert len(summary) == 4 * len(SCENARIOS)
    for scenario in SCENARIOS:
        assert (out_dir / "scenarios" / f"{scenario.key}.png").exists()
        assert (out_dir / "scenarios" / f"{scenario.key}.pdf").exists()
    out = capsys.readouterr().out
    assert "0 violations on 2 paths" in out
    assert "calculator comparison skipped" in out
    assert not (out_dir / "calculator").exists()
