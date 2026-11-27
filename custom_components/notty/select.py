"""Select: litter box cleaning mode."""
from __future__ import annotations

from homeassistant.components.select import SelectEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN, LITTER, LITTER_MODES
from .coordinator import NottyCoordinator
from .entity import NottyDeviceEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator: NottyCoordinator = hass.data[DOMAIN][entry.entry_id]["coordinator"]
    async_add_entities(
        [NottyLitterMode(coordinator, udid) for udid in coordinator.data.get("by_kind", {}).get(LITTER, {})]
    )


class NottyLitterMode(NottyDeviceEntity, SelectEntity):
    _attr_name = "Mode"
    _attr_icon = "mdi:robot-vacuum"
    _attr_options = list(LITTER_MODES.values())

    def __init__(self, coordinator: NottyCoordinator, user_device_id: int) -> None:
        super().__init__(coordinator, LITTER, user_device_id)
        self._attr_unique_id = f"litter_{user_device_id}_mode_select"

    @property
    def current_option(self) -> str | None:
        return LITTER_MODES.get(self._device.get("mode"))

    async def async_select_option(self, option: str) -> None:
        for value, label in LITTER_MODES.items():
            if label == option:
                await self.coordinator.api.set_mode(self.user_device_id, value)
                await self.coordinator.async_request_refresh()
                return
