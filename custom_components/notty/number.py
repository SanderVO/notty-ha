"""Numbers: auto-clean delay, litter lifespan, waste-bag cycle."""
from __future__ import annotations

from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN, LITTER
from .coordinator import NottyCoordinator
from .entity import NottyDeviceEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator: NottyCoordinator = hass.data[DOMAIN][entry.entry_id]["coordinator"]
    entities = []
    for udid in coordinator.data.get("by_kind", {}).get(LITTER, {}):
        entities.append(NottyAutoDelay(coordinator, udid))
        entities.append(NottyLitterDays(coordinator, udid))
        entities.append(NottyBagCycle(coordinator, udid))
    async_add_entities(entities)


class NottyAutoDelay(NottyDeviceEntity, NumberEntity):
    _attr_name = "Auto-clean delay"
    _attr_icon = "mdi:timer-outline"
    _attr_native_min_value = 0
    _attr_native_max_value = 60
    _attr_native_step = 1
    _attr_native_unit_of_measurement = "min"
    _attr_mode = NumberMode.BOX

    def __init__(self, coordinator: NottyCoordinator, user_device_id: int) -> None:
        super().__init__(coordinator, LITTER, user_device_id)
        self._attr_unique_id = f"litter_{user_device_id}_auto_delay"

    @property
    def native_value(self) -> float | None:
        value = self._device.get("auto_delay")
        return float(value) if value is not None else None

    async def async_set_native_value(self, value: float) -> None:
        await self.coordinator.api.set_auto_delay(self.user_device_id, int(value))
        await self.coordinator.async_request_refresh()


class NottyLitterDays(NottyDeviceEntity, NumberEntity):
    _attr_name = "Litter lifespan"
    _attr_icon = "mdi:calendar-clock"
    _attr_native_min_value = 5
    _attr_native_max_value = 30
    _attr_native_step = 1
    _attr_native_unit_of_measurement = "d"
    _attr_mode = NumberMode.BOX

    def __init__(self, coordinator: NottyCoordinator, user_device_id: int) -> None:
        super().__init__(coordinator, LITTER, user_device_id)
        self._attr_unique_id = f"litter_{user_device_id}_litter_days"

    @property
    def native_value(self) -> float | None:
        value = self._device.get("default_remaining_days")
        return float(value) if value is not None else None

    async def async_set_native_value(self, value: float) -> None:
        await self.coordinator.api.set_litter_cycle(self.user_device_id, int(value))
        await self.coordinator.async_request_refresh()


class NottyBagCycle(NottyDeviceEntity, NumberEntity):
    _attr_name = "Waste bag cycle"
    _attr_icon = "mdi:delete-clock"
    _attr_native_min_value = 1
    _attr_native_max_value = 30
    _attr_native_step = 1
    _attr_native_unit_of_measurement = "d"
    _attr_mode = NumberMode.BOX

    def __init__(self, coordinator: NottyCoordinator, user_device_id: int) -> None:
        super().__init__(coordinator, LITTER, user_device_id)
        self._attr_unique_id = f"litter_{user_device_id}_bag_cycle"

    @property
    def native_value(self) -> float | None:
        value = self._device.get("garbage_bag_cycle_time")
        return float(value) if value is not None else None

    async def async_set_native_value(self, value: float) -> None:
        await self.coordinator.api.set_bag_cycle(self.user_device_id, int(value))
        await self.coordinator.async_request_refresh()
