"""Config flow for Maribyrnong Bins."""

from __future__ import annotations

import re
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    SelectOptionDict,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
)

from .api import (
    CannotConnect,
    InvalidResponse,
    PropertyMatch,
    async_search_properties,
)
from .const import CONF_ADDRESS, CONF_PROPERTY_CODE, DOMAIN


def _natural_key(match: PropertyMatch) -> list[str | int]:
    """Sort "2 Alma St" before "10 Alma St"."""
    return [
        int(part) if part.isdigit() else part.lower()
        for part in re.split(r"(\d+)", match.address)
    ]


class MaribyrnongBinsConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Maribyrnong Bins."""

    VERSION = 1

    def __init__(self) -> None:
        self._matches: list[PropertyMatch] = []

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Search the council for the user's address."""
        errors: dict[str, str] = {}

        if user_input is not None:
            query = user_input[CONF_ADDRESS].strip()
            try:
                matches = (
                    await async_search_properties(
                        async_get_clientsession(self.hass), query
                    )
                    if query
                    else []
                )
            except (CannotConnect, InvalidResponse):
                errors["base"] = "cannot_connect"
            else:
                if matches:
                    self._matches = sorted(matches, key=_natural_key)
                    return await self.async_step_select()
                errors["base"] = "no_results"

        return self.async_show_form(
            step_id="user",
            data_schema=self.add_suggested_values_to_schema(
                vol.Schema({vol.Required(CONF_ADDRESS): str}), user_input
            ),
            errors=errors,
        )

    async def async_step_select(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Choose which of the matching addresses is theirs."""
        if user_input is not None:
            property_code = user_input[CONF_PROPERTY_CODE]
            await self.async_set_unique_id(property_code)
            self._abort_if_unique_id_configured()

            address = next(
                m.address for m in self._matches if m.property_code == property_code
            )
            return self.async_create_entry(
                title=address, data={CONF_PROPERTY_CODE: property_code}
            )

        return self.async_show_form(
            step_id="select",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_PROPERTY_CODE): SelectSelector(
                        SelectSelectorConfig(
                            options=[
                                SelectOptionDict(
                                    value=m.property_code, label=m.address
                                )
                                for m in self._matches
                            ],
                            mode=SelectSelectorMode.DROPDOWN,
                        )
                    )
                }
            ),
        )
