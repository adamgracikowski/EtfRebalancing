from datetime import date, timedelta
from itertools import pairwise

import pandas as pd
import pytest
import requests

from swd.marketdata.nbp import NBP_MAX_DAYS, NbpRates, date_windows


@pytest.mark.parametrize(
    ("start", "end"),
    [
        (date(2004, 11, 1), date(2026, 11, 30)),
        (date(2020, 1, 1), date(2020, 1, 1)),
        (date(2020, 1, 1), date(2020, 4, 2)),  # exactly 93 days
        (date(2020, 1, 1), date(2020, 4, 3)),  # 94 days
    ],
)
def test_date_windows_cover_range_without_gaps(start, end):
    windows = date_windows(start, end)
    assert windows[0][0] == start
    assert windows[-1][1] == end
    for first, last in windows:
        assert first <= last
        assert (last - first).days + 1 <= NBP_MAX_DAYS
    for (_, last), (first, _) in pairwise(windows):
        assert first == last + timedelta(days=1)


def test_date_windows_count():
    assert len(date_windows(date(2020, 1, 1), date(2020, 4, 2))) == 1
    assert len(date_windows(date(2020, 1, 1), date(2020, 4, 3))) == 2


def test_date_windows_reject_reversed_range():
    with pytest.raises(ValueError):
        date_windows(date(2020, 2, 1), date(2020, 1, 1))


class FakeResponse:
    def __init__(self, status_code: int, rates: list[dict] | None = None) -> None:
        self.status_code = status_code
        self._rates = rates or []

    def json(self) -> dict:
        return {"table": "A", "code": "USD", "rates": self._rates}

    def raise_for_status(self) -> None:
        if self.status_code >= 400:
            raise requests.HTTPError(f"HTTP {self.status_code}")


class FakeSession:
    """Answers each request with the next response from a list and records the URLs."""

    def __init__(self, responses: list[FakeResponse]) -> None:
        self.responses = list(responses)
        self.urls: list[str] = []

    def get(self, url: str, **kwargs) -> FakeResponse:
        self.urls.append(url)
        return self.responses.pop(0)


def rate(day: str, mid: float) -> dict:
    return {"no": "1/A/NBP/2020", "effectiveDate": day, "mid": mid}


def test_nbp_rates_join_windows_and_skip_empty_ones():
    session = FakeSession(
        [
            FakeResponse(200, [rate("2020-01-02", 3.79), rate("2020-01-03", 3.80)]),
            FakeResponse(404),
            FakeResponse(200, [rate("2020-07-01", 3.95)]),
        ]
    )
    series = NbpRates(session=session).daily_rate("USD", date(2020, 1, 1), date(2020, 7, 31))
    assert len(session.urls) == 3
    assert session.urls[0].endswith("/a/usd/2020-01-01/2020-04-02/")
    assert list(series.index) == list(pd.to_datetime(["2020-01-02", "2020-01-03", "2020-07-01"]))
    assert series.tolist() == [3.79, 3.80, 3.95]


def test_nbp_rates_raise_on_http_error():
    session = FakeSession([FakeResponse(500)])
    with pytest.raises(requests.HTTPError):
        NbpRates(session=session).daily_rate("USD", date(2020, 1, 1), date(2020, 1, 31))


def test_nbp_rates_raise_without_any_rate():
    session = FakeSession([FakeResponse(404)])
    with pytest.raises(ValueError):
        NbpRates(session=session).daily_rate("USD", date(2020, 1, 1), date(2020, 1, 31))
