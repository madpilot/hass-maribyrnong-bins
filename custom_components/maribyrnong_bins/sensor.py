"""Sensor for the next Maribyrnong bin day."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from homeassistant.components.sensor import SensorEntity
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.event import async_track_time_change
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.util import dt as dt_util

from .const import CONF_PROPERTY_CODE, DOMAIN
from .coordinator import MaribyrnongBinsConfigEntry, MaribyrnongBinsCoordinator
from .schedule import BinDay, next_bin_day


async def async_setup_entry(
    hass: HomeAssistant,
    entry: MaribyrnongBinsConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the bin day sensor."""
    async_add_entities([BinDaySensor(entry.runtime_data, entry)])


class BinDaySensor(CoordinatorEntity[MaribyrnongBinsCoordinator], SensorEntity):
    """Which bins to put out, and when."""

    _attr_has_entity_name = True
    _attr_translation_key = "bin_day"

    def __init__(
        self,
        coordinator: MaribyrnongBinsCoordinator,
        entry: MaribyrnongBinsConfigEntry,
    ) -> None:
        super().__init__(coordinator)
        property_code = entry.data[CONF_PROPERTY_CODE]
        self._attr_unique_id = f"{property_code}_bin_day"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, property_code)},
            name=entry.title,
            manufacturer="Maribyrnong City Council",
            entry_type=DeviceEntryType.SERVICE,
        )

    async def async_added_to_hass(self) -> None:
        """Refresh the state each midnight, as "Tonight" and "Today" roll over."""
        await super().async_added_to_hass()
        self.async_on_remove(
            async_track_time_change(
                self.hass, self._handle_midnight, hour=0, minute=0, second=1
            )
        )

    @callback
    def _handle_midnight(self, _now: datetime) -> None:
        self.async_write_ha_state()

    @property
    def _bin_day(self) -> BinDay | None:
        return next_bin_day(self.coordinator.data, dt_util.now().date())

    @property
    def native_value(self) -> str | None:
        """Return e.g. "Tonight: Organic"."""
        return bin_day.description if (bin_day := self._bin_day) else None

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """Return the details behind the state."""
        if not (bin_day := self._bin_day):
            return None
        return {
            "description": bin_day.description,
            "today": bin_day.today,
            "bins_out": bin_day.bins_out,
            "day": bin_day.day,
            "bins": list(bin_day.bins),
        }
