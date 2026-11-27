"""Binary sensors: cleaning and online, for every device type."""
from __future__ import annotations

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN, LITTER, STATUS_IDLE
from .coordinator import NottyCoordinator
from .entity import NottyDeviceEntity, PetEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator: NottyCoordinator = hass.data[DOMAIN][entry.entry_id]["coordinator"]
    entities: list[BinarySensorEntity] = []
    for kind, devices in coordinator.data.get("by_kind", {}).items():
        for udid in devices:
            entities.append(NottyOnline(coordinator, kind, udid))
            if kind == LITTER:
                entities.append(NottyCleaning(coordinator, udid))
                entities.append(NottyFlag(coordinator, LITTER, udid, "ozone", "Ozone active", "mdi:weather-windy", "switch_ozone"))
                entities.append(NottyFlag(coordinator, LITTER, udid, "voice", "Voice prompts", "mdi:volume-high", "switch_voice"))
                entities.append(NottyFlag(coordinator, LITTER, udid, "led", "LED light", "mdi:led-on", "led"))
                entities.append(NottyFlag(coordinator, LITTER, udid, "litter_flag", "Litter sensor flag", "mdi:information-outline", "switch_litter"))
            else:
                entities.append(NottyFlag(coordinator, kind, udid, "present", "Present", "mdi:check-circle", "present"))
    known_pets: set[int] = set()

    def collect_pets() -> list[BinarySensorEntity]:
        new = []
        for pet in coordinator.data.get("pets", []):
            pid = pet.get("pet_id")
            if pid is None or pid in known_pets:
                continue
            known_pets.add(pid)
            new.append(DefaultPet(coordinator, pid))
        return new

    entities.extend(collect_pets())
    async_add_entities(entities)
    def _add_new_pets() -> None:
        new = collect_pets()
        if new:
            async_add_entities(new)

    coordinator.async_add_listener(_add_new_pets)


class NottyOnline(NottyDeviceEntity, BinarySensorEntity):
    _attr_name = "Online"
    _attr_icon = "mdi:wifi"
    _attr_device_class = BinarySensorDeviceClass.CONNECTIVITY

    def __init__(self, coordinator, kind: str, user_device_id: int) -> None:
        super().__init__(coordinator, kind, user_device_id)
        self._attr_unique_id = f"{kind}_{user_device_id}_online"

    @property
    def is_on(self) -> bool:
        return self._device.get("status_id") == 1


class NottyFlag(NottyDeviceEntity, BinarySensorEntity):
    """Read-only boolean flag reported by the device."""

    def __init__(self, coordinator, kind: str, user_device_id: int, key: str, name: str, icon: str, field: str) -> None:
        super().__init__(coordinator, kind, user_device_id)
        self._field = field
        self._attr_name = name
        self._attr_icon = icon
        self._attr_unique_id = f"{kind}_{user_device_id}_{key}"

    @property
    def is_on(self) -> bool:
        return bool(self._device.get(self._field))


class DefaultPet(PetEntity, BinarySensorEntity):
    _attr_name = "Default pet"
    _attr_icon = "mdi:star"

    def __init__(self, coordinator, pet_id: int) -> None:
        super().__init__(coordinator, pet_id)
        self._attr_unique_id = f"pet_{pet_id}_default"

    @property
    def is_on(self) -> bool:
        return bool(self._pet.get("is_default"))


class NottyCleaning(NottyDeviceEntity, BinarySensorEntity):
    _attr_name = "Cleaning"
    _attr_icon = "mdi:washing-machine"

    def __init__(self, coordinator, user_device_id: int) -> None:
        super().__init__(coordinator, LITTER, user_device_id)
        self._attr_unique_id = f"litter_{user_device_id}_cleaning"

    @property
    def is_on(self) -> bool:
        return self._device.get("status", STATUS_IDLE) != STATUS_IDLE
