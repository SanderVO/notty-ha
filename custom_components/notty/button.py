"""Buttons: reset weight, sterilize, feed one portion."""
from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN, FEEDER, LITTER, WATER
from .coordinator import NottyCoordinator
from .entity import NottyDeviceEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator: NottyCoordinator = hass.data[DOMAIN][entry.entry_id]["coordinator"]
    by_kind = coordinator.data.get("by_kind", {})
    entities: list[ButtonEntity] = [
        ResetWeightButton(coordinator, udid) for udid in by_kind.get(LITTER, {})
    ]
    entities += [SterilizeButton(coordinator, udid) for udid in by_kind.get(WATER, {})]
    entities += [FeedButton(coordinator, udid) for udid in by_kind.get(FEEDER, {})]
    async_add_entities(entities)


class ResetWeightButton(NottyDeviceEntity, ButtonEntity):
    _attr_name = "Reset weight sensor"
    _attr_icon = "mdi:scale-balance"

    def __init__(self, coordinator, user_device_id: int) -> None:
        super().__init__(coordinator, LITTER, user_device_id)
        self._attr_unique_id = f"litter_{user_device_id}_reset_weight"

    async def async_press(self) -> None:
        await self.coordinator.api.reset_weight(self.user_device_id)
        await self.coordinator.async_request_refresh()


class SterilizeButton(NottyDeviceEntity, ButtonEntity):
    _attr_name = "Sterilize"
    _attr_icon = "mdi:lightbulb-on-outline"

    def __init__(self, coordinator, user_device_id: int) -> None:
        super().__init__(coordinator, WATER, user_device_id)
        self._attr_unique_id = f"water_{user_device_id}_sterilize"

    async def async_press(self) -> None:
        await self.coordinator.api.sterilize(self.user_device_id)
        await self.coordinator.async_request_refresh()


class FeedButton(NottyDeviceEntity, ButtonEntity):
    _attr_name = "Feed one portion"
    _attr_icon = "mdi:food-variant"

    def __init__(self, coordinator, user_device_id: int) -> None:
        super().__init__(coordinator, FEEDER, user_device_id)
        self._attr_unique_id = f"feeder_{user_device_id}_feed_one"

    async def async_press(self) -> None:
        portions = int(self._device.get("qty") or 1) or 1
        await self.coordinator.api.feed(self.user_device_id, portions)
        await self.coordinator.async_request_refresh()
