from conftest import FakePrices, FakeRates

from swd import load_returns
from swd.marketdata import PRICES_FILE, RETURNS_FILE, MarketData, cli


def test_main_writes_both_files(tmp_path, monkeypatch, capsys, daily_prices, daily_rates):
    monkeypatch.setattr(cli, "YahooPrices", lambda: FakePrices(daily_prices))
    monkeypatch.setattr(cli, "NbpRates", lambda: FakeRates(daily_rates))
    cli.main(["--end", "2020-12-31", "--out-dir", str(tmp_path)])

    returns = load_returns(tmp_path / RETURNS_FILE)
    assert len(returns) == 9  # month ends 2020-03 to 2020-12, the first has no return
    assert returns.index[0].strftime("%Y-%m") == "2020-04"
    assert len(MarketData.load(tmp_path).prices) == 10
    assert (tmp_path / PRICES_FILE).exists()
    assert "9 monthly returns from 2020-04 to 2020-12" in capsys.readouterr().out
