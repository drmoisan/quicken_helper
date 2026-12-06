"""Tests of the BLS price source in ``quicken_helper.grocery.bls``.

Every reply is a canned synthetic payload served by a recording fake opener;
no test opens a connection. The clock is injected.
"""

from __future__ import annotations

import json
import logging
import urllib.error
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from email.message import Message

import pytest

from quicken_helper.grocery import bls
from quicken_helper.grocery.bls import (
    CHECKED_SOURCE_NAME,
    V1_URL,
    V2_URL,
    BlsConfig,
    BlsPriceSource,
)
from quicken_helper.grocery.model import (
    BaselinePrice,
    BaselineQuery,
    BaselineSource,
    PriceCacheEntry,
)
from tests.grocery.grocery_fakes import FakeRepository

_NOW = datetime(2026, 2, 10, 12, 0, tzinfo=UTC)
_SERIES = "APU0000708111"
_SYNTHETIC_KEY = "synthetic-registration-key"
_EGGS = BaselineQuery(
    name="eggs", bls_item="708111", unit="dozen", purchase_date=date(2026, 1, 15)
)


def _payload(*points: tuple[str, str, str], status: str = "REQUEST_SUCCEEDED") -> bytes:
    """Return a synthetic BLS reply with the given (year, period, value) points."""
    # Build one data object per point, as the API returns them.
    data = [
        {"year": year, "period": period, "periodName": "synthetic", "value": value}
        for year, period, value in points
    ]
    document = {
        "status": status,
        "Results": {"series": [{"seriesID": _SERIES, "data": data}]},
    }
    return json.dumps(document).encode("utf-8")


_JANUARY = _payload(
    ("2026", "M01", "3.989"), ("2025", "M12", "4.120"), ("2025", "M13", "9.999")
)


@dataclass
class _Opener:
    """Opener that returns a canned body or raises, recording each call."""

    body: bytes = _JANUARY
    error: Exception | None = None
    urls: list[str] = field(default_factory=list[str])
    bodies: list[bytes] = field(default_factory=list[bytes])
    timeouts: list[float] = field(default_factory=list[float])

    def __call__(self, url: str, body: bytes, timeout: float) -> bytes:
        """Record the call and answer it."""
        self.urls.append(url)
        self.bodies.append(body)
        self.timeouts.append(timeout)
        if self.error is not None:
            raise self.error
        return self.body

    def sent_body(self, index: int = 0) -> dict[str, object]:
        """Return the decoded JSON body of a recorded call."""
        decoded: dict[str, object] = json.loads(self.bodies[index].decode("utf-8"))
        return decoded


def _source(
    opener: _Opener,
    repository: FakeRepository | None = None,
    *,
    config: BlsConfig | None = None,
    now: datetime = _NOW,
) -> tuple[BlsPriceSource, FakeRepository]:
    """Return a source over the fake opener, repository, and a fixed clock."""
    held = repository if repository is not None else FakeRepository()
    settings = config if config is not None else BlsConfig()
    source = BlsPriceSource(
        repository=held,
        config=lambda: settings,
        opener=opener,
        clock=lambda: now,
    )
    return source, held


def _cached(
    value: str, *, age_days: int, year: int = 2026, period: str = "M01"
) -> PriceCacheEntry:
    """Return a cache entry of the eggs series fetched ``age_days`` ago."""
    return PriceCacheEntry(
        source="bls",
        series_id=_SERIES,
        area_code="0000",
        year=year,
        period=period,
        value=Decimal(value),
        unit="dozen",
        fetched_at=_NOW - timedelta(days=age_days),
    )


def _http_error() -> urllib.error.HTTPError:
    """Return a synthetic HTTP 503 error."""
    return urllib.error.HTTPError(V1_URL, 503, "unavailable", Message(), None)


def test_v1_without_key_and_v2_with_key() -> None:
    """Without a key the v1 endpoint is called; with a key, v2 with the key."""
    # Arrange
    keyless = _Opener()
    keyed = _Opener()
    source_v1, _ = _source(keyless)
    source_v2, _ = _source(keyed, config=BlsConfig(api_key=_SYNTHETIC_KEY))

    # Act
    source_v1.lookup(_EGGS)
    source_v2.lookup(_EGGS)

    # Assert
    assert keyless.urls == [V1_URL]
    assert "registrationkey" not in keyless.sent_body()
    assert keyed.urls == [V2_URL]
    assert keyed.sent_body()["registrationkey"] == _SYNTHETIC_KEY
    assert V1_URL == "https://api.bls.gov/publicAPI/v1/timeseries/data/"
    assert V2_URL == "https://api.bls.gov/publicAPI/v2/timeseries/data/"


