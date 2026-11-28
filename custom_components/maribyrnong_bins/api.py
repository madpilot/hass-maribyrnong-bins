"""Client for the Maribyrnong council waste-info API."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
from typing import Any

import aiohttp

API_URL = "https://maribyrnong.waste-info.com.au/api/v1/properties/{property_code}.json"
SEARCH_URL = "https://maribyrnong.waste-info.com.au/api/v1/property_search.json"

BIN_TYPES = ("waste", "organic", "recycle")


class MaribyrnongBinsError(Exception):
    """Base error for the Maribyrnong bins API."""


class CannotConnect(MaribyrnongBinsError):
    """The API could not be reached."""


class InvalidResponse(MaribyrnongBinsError):
    """The API returned something we don't understand."""


class PropertyNotFound(MaribyrnongBinsError):
    """The council doesn't know this property code."""


@dataclass(frozen=True)
class PropertyMatch:
    """An address matched by a property search."""

    property_code: str
    address: str


@dataclass(frozen=True)
class Collection:
    """A single bin collection."""

    date: date
    bin_type: str


@dataclass(frozen=True)
class Schedule:
    """Bin collections for a property."""

    address: str | None
    # Monday is 0 and Sunday is 6, matching date.weekday().
    collection_day: int
    collections: tuple[Collection, ...]


def parse_schedule(payload: Any) -> Schedule:
    """Parse the `new_layout` response into a Schedule.

    The response looks like {"property": {...}, "events": [...]}. Events that
    aren't a bin collection (e.g. "special" notices) are ignored.

    The date of an event is in `start`, except that for short date ranges the
    API collapses weekly general waste collections into a single recurring
    event, which has the date of its first occurrence in `start_date` instead.
    """
    try:
        prop = payload["property"]
        # The API numbers days Monday=1 .. Saturday=6, with Sunday as 0.
        collection_day = (int(prop["collection_day"]) - 1) % 7
        collections = tuple(
            Collection(
                date=date.fromisoformat(event.get("start") or event["start_date"]),
                bin_type=event["event_type"],
            )
            for event in payload["events"]
            if event["event_type"] in BIN_TYPES
        )
    except (KeyError, TypeError, ValueError) as err:
        raise InvalidResponse(f"Unexpected response from the council API: {err!r}") from err

    return Schedule(
        address=prop.get("address"),
        collection_day=collection_day,
        collections=collections,
    )


def parse_search_results(payload: Any) -> list[PropertyMatch]:
    """Parse the property search response: [{"id": 1, "address": "..."}, ...]."""
    if not isinstance(payload, list):
        raise InvalidResponse(f"Unexpected search response: {payload!r:.100}")
    try:
        return [
            PropertyMatch(property_code=str(item["id"]), address=item["address"])
            for item in payload
        ]
    except (KeyError, TypeError) as err:
        raise InvalidResponse(f"Unexpected search response: {err!r}") from err


async def async_search_properties(
    session: aiohttp.ClientSession, address: str
) -> list[PropertyMatch]:
    """Find properties whose address contains `address` (case-insensitive).

    The council returns at most 50 matches.
    """
    try:
        async with session.get(
            SEARCH_URL, params={"query[address_i_cont]": address}
        ) as response:
            response.raise_for_status()
            payload = await response.json(content_type=None)
    except (aiohttp.ClientError, TimeoutError) as err:
        raise CannotConnect(str(err)) from err

    return parse_search_results(payload)


class MaribyrnongBinsClient:
    """Fetch bin collections from the council."""

    def __init__(self, session: aiohttp.ClientSession, property_code: str) -> None:
        self._session = session
        self._property_code = property_code

    async def async_get_schedule(self, start: date, days: int) -> Schedule:
        """Get the collections from `start` for the next `days` days."""
        params = {
            "start": start.isoformat(),
            "end": (start + timedelta(days=days)).isoformat(),
            "new_layout": "true",
            "include_custom_fields": "true",
        }
        try:
            async with self._session.get(
                API_URL.format(property_code=self._property_code), params=params
            ) as response:
                if response.status == 404:
                    raise PropertyNotFound(self._property_code)
                response.raise_for_status()
                payload = await response.json(content_type=None)
        except (aiohttp.ClientError, TimeoutError) as err:
            raise CannotConnect(str(err)) from err

        return parse_schedule(payload)
