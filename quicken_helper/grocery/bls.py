"""BLS Average Price source for baseline prices (FR-20).

``BlsPriceSource`` is a ``BaselinePriceSource`` over the public BLS time
series API. It calls API v1 without a key and API v2 only when a key is
configured; a key is never required. Published values are cached through the
``GroceryRepository`` port. A cached purchase month is requested again only
after the configured number of days. A cached earlier month answers for a
later purchase month only while a checked-month marker of that purchase month
is younger than the same number of days; the marker records that a request
found no value for the purchase month. A transport error, a malformed reply,
or a reply with no usable period falls back to the cache and then to no
result, which the baseline chain turns into ``estimated``.

Every published ``value`` string is parsed directly into ``Decimal``. Log
records carry no price and no API key.
"""

from __future__ import annotations

import json
import logging
import re
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from typing import Protocol, cast
from urllib.request import Request, urlopen

from quicken_helper.grocery.model import (
    BaselinePrice,
    BaselineQuery,
    BaselineSource,
    PriceCacheEntry,
)
from quicken_helper.grocery.ports import GroceryRepository

__all__ = [
    "CHECKED_SOURCE_NAME",
    "SOURCE_NAME",
    "V1_URL",
    "V2_URL",
    "BlsConfig",
    "BlsPriceSource",
    "UrlOpener",
    "open_url",
]

_LOGGER = logging.getLogger(__name__)

SOURCE_NAME = "bls"
# Source name of the checked-month markers in the price cache. A marker is
# keyed by the series and the purchase year and month; its value is not a
# price and is never returned as one.
CHECKED_SOURCE_NAME = "bls_checked"
V1_URL = "https://api.bls.gov/publicAPI/v1/timeseries/data/"
V2_URL = "https://api.bls.gov/publicAPI/v2/timeseries/data/"

_SUCCEEDED = "REQUEST_SUCCEEDED"
_MONTH_PERIOD = re.compile(r"M(0[1-9]|1[0-2])")
_VALUE = re.compile(r"[0-9]+(\.[0-9]+)?")
# A marker row needs a value for its column; zero states that it is no price.
_MARKER_VALUE = Decimal(0)


class UrlOpener(Protocol):
    """Sends one HTTP request and returns the response body."""

    def __call__(self, url: str, body: bytes, timeout: float) -> bytes:
        """Post ``body`` as JSON to ``url`` and return the response body.

        Args:
            url: One of the two BLS API endpoints.
            body: The JSON request body.
            timeout: Timeout in seconds.

        Returns:
            bytes: The response body.

        Raises:
            OSError: For a transport or HTTP error (``urllib.error.URLError``
                and ``TimeoutError`` are subclasses).
        """
        ...


