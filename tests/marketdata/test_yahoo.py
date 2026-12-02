from datetime import date

import pandas as pd
import pytest

from swd.marketdata import yahoo
from swd.marketdata.yahoo import YahooPrices


def download_result(columns: dict[str, list[float]]) -> pd.DataFrame:
    """Frame shaped like ``yf.download(..., multi_level_index=True)``."""
    index = pd.DatetimeIndex(pd.to_datetime(["2020-01-02", "2020-01-03"]), name="Date")
    frame = pd.DataFrame(columns, index=index)
    frame.columns = pd.MultiIndex.from_product(
        [["Close"], frame.columns], names=["Price", "Ticker"]
    )
    return frame


def test_daily_close_requests_inclusive_end_and_keeps_ticker_order(monkeypatch):
    calls = {}

    def fake_download(tickers, **kwargs):
        calls.update(kwargs, tickers=tickers)
        return download_result({"AGG": [50.0, 50.5], "IOO": [10.0, 10.1]})

    monkeypatch.setattr(yahoo.yf, "download", fake_download)
    close = YahooPrices().daily_close(["IOO", "AGG"], date(2020, 1, 1), date(2020, 1, 3))
    assert calls["end"] == "2020-01-04"
    assert calls["auto_adjust"] is True
    assert list(close.columns) == ["IOO", "AGG"]
    assert close.index.name == "date"
    assert close["IOO"].tolist() == [10.0, 10.1]


def test_daily_close_rejects_missing_ticker(monkeypatch):
    result = download_result({"IOO": [10.0, 10.1], "GLD": [float("nan")] * 2})
    monkeypatch.setattr(yahoo.yf, "download", lambda tickers, **kwargs: result)
    with pytest.raises(ValueError, match="GLD"):
        YahooPrices().daily_close(["IOO", "GLD"], date(2020, 1, 1), date(2020, 1, 3))
