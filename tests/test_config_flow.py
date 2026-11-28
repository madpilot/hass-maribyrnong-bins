"""Tests for the Maribyrnong Bins config flow."""

from __future__ import annotations

from homeassistant.config_entries import SOURCE_USER
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from pytest_homeassistant_custom_component.common import MockConfigEntry
from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMocker

from custom_components.maribyrnong_bins.const import (
    CONF_ADDRESS,
    CONF_PROPERTY_CODE,
    DOMAIN,
)

from .conftest import PROPERTY_CODE, SEARCH_RESULTS, SEARCH_URL


async def _init_flow(hass: HomeAssistant):
    return await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )


async def _search(hass: HomeAssistant, flow_id: str, address: str):
    return await hass.config_entries.flow.async_configure(
        flow_id, {CONF_ADDRESS: address}
    )


def _option_labels(result) -> list[str]:
    selector = result["data_schema"].schema[CONF_PROPERTY_CODE]
    return [option["label"] for option in selector.config["options"]]


async def test_form_shows_on_init(hass: HomeAssistant) -> None:
    result = await _init_flow(hass)

    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "user"
    assert result["errors"] == {}


async def test_search_then_select(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, mock_api
) -> None:
    aioclient_mock.get(SEARCH_URL, json=SEARCH_RESULTS)

    result = await _init_flow(hass)
    result = await _search(hass, result["flow_id"], "Demo street")
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "select"

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_PROPERTY_CODE: PROPERTY_CODE}
    )

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "123 Demo street"
    assert result["data"] == {CONF_PROPERTY_CODE: PROPERTY_CODE}
    assert result["result"].unique_id == PROPERTY_CODE


async def test_search_sends_the_trimmed_address(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    aioclient_mock.get(SEARCH_URL, json=SEARCH_RESULTS)

    result = await _init_flow(hass)
    await _search(hass, result["flow_id"], "  123 Demo street ")

    _, url, _, _ = aioclient_mock.mock_calls[0]
    assert url.query["query[address_i_cont]"] == "123 Demo street"


async def test_matches_are_sorted_by_street_number(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    aioclient_mock.get(SEARCH_URL, json=SEARCH_RESULTS)

    result = await _init_flow(hass)
    result = await _search(hass, result["flow_id"], "Demo street")

    assert _option_labels(result) == [
        "2 Demo street",
        "10 Demo street",
        "123 Demo street",
    ]


async def test_no_results_then_recover(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    aioclient_mock.get(SEARCH_URL, json=[])

    result = await _init_flow(hass)
    result = await _search(hass, result["flow_id"], "Nowhere")
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "user"
    assert result["errors"] == {"base": "no_results"}

    aioclient_mock.clear_requests()
    aioclient_mock.get(SEARCH_URL, json=SEARCH_RESULTS)
    result = await _search(hass, result["flow_id"], "Demo street")
    assert result["step_id"] == "select"


async def test_blank_address_does_not_search(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    result = await _init_flow(hass)
    result = await _search(hass, result["flow_id"], "   ")

    assert result["errors"] == {"base": "no_results"}
    assert aioclient_mock.call_count == 0


async def test_cannot_connect(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    aioclient_mock.get(SEARCH_URL, exc=TimeoutError)

    result = await _init_flow(hass)
    result = await _search(hass, result["flow_id"], "Demo street")

    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "user"
    assert result["errors"] == {"base": "cannot_connect"}


async def test_unexpected_search_response_is_cannot_connect(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    aioclient_mock.get(SEARCH_URL, json={"error": "nope"})

    result = await _init_flow(hass)
    result = await _search(hass, result["flow_id"], "Demo street")

    assert result["errors"] == {"base": "cannot_connect"}


async def test_duplicate_property_aborts(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    aioclient_mock.get(SEARCH_URL, json=SEARCH_RESULTS)
    MockConfigEntry(
        domain=DOMAIN,
        unique_id=PROPERTY_CODE,
        data={CONF_PROPERTY_CODE: PROPERTY_CODE},
    ).add_to_hass(hass)

    result = await _init_flow(hass)
    result = await _search(hass, result["flow_id"], "Demo street")
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_PROPERTY_CODE: PROPERTY_CODE}
    )

    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"