def open_url(url: str, body: bytes, timeout: float) -> bytes:
    """Post ``body`` with ``urllib`` and return the reply (default opener).

    Args:
        url: One of the two BLS API endpoints; never taken from user input.
        body: The JSON request body.
        timeout: Timeout in seconds.

    Returns:
        bytes: The response body.

    Raises:
        OSError: For a transport or HTTP error.
    """
    request = Request(  # noqa: S310 - trusted HTTPS endpoint: api.bls.gov
        url,
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urlopen(  # noqa: S310 - trusted HTTPS endpoint: api.bls.gov
        request, timeout=timeout
    ) as response:
        return cast("bytes", response.read())


@dataclass(frozen=True, kw_only=True)
class BlsConfig:
    """Settings of the BLS source, read when a lookup runs.

    Attributes:
        enabled: ``False`` disables the BLS step.
        area_code: Area code of the series; ``0000`` is the U.S. city average.
        refresh_days: Age in days at which a cached period is requested again.
        api_key: Registration key; when set, API v2 is used.
        timeout_seconds: Timeout of one request.
    """

    enabled: bool = True
    area_code: str = "0000"
    refresh_days: int = 7
    api_key: str | None = None
    timeout_seconds: float = 10.0


class _BlsPayloadError(ValueError):
    """Raised when a BLS reply does not have the expected structure."""


def _utc_now() -> datetime:
    """Return the current time in UTC (the default clock)."""
    return datetime.now(UTC)


def _month_of(period: str) -> int | None:
    """Return the month number of a monthly period code.

    Args:
        period: A period code such as ``M01``; ``M13`` is the annual average.

    Returns:
        int | None: 1 to 12, or ``None`` for a code that is not a month.
    """
    match = _MONTH_PERIOD.fullmatch(period)
    return None if match is None else int(match.group(1))


class BlsPriceSource:
    """Baseline price source over the BLS Average Price series.

    Purpose: the second step of the baseline chain. It prices an item whose
    list entry maps a BLS item code, for the purchase month or the latest
    earlier published month.

    Usage: construct with the repository, a config accessor, and optionally
    an opener and a clock; call ``lookup`` once per item. Nothing is read at
    construction.

    Flow of ``lookup``: skip when disabled or unmapped; answer from the cache
    without a request when the cached purchase month is younger than the
    refresh age, or when a checked-month marker of the purchase month is
    younger than the refresh age and an earlier month is cached; otherwise
    request the series, cache the selected period, write the marker when the
    selected period is earlier than the purchase month, and return the
    period; on any failure return the latest cached month at or before the
    purchase month, or ``None``.

    Invariants: a cached earlier month never answers for a purchase month
    without a marker of that month, so a value published later is requested;
    a marker is stored under ``CHECKED_SOURCE_NAME`` and is never returned
    as a price; a failed request writes no marker.

    Side effects: one HTTPS request per lookup that the cache cannot answer,
    one cache upsert per fetched value, one marker upsert per request that
    found no value for the purchase month, and one ``warning`` log record
    per failed request.
    """

    def __init__(
        self,
        *,
        repository: GroceryRepository,
        config: Callable[[], BlsConfig],
        opener: UrlOpener = open_url,
        clock: Callable[[], datetime] = _utc_now,
    ) -> None:
        """Store the collaborators.

        Args:
            repository: Storage of the price cache.
            config: Returns the current settings; called once per lookup.
            opener: Sends a request and returns the body.
            clock: Returns the current time; it stamps and ages cache entries.

        Returns:
            None
        """
        self._repository = repository
        self._config = config
        self._opener = opener
        self._clock = clock

    def lookup(self, query: BaselineQuery) -> BaselinePrice | None:
        """Return the BLS price of the queried item, if one is available.

        Args:
            query: The baseline query; it must carry a BLS item code and a
                unit to be priced here.

        Returns:
            BaselinePrice | None: The price with source ``bls`` and its
            published period, or ``None`` when the source is disabled, the
            item is unmapped, or no value could be obtained.

        Side effects:
            At most one request, one cache upsert, and one marker upsert.
        """
        config = self._config()
        if not config.enabled or query.bls_item is None or query.unit is None:
            return None
        series_id = f"APU{config.area_code}{query.bls_item}"
        wanted = (query.purchase_date.year, query.purchase_date.month)
        cached = self._best_cached(series_id, wanted)
        now = self._clock()
        refresh = timedelta(days=config.refresh_days)
        # The cache answers without a request in two cases, each limited by
        # the refresh age: the purchase month itself is cached, or a request
        # already showed that the purchase month is not published (marker),
        # so the latest earlier month is the best available value. A cached
        # earlier month without a marker is not enough, because the purchase
        # month may have been published since that month was fetched.
        if cached is not None and (
            (_period_key(cached) == wanted and now - cached.fetched_at < refresh)
            or self._checked_recently(series_id, wanted, now, refresh)
        ):
            return _price_of(cached)
        try:
            entry = self._fetch(config, series_id, wanted, query.unit, now)
        except (OSError, ValueError) as error:
            # OSError covers transport, HTTP, and timeout errors; ValueError
            # covers a body that is not JSON or not the expected structure.
            _LOGGER.warning(
                "BLS price request failed (%s); %s.",
                type(error).__name__,
                (
                    "no cached value is available"
                    if cached is None
                    else "the cached value is used"
                ),
            )
            return None if cached is None else _price_of(cached)
        self._repository.put_cached_price(entry)
        # The reply held no value for the purchase month: record the check,
        # so that the items of this month do not cause one request each
        # inside the refresh age.
        if _period_key(entry) < wanted:
            self._repository.put_cached_price(
                PriceCacheEntry(
                    source=CHECKED_SOURCE_NAME,
                    series_id=series_id,
                    area_code=config.area_code,
                    year=wanted[0],
                    period=f"M{wanted[1]:02d}",
                    value=_MARKER_VALUE,
                    unit=query.unit,
                    fetched_at=now,
                )
            )
        return _price_of(entry)

    def _checked_recently(
        self,
        series_id: str,
        wanted: tuple[int, int],
        now: datetime,
        refresh: timedelta,
    ) -> bool:
        """Return whether a fresh checked-month marker exists for the month.

        Args:
            series_id: Series identifier.
            wanted: Purchase year and month.
            now: The clock time of the lookup.
            refresh: Age at which a marker is no longer used.

        Returns:
            bool: ``True`` when a request made less than ``refresh`` ago
            found no value for the purchase month.
        """
        # Index the markers of the series by their year and period code.
        markers = {
            (entry.year, entry.period): entry
            for entry in self._repository.cached_prices(CHECKED_SOURCE_NAME, series_id)
        }
        marker = markers.get((wanted[0], f"M{wanted[1]:02d}"))
        return marker is not None and now - marker.fetched_at < refresh

    def _best_cached(
        self, series_id: str, wanted: tuple[int, int]
    ) -> PriceCacheEntry | None:
        """Return the cached period nearest to, and not after, the wanted month.

        Args:
            series_id: Series identifier.
            wanted: Purchase year and month.

        Returns:
            PriceCacheEntry | None: The purchase month when cached, else the
            latest earlier cached month, else ``None``. Only entries of
            ``SOURCE_NAME`` are read, so a checked-month marker is never
            returned.
        """
        best: PriceCacheEntry | None = None
        best_key = (0, 0)
        # Keep the latest monthly entry that is not after the purchase month.
        for entry in self._repository.cached_prices(SOURCE_NAME, series_id):
            month = _month_of(entry.period)
            if month is None:
                continue
            key = (entry.year, month)
            if best_key < key <= wanted:
                best, best_key = entry, key
        return best

    def _fetch(
        self,
        config: BlsConfig,
        series_id: str,
        wanted: tuple[int, int],
        unit: str,
        now: datetime,
    ) -> PriceCacheEntry:
        """Request the series and select the period for the wanted month.

        Args:
            config: The current settings.
            series_id: Series identifier.
            wanted: Purchase year and month.
            unit: Unit of the published price, from the list entry.
            now: Fetch time recorded on the cache entry.

        Returns:
            PriceCacheEntry: The purchase month, or the latest earlier
            published month.

        Raises:
            OSError: For a transport or HTTP error.
            ValueError: For a body that is not JSON, is not the expected
                structure, or holds no period at or before the wanted month.
        """
        # The previous year is requested too, so that an earlier month exists
        # when the purchase month is not published yet.
        body: dict[str, object] = {
            "seriesid": [series_id],
            "startyear": str(wanted[0] - 1),
            "endyear": str(wanted[0]),
        }
        url = V1_URL
        # API v2 is used only when a key is configured; it is never required.
        if config.api_key:
            url = V2_URL
            body["registrationkey"] = config.api_key
        payload = self._opener(
            url, json.dumps(body).encode("utf-8"), config.timeout_seconds
        )
        document: object = json.loads(payload.decode("utf-8"))
        year, month, value = _select_point(document, wanted)
        return PriceCacheEntry(
            source=SOURCE_NAME,
            series_id=series_id,
            area_code=config.area_code,
            year=year,
            period=f"M{month:02d}",
            value=value,
            unit=unit,
            fetched_at=now,
        )


def _period_key(entry: PriceCacheEntry) -> tuple[int, int]:
    """Return the year and month of a monthly cache entry.

    Args:
        entry: A cache entry whose period is a month code such as ``M01``.

    Returns:
        tuple[int, int]: Year and month, comparable with a purchase month.
    """
    return entry.year, int(entry.period[1:])


def _price_of(entry: PriceCacheEntry) -> BaselinePrice:
    """Return the baseline price of a cache entry.

    Args:
        entry: A monthly cache entry.

    Returns:
        BaselinePrice: Source ``bls`` with the period as ``YYYY-MM``.
    """
    return BaselinePrice(
        source=BaselineSource.BLS,
        unit_price=entry.value,
        unit=entry.unit,
        period=f"{entry.year:04d}-{entry.period[1:]}",
    )


def _select_point(
    document: object, wanted: tuple[int, int]
) -> tuple[int, int, Decimal]:
    """Select the published value for the wanted month from a BLS reply.

    Args:
        document: The decoded reply.
        wanted: Purchase year and month.

    Returns:
        tuple[int, int, Decimal]: Year, month, and value of the purchase
        month, or of the latest earlier published month.

    Raises:
        _BlsPayloadError: When the reply reports a failure, has an unexpected
            structure, or holds no monthly value at or before the wanted month.
    """
    best: tuple[int, int, Decimal] | None = None
    # Keep the latest usable data point that is not after the purchase month.
    for point in _data_points(document):
        year = point.get("year")
        period = point.get("period")
        value = point.get("value")
        if not (
            isinstance(year, str) and isinstance(period, str) and isinstance(value, str)
        ):
            continue
        month = _month_of(period)
        # A point is usable when it is a month with a plain decimal value;
        # BLS writes "-" for a month without data.
        if month is None or not year.isdigit() or _VALUE.fullmatch(value) is None:
            continue
        key = (int(year), month)
        if key <= wanted and (best is None or key > best[:2]):
            best = (int(year), month, Decimal(value))
    if best is None:
        raise _BlsPayloadError("no published period at or before the purchase month")
    return best


def _data_points(document: object) -> list[dict[str, object]]:
    """Return the data points of the first series of a BLS reply.

    Args:
        document: The decoded reply.

    Returns:
        list[dict[str, object]]: The entries of ``Results.series[0].data``
        that are objects.

    Raises:
        _BlsPayloadError: When the reply is not a successful reply with that
            structure.
    """
    if not isinstance(document, dict):
        raise _BlsPayloadError("reply is not an object")
    reply = cast("dict[str, object]", document)
    if reply.get("status") != _SUCCEEDED:
        raise _BlsPayloadError("request did not succeed")
    results = reply.get("Results")
    if not isinstance(results, dict):
        raise _BlsPayloadError("reply has no Results object")
    series = cast("dict[str, object]", results).get("series")
    if not isinstance(series, list) or not series:
        raise _BlsPayloadError("reply has no series")
    first = cast("list[object]", series)[0]
    if not isinstance(first, dict):
        raise _BlsPayloadError("series is not an object")
    data = cast("dict[str, object]", first).get("data")
    if not isinstance(data, list):
        raise _BlsPayloadError("series has no data array")
    # Keep only the entries that are JSON objects.
    return [
        cast("dict[str, object]", point)
        for point in cast("list[object]", data)
        if isinstance(point, dict)
    ]
