"""Conversion of daily series to month-end values."""

from datetime import date, timedelta

import numpy as np
import pandas as pd

MAX_RATE_AGE_DAYS = 10
"""Oldest exchange rate (in days before a month end) still accepted as that month's rate."""


def to_month_end(daily: pd.DataFrame) -> pd.DataFrame:
    """Last available value of every calendar month in each column.

    Returns a DataFrame indexed by month-end dates (index name ``date``) covering every month
    from the first to the last day of ``daily``. A month without any value in a column (for
    example before a fund's first quote) is NaN in that column.
    """
    monthly = daily.resample("ME").last()
    monthly.index.name = "date"
    return monthly


def rate_at_month_end(
    daily: pd.Series, months: pd.DatetimeIndex, max_age_days: int = MAX_RATE_AGE_DAYS
) -> pd.Series:
    """Exchange rate in force at each month end: the last rate published on or before it.

    Returns a Series indexed by ``months`` (index name ``date``). A month end with no earlier
    rate, or whose latest rate is more than ``max_age_days`` days old, is NaN.
    """
    rates = daily.dropna().sort_index()
    positions = rates.index.searchsorted(months, side="right") - 1
    values = np.full(len(months), np.nan)
    found = positions >= 0
    published = rates.index[positions[found]]
    fresh = (months[found] - published) <= pd.Timedelta(days=max_age_days)
    values[np.flatnonzero(found)[fresh]] = rates.to_numpy()[positions[found]][fresh]
    return pd.Series(values, index=pd.DatetimeIndex(months, name="date"), name=daily.name)


def last_complete_month_end(today: date) -> date:
    """Last day of the most recent month that ended before ``today``.

    The current month never counts as complete, even on its last day, because the closing
    prices of that day may not be published yet.
    """
    return today.replace(day=1) - timedelta(days=1)
