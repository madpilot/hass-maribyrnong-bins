"""Shared fixtures for Maribyrnong Bins tests."""

from __future__ import annotations

import pytest

from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry
from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMocker

from custom_components.maribyrnong_bins.const import CONF_PROPERTY_CODE, DOMAIN

PROPERTY_CODE = "1234567"
API_URL = f"https://maribyrnong.waste-info.com.au/api/v1/properties/{PROPERTY_CODE}.json"


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations: None) -> None:
    """Enable custom integrations for all tests."""


@pytest.fixture(autouse=True)
async def melbourne_time(hass: HomeAssistant) -> None:
    """Bin days are local dates, so tests need to run in Melbourne time."""
    await hass.config.async_set_time_zone("Australia/Melbourne")


SEARCH_URL = "https://maribyrnong.waste-info.com.au/api/v1/property_search.json"

# What the property search returns, in the council's (unsorted) order.
SEARCH_RESULTS = [
    {"id": 1234568, "address": "10 Demo street", "voucher_enabled": False},
    {"id": 1234567, "address": "123 Demo street", "voucher_enabled": False},
    {"id": 1234569, "address": "2 Demo street", "voucher_enabled": False},
]


def _event(event_type: str, start: str, **extra) -> dict:
    return {
        "color": "#000000",
        "colorNoDefault": None,
        "textColor": "#000000",
        "borderColor": "#000",
        "start": start,
        "event_type": event_type,
        **extra,
    }


def api_payload(*events: dict, collection_day: int = 2) -> dict:
    """Build a `new_layout` response."""
    return {
        "property": {
            "collection_day": collection_day,
            "collection_day_2": None,
            "zone": "w1",
            "shs": None,
            "bin_bank_id": None,
            "clean_up_code": None,
            "address": "123 Demo street",
            "service_type": "all_collections",
            "collections": [],
        },
        "events": list(events),
    }


# Tuesdays, general waste weekly with organic and recycling alternating, as
# returned by the real API. Includes a "special" notice.
FORTNIGHTLY_EVENTS = [
    _event("waste", "2026-12-01"),
    _event("organic", "2026-12-01", startHalfDay=True),
    _event("waste", "2026-12-08"),
    _event("recycle", "2026-12-08", startHalfDay=True),
    _event("waste", "2026-12-15"),
    _event("organic", "2026-12-15", startHalfDay=True),
    _event(
        "special",
        "2026-12-03",
        id=1,
        name="No collections",
        description="No collections",
        end="2026-12-04",
    ),
]


# What the API returns for short date ranges: general waste is a single
# recurring event with `start_date` and `dow` instead of one event per week.
RECURRING_WASTE_EVENTS = [
    {
        "color": "#EF3340",
        "colorNoDefault": None,
        "textColor": "#EF3340",
        "borderColor": "#000",
        "dow": [2],
        "daysOfWeek": [2],
        "start_date": "2026-12-01",
        "event_type": "waste",
    },
    _event("organic", "2026-12-01"),
    _event("recycle", "2026-12-08"),
]


@pytest.fixture
def mock_api(aioclient_mock: AiohttpClientMocker) -> AiohttpClientMocker:
    """Mock the council API with a normal fortnightly schedule."""
    aioclient_mock.get(API_URL, json=api_payload(*FORTNIGHTLY_EVENTS))
    return aioclient_mock


@pytest.fixture
def mock_config_entry(hass: HomeAssistant) -> MockConfigEntry:
    """Return a config entry added to hass."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        unique_id=PROPERTY_CODE,
        title="123 Demo street",
        data={CONF_PROPERTY_CODE: PROPERTY_CODE},
    )
    entry.add_to_hass(hass)
    return entry
