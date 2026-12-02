import pandas as pd
import pytest

from swd import ASSETS, load_returns
from swd.marketdata import PRICES_FILE, RATE_COLUMN, RETURNS_FILE, MarketData


def make_prices(rows: list[list[float]], start: str = "2020-01-31") -> pd.DataFrame:
    index = pd.date_range(start, periods=len(rows), freq="ME", name="date")
    return pd.DataFrame(rows, index=index, columns=[*ASSETS, RATE_COLUMN])


def test_returns_combine_price_and_exchange_rate():
    data = MarketData(make_prices([[100.0, 50.0, 20.0, 4.0], [110.0, 50.0, 20.0, 3.8]]))
    returns = data.returns()
    assert len(returns) == 1
    assert returns.index[0] == pd.Timestamp("2020-02-29")
    assert returns["stocks"].iloc[0] == pytest.approx(1.1 * 0.95 - 1)  # 0.045
    assert returns["bonds"].iloc[0] == pytest.approx(-0.05)


def test_save_writes_files_readable_by_load_returns(tmp_path):
    data = MarketData(make_prices([[100.0, 50.0, 20.0, 4.0], [110.0, 51.0, 19.0, 3.8]] * 2))
    prices_path, returns_path = data.save(tmp_path / "out")
    assert prices_path.name == PRICES_FILE
    assert returns_path.name == RETURNS_FILE
    loaded = load_returns(returns_path)
    assert list(loaded.columns) == list(ASSETS)
    assert loaded.index.is_month_end.all()
    pd.testing.assert_frame_equal(loaded, data.returns(), check_freq=False)
    reloaded = MarketData.load(tmp_path / "out")
    pd.testing.assert_frame_equal(reloaded.prices, data.prices, check_freq=False)


@pytest.mark.parametrize(
    "prices",
    [
        make_prices([[1.0, 1.0, 1.0, 4.0]]),  # one month only
        make_prices([[1.0, 1.0, 1.0, 4.0], [1.0, None, 1.0, 4.0]]),  # missing value
        make_prices([[1.0, 1.0, 1.0, 4.0], [1.0, 1.0, 1.0, 4.0]]).drop(columns=RATE_COLUMN),
        make_prices([[1.0, 1.0, 1.0, 4.0]] * 3).drop(index=pd.Timestamp("2020-02-29")),
    ],
    ids=["one-month", "missing-value", "no-rate", "month-gap"],
)
def test_market_data_rejects_invalid_prices(prices):
    with pytest.raises(ValueError):
        MarketData(prices)
