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
    for udid in by_kind.get(LITTER, {}):
        entities += [
            LitterActionButton(coordinator, udid, "clean", "Clean now", "mdi:play-circle",
                               lambda api: api.clean(udid)),
            LitterActionButton(coordinator, udid, "empty", "Empty litter", "mdi:delete-empty",
                               lambda api: api.empty(udid)),
            LitterActionButton(coordinator, udid, "level", "Level litter", "mdi:format-align-middle",
                               lambda api: api.level_litter(udid)),
            LitterActionButton(coordinator, udid, "reset_litter_remind", "Reset litter reminder",
                               "mdi:calendar-refresh", None),
            LitterActionButton(coordinator, udid, "reset_bag_remind", "Reset waste bag reminder",
                               "mdi:delete-refresh", None),
            LitterActionButton(coordinator, udid, "horizontal_calibration", "Horizontal calibration",
                               "mdi:axis-x-rotate-clockwise", lambda api: api.horizontal_calibration(udid)),
        ]
    entities += [SterilizeButton(coordinator, udid) for udid in by_kind.get(WATER, {})]
    entities += [FeedButton(coordinator, udid) for udid in by_kind.get(FEEDER, {})]
    async_add_entities(entities)


class LitterActionButton(NottyDeviceEntity, ButtonEntity):
    def __init__(self, coordinator, user_device_id: int, key: str, name: str, icon: str, action) -> None:
        super().__init__(coordinator, LITTER, user_device_id)
        self._key = key
        self._action = action
        self._attr_name = name
        self._attr_icon = icon
        self._attr_unique_id = f"litter_{user_device_id}_{key}"

    async def async_press(self) -> None:
        if self._action is not None:
            await self._action(self.coordinator.api)
        elif self._key == "reset_litter_remind":
            days = int(self._device.get("default_remaining_days") or 20)
            await self.coordinator.api.reset_litter_reminder(self.user_device_id, days)
        elif self._key == "reset_bag_remind":
            days = int(self._device.get("garbage_bag_cycle_time") or 7)
            await self.coordinator.api.reset_bag_reminder(self.user_device_id, days)
        await self.coordinator.async_request_refresh()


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
