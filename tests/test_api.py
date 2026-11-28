"""Tests for the council API client."""

from __future__ import annotations

from datetime import date

import pytest

from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMocker

from custom_components.maribyrnong_bins.api import (
    CannotConnect,
    Collection,
    InvalidResponse,
    MaribyrnongBinsClient,
    PropertyMatch,
    PropertyNotFound,
    async_search_properties,
    parse_schedule,
    parse_search_results,
)

from .conftest import (
    API_URL,
    FORTNIGHTLY_EVENTS,
    PROPERTY_CODE,
    RECURRING_WASTE_EVENTS,
    SEARCH_RESULTS,
    SEARCH_URL,
    api_payload,
)


def test_parse_schedule():
    schedule = parse_schedule(api_payload(*FORTNIGHTLY_EVENTS))

    assert schedule.address == "123 Demo street"
    assert schedule.collection_day == 1  # Tuesday
    assert Collection(date(2026, 12, 1), "organic") in schedule.collections
    assert len(schedule.collections) == 6


def test_parse_schedule_ignores_special_events():
    schedule = parse_schedule(api_payload(*FORTNIGHTLY_EVENTS))
    assert {c.bin_type for c in schedule.collections} == {"waste", "organic", "recycle"}


def test_parse_schedule_recurring_waste_uses_start_date():
    schedule = parse_schedule(api_payload(*RECURRING_WASTE_EVENTS))

    assert schedule.collections == (
        Collection(date(2026, 12, 1), "waste"),
        Collection(date(2026, 12, 1), "organic"),
        Collection(date(2026, 12, 8), "recycle"),
    )


@pytest.mark.parametrize(
    ("api_day", "weekday"),
    [(0, 6), (1, 0), (2, 1), (6, 5)],
)
def test_parse_schedule_collection_day(api_day, weekday):
    assert parse_schedule(api_payload(collection_day=api_day)).collection_day == weekday


@pytest.mark.parametrize(
    "payload",
    [
        [],  # legacy layout
        {"events": []},
        {"property": {"collection_day": 2}},
        {"property": {"collection_day": 2}, "events": [{"event_type": "waste"}]},
        {"property": {"collection_day": 2}, "events": [{"event_type": "waste", "start": None}]},
        {
            "property": {"collection_day": 2},
            "events": [{"event_type": "waste", "start": "not-a-date"}],
        },
    ],
)
def test_parse_schedule_rejects_unexpected_shapes(payload):
    with pytest.raises(InvalidResponse):
        parse_schedule(payload)


async def test_client_requests_new_layout(
    hass: HomeAssistant, mock_api: AiohttpClientMocker
):
    client = MaribyrnongBinsClient(async_get_clientsession(hass), PROPERTY_CODE)

    schedule = await client.async_get_schedule(date(2026, 12, 1), 14)

    assert schedule.collection_day == 1
    _, url, _, _ = mock_api.mock_calls[0]
    assert dict(url.query) == {
        "start": "2026-12-01",
        "end": "2026-12-15",
        "new_layout": "true",
        "include_custom_fields": "true",
    }


async def test_client_property_not_found(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
):
    aioclient_mock.get(API_URL, status=404, json={"status": 404})
    client = MaribyrnongBinsClient(async_get_clientsession(hass), PROPERTY_CODE)

    with pytest.raises(PropertyNotFound):
        await client.async_get_schedule(date(2026, 12, 1), 7)


@pytest.mark.parametrize("status", [500, 503])
async def test_client_server_error(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, status: int
):
    aioclient_mock.get(API_URL, status=status)
    client = MaribyrnongBinsClient(async_get_clientsession(hass), PROPERTY_CODE)

    with pytest.raises(CannotConnect):
        await client.async_get_schedule(date(2026, 12, 1), 7)


async def test_client_connection_error(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
):
    aioclient_mock.get(API_URL, exc=TimeoutError)
    client = MaribyrnongBinsClient(async_get_clientsession(hass), PROPERTY_CODE)

    with pytest.raises(CannotConnect):
        await client.async_get_schedule(date(2026, 12, 1), 7)


def test_parse_search_results():
    assert parse_search_results(SEARCH_RESULTS) == [
        PropertyMatch("1234568", "10 Demo street"),
        PropertyMatch("1234567", "123 Demo street"),
        PropertyMatch("1234569", "2 Demo street"),
    ]


def test_parse_search_results_empty():
    assert parse_search_results([]) == []


@pytest.mark.parametrize("payload", [{}, {"properties": []}, [{"id": 1}], [1], None])
def test_parse_search_results_rejects_unexpected_shapes(payload):
    with pytest.raises(InvalidResponse):
        parse_search_results(payload)


async def test_search_properties(hass: HomeAssistant, aioclient_mock: AiohttpClientMocker):
    aioclient_mock.get(SEARCH_URL, json=SEARCH_RESULTS)

    matches = await async_search_properties(
        async_get_clientsession(hass), "Demo street"
    )

    assert len(matches) == 3
    _, url, _, _ = aioclient_mock.mock_calls[0]
    assert dict(url.query) == {"query[address_i_cont]": "Demo street"}


@pytest.mark.parametrize("kwargs", [{"status": 500}, {"exc": TimeoutError}])
async def test_search_properties_cannot_connect(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, kwargs
):
    aioclient_mock.get(SEARCH_URL, **kwargs)

    with pytest.raises(CannotConnect):
        await async_search_properties(async_get_clientsession(hass), "Demo")