def test_series_id_composed_from_area_and_item_code() -> None:
    """The series is ``APU`` plus area code plus item code."""
    # Arrange
    default_area = _Opener()
    other_area = _Opener()
    source_default, _ = _source(default_area)
    source_other, held = _source(other_area, config=BlsConfig(area_code="0300"))

    # Act
    source_default.lookup(_EGGS)
    source_other.lookup(_EGGS)

    # Assert
    assert default_area.sent_body()["seriesid"] == ["APU0000708111"]
    assert default_area.sent_body()["startyear"] == "2025"
    assert default_area.sent_body()["endyear"] == "2026"
    assert other_area.sent_body()["seriesid"] == ["APU0300708111"]
    assert next(iter(held.prices.values())).area_code == "0300"


def test_opener_receives_configured_timeout() -> None:
    """The opener is called with the configured timeout."""
    # Arrange
    opener = _Opener()
    source, _ = _source(opener, config=BlsConfig(timeout_seconds=3.5))

    # Act
    source.lookup(_EGGS)

    # Assert
    assert opener.timeouts == [3.5]


def test_value_string_parsed_as_decimal() -> None:
    """The published value string becomes the exact ``Decimal`` price."""
    # Arrange
    source, _ = _source(_Opener())

    # Act
    price = source.lookup(_EGGS)

    # Assert
    assert price == BaselinePrice(
        source=BaselineSource.BLS,
        unit_price=Decimal("3.989"),
        unit="dozen",
        period="2026-01",
    )
    assert price is not None
    assert str(price.unit_price) == "3.989"


def test_purchase_month_absent_selects_latest_earlier_month() -> None:
    """Without the purchase month, the latest earlier published month is used."""
    # Arrange
    body = _payload(
        ("2026", "M02", "5.555"),
        ("2025", "M11", "4.010"),
        ("2025", "M12", "4.120"),
        ("2025", "M13", "9.999"),
        ("2025", "M10", "-"),
    )
    source, held = _source(_Opener(body=body))

    # Act
    price = source.lookup(_EGGS)

    # Assert
    assert price is not None
    assert price.unit_price == Decimal("4.120")
    assert price.period == "2025-12"
    # The cache holds the selected month and the marker of the purchase month.
    assert list(held.prices) == [
        ("bls", _SERIES, 2025, "M12"),
        (CHECKED_SOURCE_NAME, _SERIES, 2026, "M01"),
    ]
    assert CHECKED_SOURCE_NAME == "bls_checked"


def test_fetched_value_is_written_to_cache() -> None:
    """A fetched value is cached with its series, period, value, and time."""
    # Arrange
    source, held = _source(_Opener())

    # Act
    source.lookup(_EGGS)

    # Assert
    assert list(held.prices.values()) == [
        PriceCacheEntry(
            source="bls",
            series_id=_SERIES,
            area_code="0000",
            year=2026,
            period="M01",
            value=Decimal("3.989"),
            unit="dozen",
            fetched_at=_NOW,
        )
    ]


@pytest.mark.parametrize(("age_days", "requests"), [(6, 0), (7, 1)])
def test_cache_refresh_boundary(age_days: int, requests: int) -> None:
    """An entry 6 days old is used as is; an entry 7 days old is re-requested."""
    # Arrange
    repository = FakeRepository()
    repository.put_cached_price(_cached("3.500", age_days=age_days))
    opener = _Opener()
    source, _ = _source(opener, repository)

    # Act
    price = source.lookup(_EGGS)

    # Assert
    assert len(opener.urls) == requests
    assert price is not None
    assert price.unit_price == (Decimal("3.989") if requests else Decimal("3.500"))


def test_fresh_earlier_month_without_marker_is_requested() -> None:
    """A fresh earlier month does not answer a purchase month without a marker."""
    # Arrange
    repository = FakeRepository()
    # Cache an earlier month, an older month, a later month, and an annual
    # average; none of them is the purchase month and no marker exists.
    for value, year, period in (
        ("4.120", 2025, "M12"),
        ("4.010", 2025, "M11"),
        ("5.555", 2026, "M02"),
        ("9.999", 2025, "M13"),
    ):
        repository.put_cached_price(
            _cached(value, age_days=1, year=year, period=period)
        )
    opener = _Opener()
    source, _ = _source(opener, repository)

    # Act
    price = source.lookup(_EGGS)

    # Assert
    assert len(opener.urls) == 1
    assert price is not None
    assert (price.unit_price, price.period) == (Decimal("3.989"), "2026-01")


