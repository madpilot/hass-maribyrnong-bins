"""Tests for setting up the integration and the bin day sensor."""

from __future__ import annotations

from datetime import timedelta

from freezegun.api import FrozenDateTimeFactory

from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import STATE_UNKNOWN
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr, entity_registry as er
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
)
from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMocker

from custom_components.maribyrnong_bins.const import DOMAIN

from .conftest import API_URL, PROPERTY_CODE, RECURRING_WASTE_EVENTS, api_payload

ENTITY_ID = "sensor.123_demo_street_bin_day"


async def _setup(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


async def test_bins_out_tonight(
    hass: HomeAssistant,
    mock_api,
    mock_config_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    freezer.move_to("2026-11-30 20:00:00+11:00")  # Monday night
    await _setup(hass, mock_config_entry)

    state = hass.states.get(ENTITY_ID)
    assert state.state == "Tonight: Organic"
    assert state.attributes["bins_out"] is True
    assert state.attributes["today"] is False
    assert state.attributes["day"] == "Tuesday"
    assert state.attributes["bins"] == ["waste", "organic"]
    assert state.attributes["description"] == "Tonight: Organic"


async def test_recurring_waste_event(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    mock_config_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    aioclient_mock.get(API_URL, json=api_payload(*RECURRING_WASTE_EVENTS))
    freezer.move_to("2026-11-30 20:00:00+11:00")
    await _setup(hass, mock_config_entry)

    state = hass.states.get(ENTITY_ID)
    assert state.state == "Tonight: Organic"
    assert state.attributes["bins"] == ["waste", "organic"]


async def test_next_recycle_week(
    hass: HomeAssistant,
    mock_api,
    mock_config_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    freezer.move_to("2026-12-03 10:00:00+11:00")  # Thursday, after collection
    await _setup(hass, mock_config_entry)

    assert hass.states.get(ENTITY_ID).state == "Tuesday: Recycle"


async def test_state_rolls_over_at_midnight(
    hass: HomeAssistant,
    mock_api,
    mock_config_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    freezer.move_to("2026-11-30 23:00:00+11:00")
    await _setup(hass, mock_config_entry)
    assert hass.states.get(ENTITY_ID).state == "Tonight: Organic"

    freezer.tick(timedelta(hours=1, seconds=5))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()

    assert hass.states.get(ENTITY_ID).state == "Today: Organic"


async def test_no_collections_is_unknown(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    mock_config_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    aioclient_mock.get(API_URL, json=api_payload())
    freezer.move_to("2026-12-01 10:00:00+11:00")
    await _setup(hass, mock_config_entry)

    assert hass.states.get(ENTITY_ID).state == STATE_UNKNOWN


async def test_device_and_unique_id(
    hass: HomeAssistant,
    mock_api,
    mock_config_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    freezer.move_to("2026-11-30 20:00:00+11:00")
    await _setup(hass, mock_config_entry)

    entity = er.async_get(hass).async_get(ENTITY_ID)
    assert entity.unique_id == f"{PROPERTY_CODE}_bin_day"

    device = dr.async_get(hass).async_get_device_by_identifier(
        (DOMAIN, PROPERTY_CODE), mock_config_entry.entry_id
    )
    assert device.name == "123 Demo street"
    assert device.manufacturer == "Maribyrnong City Council"


async def test_setup_retries_when_api_down(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    mock_config_entry: MockConfigEntry,
) -> None:
    aioclient_mock.get(API_URL, status=500)
    await _setup(hass, mock_config_entry)

    assert mock_config_entry.state is ConfigEntryState.SETUP_RETRY


async def test_unload(
    hass: HomeAssistant,
    mock_api,
    mock_config_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    freezer.move_to("2026-11-30 20:00:00+11:00")
    await _setup(hass, mock_config_entry)

    await hass.config_entries.async_unload(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    assert mock_config_entry.state is ConfigEntryState.NOT_LOADED
