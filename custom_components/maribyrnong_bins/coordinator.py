"""DataUpdateCoordinator for Maribyrnong Bins."""

from __future__ import annotations

import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .api import MaribyrnongBinsClient, MaribyrnongBinsError, Schedule
from .const import DOMAIN, FETCH_DAYS, UPDATE_INTERVAL

_LOGGER = logging.getLogger(__name__)

type MaribyrnongBinsConfigEntry = ConfigEntry[MaribyrnongBinsCoordinator]


class MaribyrnongBinsCoordinator(DataUpdateCoordinator[Schedule]):
    """Fetch the bin schedule for a property."""

    config_entry: MaribyrnongBinsConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        config_entry: MaribyrnongBinsConfigEntry,
        client: MaribyrnongBinsClient,
    ) -> None:
        super().__init__(
            hass,
            _LOGGER,
            config_entry=config_entry,
            name=DOMAIN,
            update_interval=UPDATE_INTERVAL,
        )
        self.client = client

    async def _async_update_data(self) -> Schedule:
        try:
            return await self.client.async_get_schedule(
                dt_util.now().date(), FETCH_DAYS
            )
        except MaribyrnongBinsError as err:
            raise UpdateFailed(f"Error fetching bin schedule: {err}") from err
