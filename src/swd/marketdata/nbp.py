"""Daily average exchange rates of the National Bank of Poland (NBP)."""

from datetime import date, timedelta
from typing import Any, Protocol

import pandas as pd
import requests

NBP_URL = "https://api.nbp.pl/api/exchangerates/rates/a/{currency}/{start}/{end}/"
"""NBP Web API endpoint of table A (average rates) for one currency and a date range."""

NBP_MAX_DAYS = 93
"""Longest date range (in days, both ends inclusive) the NBP API accepts in one request."""


class HttpSession(Protocol):
    """The part of ``requests.Session`` used by ``NbpRates``, replaceable in tests."""

    def get(self, url: str, **kwargs: Any) -> requests.Response: ...


def date_windows(start: date, end: date, max_days: int = NBP_MAX_DAYS) -> list[tuple[date, date]]:
    """Split the range from ``start`` to ``end`` (inclusive) into consecutive windows.

    Each window is a ``(first, last)`` pair of at most ``max_days`` days counting both ends.
    Windows do not overlap and leave no gaps. Raises ``ValueError`` when ``end < start``.
    """
    if end < start:
        raise ValueError(f"end {end} is before start {start}")
    windows = []
    first = start
    while first <= end:
        last = min(first + timedelta(days=max_days - 1), end)
        windows.append((first, last))
        first = last + timedelta(days=1)
    return windows


class NbpRates:
    """``RateSource`` backed by the NBP Web API, table A (average rate, ``mid``).

    NBP publishes table A once per business day around noon Polish time. The range is
    requested in windows of ``NBP_MAX_DAYS`` days. A window without any table (HTTP 404) is
    skipped, other HTTP errors raise ``requests.HTTPError``.
    """

    def __init__(self, timeout: float = 30.0, session: HttpSession | None = None) -> None:
        self.timeout = timeout
        self.session: HttpSession = session if session is not None else requests.Session()

    def daily_rate(self, currency: str, start: date, end: date) -> pd.Series:
        """PLN per one unit of ``currency`` in the format of ``RateSource.daily_rate``."""
        rates: dict[str, float] = {}
        for first, last in date_windows(start, end):
            url = NBP_URL.format(currency=currency.lower(), start=first, end=last)
            response = self.session.get(url, params={"format": "json"}, timeout=self.timeout)
            if response.status_code == 404:
                continue
            response.raise_for_status()
            for item in response.json()["rates"]:
                rates[item["effectiveDate"]] = float(item["mid"])
        if not rates:
            raise ValueError(f"NBP returned no {currency} rates from {start} to {end}")
        series = pd.Series(rates, dtype=float, name=currency.lower())
        series.index = pd.to_datetime(series.index)
        series.index.name = "date"
        return series.sort_index()