def _marker(*, age_days: int) -> PriceCacheEntry:
    """Return the checked-month marker of the January 2026 purchase month."""
    return PriceCacheEntry(
        source=CHECKED_SOURCE_NAME,
        series_id=_SERIES,
        area_code="0000",
        year=2026,
        period="M01",
        value=Decimal(0),
        unit="dozen",
        fetched_at=_NOW - timedelta(days=age_days),
    )


def test_cached_earlier_month_does_not_answer_a_later_published_month() -> None:
    """Two purchase months of one series each get their own published value."""
    # Arrange
    opener = _Opener(body=_payload(("2026", "M01", "3.00"), ("2026", "M03", "4.00")))
    source, _ = _source(opener, now=datetime(2026, 4, 10, 12, 0, tzinfo=UTC))
    march = BaselineQuery(
        name="eggs", bls_item="708111", unit="dozen", purchase_date=date(2026, 3, 15)
    )

    # Act
    january_price = source.lookup(_EGGS)
    march_price = source.lookup(march)

    # Assert
    assert january_price is not None
    assert march_price is not None
    assert (january_price.period, january_price.unit_price) == (
        "2026-01",
        Decimal("3.00"),
    )
    assert (march_price.period, march_price.unit_price) == ("2026-03", Decimal("4.00"))
    assert len(opener.urls) == 2


def test_unpublished_purchase_month_requests_once_inside_refresh_age() -> None:
    """An unpublished purchase month is requested once per refresh age."""
    # Arrange
    opener = _Opener(body=_payload(("2025", "M12", "4.120")))
    repository = FakeRepository()
    first, _ = _source(opener, repository)
    second, _ = _source(opener, repository)
    later, _ = _source(
        opener, repository, now=_NOW + timedelta(days=BlsConfig().refresh_days)
    )

    # Act
    prices = [first.lookup(_EGGS), second.lookup(_EGGS), first.lookup(_EGGS)]
    requests_inside_refresh_age = len(opener.urls)
    later_price = later.lookup(_EGGS)

    # Assert
    # Every lookup returned the latest earlier published month.
    assert [None if price is None else price.period for price in prices] == [
        "2025-12",
        "2025-12",
        "2025-12",
    ]
    assert requests_inside_refresh_age == 1
    assert later_price is not None
    assert later_price.period == "2025-12"
    assert len(opener.urls) == 2


def test_marker_without_cached_month_is_requested() -> None:
    """A fresh marker alone answers nothing; the series is requested."""
    # Arrange
    repository = FakeRepository()
    repository.put_cached_price(_marker(age_days=1))
    opener = _Opener()
    source, _ = _source(opener, repository)

    # Act
    price = source.lookup(_EGGS)

    # Assert
    assert len(opener.urls) == 1
    assert price is not None
    assert (price.unit_price, price.period) == (Decimal("3.989"), "2026-01")


def test_failed_request_writes_no_marker() -> None:
    """A failed request leaves the cache without a marker and uses the cache."""
    # Arrange
    repository = FakeRepository()
    repository.put_cached_price(_cached("4.120", age_days=1, year=2025, period="M12"))
    source, _ = _source(_Opener(error=_http_error()), repository)

    # Act
    price = source.lookup(_EGGS)

    # Assert
    assert price is not None
    assert (price.unit_price, price.period) == (Decimal("4.120"), "2025-12")
    assert list(repository.prices) == [("bls", _SERIES, 2025, "M12")]


def _succeeded(results: object) -> bytes:
    """Return a successful reply whose ``Results`` is the given value."""
    return json.dumps({"status": "REQUEST_SUCCEEDED", "Results": results}).encode(
        "utf-8"
    )


_UNUSABLE_POINTS: list[object] = [
    1,
    {"year": 2026, "period": "M01", "value": "3.9"},
    {"year": "x", "period": "M01", "value": "3.9"},
    {"year": "2026", "period": "M01", "value": "n/a"},
]
_FAILURES: list[tuple[str, bytes, Exception | None]] = [
    ("http error", _JANUARY, _http_error()),
    ("timeout", _JANUARY, TimeoutError("synthetic timeout")),
    ("malformed json", b"{not json", None),
    ("missing period", _payload(("2026", "M02", "5.555")), None),
    ("failed status", _payload(status="REQUEST_NOT_PROCESSED"), None),
    ("not an object", b"[1]", None),
    ("no results", b'{"status": "REQUEST_SUCCEEDED"}', None),
    ("no series", _succeeded({"series": []}), None),
    ("series not object", _succeeded({"series": [1]}), None),
    ("no data", _succeeded({"series": [{"seriesID": _SERIES}]}), None),
    ("unusable points", _succeeded({"series": [{"data": _UNUSABLE_POINTS}]}), None),
]


