"""Firmware update entity.

The app's flow is check_upgrade -> confirm_upgrade. confirm_upgrade asks the
device to download and flash new firmware, which is slow and cannot be undone
from Home Assistant, so this entity exists but should be treated with care.
"""
from __future__ import annotations

import logging
from typing import Any

from homeassistant.components.update import UpdateEntity, UpdateEntityFeature
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .coordinator import NottyCoordinator
from .entity import NottyDeviceEntity

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator: NottyCoordinator = hass.data[DOMAIN][entry.entry_id]["coordinator"]
    entities = []
    for kind, devices in coordinator.data.get("by_kind", {}).items():
        for udid in devices:
            entities.append(NottyFirmware(coordinator, kind, udid))
    async_add_entities(entities)


def _first(data: dict[str, Any], *keys: str) -> Any:
    for key in keys:
        value = data.get(key)
        if value not in (None, "", 0):
            return value
    return None


class NottyFirmware(NottyDeviceEntity, UpdateEntity):
    _attr_name = "Firmware"
    _attr_supported_features = UpdateEntityFeature.INSTALL
    _attr_icon = "mdi:chip"

    def __init__(self, coordinator: NottyCoordinator, kind: str, user_device_id: int) -> None:
        super().__init__(coordinator, kind, user_device_id)
        self._attr_unique_id = f"{kind}_{user_device_id}_firmware"

    @property
    def _upgrade(self) -> dict[str, Any]:
        return self.coordinator.data.get("firmware", {}).get(self.user_device_id, {})

    @property
    def installed_version(self) -> str | None:
        dev = self._device
        version = _first(self._upgrade, "src_version") or _first(
            dev, "version", "src_version", "fw_version"
        )
        return str(version) if version is not None else None

    @property
    def latest_version(self) -> str | None:
        version = _first(self._upgrade, "dest_version", "new_version", "version", "latest_version")
        if version is None:
            return self.installed_version
        return str(version)

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        info = self._upgrade
        if not info:
            return None
        return {
            "task_id": info.get("task_id"),
            "task_status": info.get("task_status"),
            "description": info.get("firmware_desc"),
            "modified": info.get("utc_modified"),
        }

    async def async_install(self, version: str | None, backup: bool, **kwargs: Any) -> None:
        _LOGGER.warning(
            "Installing firmware on %s %s (was %s, target %s)",
            self.kind, self.user_device_id, self.installed_version, version,
        )
        await self.coordinator.api.confirm_upgrade(self.user_device_id)
        await self.coordinator.async_request_refresh()
