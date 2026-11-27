"""Coordinator: one poll for every device type, pets and messages."""
from __future__ import annotations

import logging
from datetime import timedelta
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import NottyApi, NottyAuthError, NottyError
from .const import DEFAULT_SCAN_INTERVAL, DEVICE_KINDS, DOMAIN, FEEDER, LITTER, WATER

_LOGGER = logging.getLogger(__name__)


class NottyCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    def __init__(self, hass: HomeAssistant, api: NottyApi, interval: timedelta | None = None) -> None:
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            update_interval=interval or DEFAULT_SCAN_INTERVAL,
        )
        self.api = api

    async def _async_update_data(self) -> dict[str, Any]:
        try:
            devices = await self.api.get_devices()
            data: dict[str, Any] = {
                "devices": devices,
                "by_kind": {LITTER: {}, WATER: {}, FEEDER: {}},
                "pets": [],
                "unread": 0,
                "latest_message": None,
                "firmware": {},
                "plans": {},
                "shared": {},
                "daily": {},
                "memos": {},
            }

            for device in devices:
                kind = DEVICE_KINDS.get(device.get("device_id"))
                if not kind:
                    continue
                udid = device["user_device_id"]
                try:
                    state = await self.api.get_device_state(kind, udid)
                except NottyError as exc:
                    _LOGGER.debug("state for %s/%s failed: %s", kind, udid, exc)
                    state = {}
                data["by_kind"][kind][udid] = {**device, **state}
                try:
                    data["firmware"][udid] = await self.api.check_firmware(udid)
                except NottyError as exc:
                    _LOGGER.debug("firmware check for %s failed: %s", udid, exc)
                try:
                    data["plans"][(kind, udid)] = await self.api.get_plans(kind, udid)
                except NottyError as exc:
                    _LOGGER.debug("plans for %s/%s failed: %s", kind, udid, exc)
                    data["plans"][(kind, udid)] = []
                try:
                    users = await self.api.get_associated_users(udid)
                    data["shared"][udid] = len(users.get("shareds") or [])
                except NottyError:
                    pass
                try:
                    data["daily"][udid] = await self.api.get_daily_event_counts(udid)
                except NottyError:
                    data["daily"][udid] = []

            data["pets"] = await self.api.get_pets()
            for pet in data["pets"]:
                try:
                    data["memos"][pet["pet_id"]] = await self.api.get_pet_memos(pet["pet_id"])
                except (NottyError, KeyError):
                    data["memos"][pet["pet_id"]] = []
            try:
                data["unread"] = await self.api.get_unread_count()
                messages = await self.api.get_messages()
                data["latest_message"] = messages[0] if messages else None
            except NottyError:
                pass
            return data
        except NottyAuthError as exc:
            raise ConfigEntryAuthFailed(f"authentication failed: {exc}") from exc
        except NottyError as exc:
            raise UpdateFailed(str(exc)) from exc
