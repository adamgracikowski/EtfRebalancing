from datetime import date

import pandas as pd
import pytest

from swd.marketdata.monthly import last_complete_month_end, rate_at_month_end, to_month_end


def test_to_month_end_takes_last_trading_day():
    # 2020-05-31 is a Sunday, the last trading day of May is Friday 2020-05-29.
    days = pd.to_datetime(["2020-04-29", "2020-04-30", "2020-05-28", "2020-05-29"])
    daily = pd.DataFrame({"A": [1.0, 2.0, 3.0, 4.0]}, index=days)
    monthly = to_month_end(daily)
    assert list(monthly.index) == list(pd.to_datetime(["2020-04-30", "2020-05-31"]))
    assert monthly.index.name == "date"
    assert monthly["A"].tolist() == [2.0, 4.0]


def test_to_month_end_marks_months_without_quotes():
    days = pd.to_datetime(["2020-01-31", "2020-02-28", "2020-03-31"])
    daily = pd.DataFrame({"A": [1.0, 2.0, 3.0], "B": [None, None, 5.0]}, index=days)
    monthly = to_month_end(daily)
    assert monthly["B"].isna().tolist() == [True, True, False]


def test_rate_at_month_end_uses_last_published_rate():
    daily = pd.Series(
        [3.9, 4.0, 4.1], index=pd.to_datetime(["2020-05-28", "2020-05-29", "2020-06-01"])
    )
    months = pd.DatetimeIndex(pd.to_datetime(["2020-05-31"]))
    assert rate_at_month_end(daily, months).tolist() == [4.0]


def test_rate_at_month_end_rejects_missing_and_stale_rates():
    daily = pd.Series([3.9], index=pd.to_datetime(["2020-02-10"]))
    months = pd.DatetimeIndex(pd.to_datetime(["2020-01-31", "2020-02-29"]))
    result = rate_at_month_end(daily, months, max_age_days=10)
    assert result.isna().all()


@pytest.mark.parametrize(
    ("today", "expected"),
    [
        (date(2026, 12, 2), date(2026, 11, 30)),
        (date(2026, 11, 30), date(2026, 10, 31)),
        (date(2026, 1, 1), date(2025, 12, 31)),
        (date(2024, 3, 15), date(2024, 2, 29)),
    ],
)
def test_last_complete_month_end(today, expected):
    assert last_complete_month_end(today) == expected