@pytest.mark.parametrize(
    ("body", "error"),
    [case[1:] for case in _FAILURES],
    ids=[case[0] for case in _FAILURES],
)
def test_failure_falls_back_to_cache_then_none(
    body: bytes, error: Exception | None
) -> None:
    """A failed request returns the stale cached value, or nothing without one."""
    # Arrange
    stale = FakeRepository()
    stale.put_cached_price(_cached("3.500", age_days=30))
    with_cache, _ = _source(_Opener(body=body, error=error), stale)
    without_cache, empty = _source(_Opener(body=body, error=error))

    # Act
    cached_price = with_cache.lookup(_EGGS)
    no_price = without_cache.lookup(_EGGS)

    # Assert
    assert cached_price is not None
    assert cached_price.unit_price == Decimal("3.500")
    assert cached_price.source is BaselineSource.BLS
    assert no_price is None
    assert empty.prices == {}
    assert next(iter(stale.prices.values())).fetched_at == _NOW - timedelta(days=30)


def test_disabled_switch_makes_no_request() -> None:
    """With the BLS step disabled, nothing is requested."""
    # Arrange
    opener = _Opener()
    repository = FakeRepository()
    repository.put_cached_price(_cached("3.500", age_days=1))
    source, _ = _source(opener, repository, config=BlsConfig(enabled=False))

    # Act
    price = source.lookup(_EGGS)

    # Assert
    assert price is None
    assert opener.urls == []


@pytest.mark.parametrize(
    "query",
    [
        BaselineQuery(
            name="lettuce", bls_item=None, unit=None, purchase_date=date(2026, 1, 15)
        ),
        BaselineQuery(
            name="eggs", bls_item="708111", unit=None, purchase_date=date(2026, 1, 15)
        ),
    ],
)
def test_unmapped_item_makes_no_request(query: BaselineQuery) -> None:
    """An item with no BLS item code or no unit is not requested."""
    # Arrange
    opener = _Opener()
    source, _ = _source(opener)

    # Act / Assert
    assert source.lookup(query) is None
    assert opener.urls == []


def test_cache_fallback_logs_warning_without_price_or_key(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """An HTTP error answered from the cache logs one warning, no price or key."""
    # Arrange
    repository = FakeRepository()
    repository.put_cached_price(_cached("3.512", age_days=30))
    source, _ = _source(
        _Opener(error=_http_error()),
        repository,
        config=BlsConfig(api_key=_SYNTHETIC_KEY),
    )

    # Act
    with caplog.at_level(logging.DEBUG, logger="quicken_helper.grocery.bls"):
        price = source.lookup(_EGGS)

    # Assert
    assert price is not None
    assert len(caplog.records) == 1
    record = caplog.records[0]
    assert record.levelno == logging.WARNING
    message = record.getMessage()
    assert "3.512" not in message
    assert _SYNTHETIC_KEY not in message
    assert "cached value is used" in message


def test_default_opener_posts_json_with_timeout(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The default opener posts the body to the URL with the timeout."""
    # Arrange
    calls: list[tuple[bls.Request, float]] = []

    class _Response:
        """Context manager standing in for an HTTP response."""

        def __enter__(self) -> _Response:
            """Return the response itself."""
            return self

        def __exit__(self, *exc_info: object) -> None:
            """Close nothing."""

        def read(self) -> bytes:
            """Return the canned body."""
            return b"synthetic body"

    def fake_urlopen(request: bls.Request, *, timeout: float) -> _Response:
        """Record the call and return the canned response."""
        calls.append((request, timeout))
        return _Response()

    monkeypatch.setattr(bls, "urlopen", fake_urlopen)

    # Act
    body = bls.open_url(V1_URL, b'{"seriesid": []}', 2.5)

    # Assert
    assert body == b"synthetic body"
    assert len(calls) == 1
    request, timeout = calls[0]
    assert timeout == 2.5
    assert request.full_url == V1_URL
    assert request.data == b'{"seriesid": []}'
    assert request.get_method() == "POST"
    assert request.get_header("Content-type") == "application/json"


def test_default_clock_is_utc() -> None:
    """A source built with the default clock stamps entries in UTC."""
    # Arrange
    repository = FakeRepository()
    source = BlsPriceSource(repository=repository, config=BlsConfig, opener=_Opener())

    # Act
    source.lookup(_EGGS)

    # Assert
    entry = next(iter(repository.prices.values()))
    assert entry.fetched_at.tzinfo is UTC
