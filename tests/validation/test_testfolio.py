import json

import pandas as pd
import pytest

from swd import ASSETS
from swd.validation import SINGLE_ASSET_RUNS, TestfolioExport


@pytest.fixture
def export_dir(tmp_path):
    dates = ["2005-03-31", "2005-04-28", "2005-04-29", "2005-05-31"]
    history = pd.DataFrame(
        {
            "date": dates,
            "single_ioo": [100.0, 105.0, 110.0, 121.0],
            "single_agg": [100.0, 100.0, 100.0, 90.0],
            "single_gld": [100.0, 99.0, 98.0, 98.0],
            "a1": [100.0, 103.0, 106.0, 110.0],
        }
    )
    history.to_csv(tmp_path / "history.csv", index=False)
    events = {"a1": {"rebalancing_dates": ["2005-04-29"], "cashflow_dates": ["2005-04-29"]}}
    (tmp_path / "events.json").write_text(json.dumps(events), encoding="utf-8")
    return tmp_path


def test_month_end_takes_last_trading_day_under_calendar_month_end(export_dir):
    monthly = TestfolioExport.load(export_dir).month_end()
    assert [f"{d:%Y-%m-%d}" for d in monthly.index] == ["2005-03-31", "2005-04-30", "2005-05-31"]
    assert monthly["single_ioo"].tolist() == [100.0, 110.0, 121.0]


def test_asset_returns_follow_the_single_asset_runs(export_dir):
    export = TestfolioExport.load(export_dir)
    monthly = export.asset_returns()
    assert list(monthly.columns) == list(ASSETS)
    assert list(SINGLE_ASSET_RUNS) == list(ASSETS)
    assert monthly.loc["2005-05-31"].tolist() == pytest.approx([0.1, -0.1, 0.0])
    assert monthly.loc["2005-04-30", "stocks"] == pytest.approx(0.1)
    daily = export.asset_returns(daily=True)
    assert len(daily) == 3
    assert daily.loc["2005-04-28", "stocks"] == pytest.approx(0.05)


def test_event_dates_are_timestamps_and_missing_runs_have_none(export_dir):
    export = TestfolioExport.load(export_dir)
    assert export.rebalancing_dates("a1") == [pd.Timestamp("2005-04-29")]
    assert export.cashflow_dates("a1") == [pd.Timestamp("2005-04-29")]
    assert export.rebalancing_dates("a0") == []
