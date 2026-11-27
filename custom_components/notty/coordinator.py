"""Coordinator: one poll for every device type, pets and messages."""
from __future__ import annotations

import logging
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .api import NottyApi, NottyAuthError, NottyError
from .const import DEFAULT_SCAN_INTERVAL, DEVICE_KINDS, DOMAIN, FEEDER, LITTER, WATER

_LOGGER = logging.getLogger(__name__)

# The vendor stamps event times in its own timezone. Confirmed by the live
# timestamps and by the notes in the reference implementation: a cleaning at
# 17:50 Amsterdam arrives as 00:50 the next day.
SERVER_TIME_ZONE = "Asia/Shanghai"


def _zone(name: str) -> ZoneInfo:
    try:
        return ZoneInfo(name)
    except Exception:  # noqa: BLE001 - unknown zone names should not break polling
        return ZoneInfo("UTC")


def _normalise_events(state: dict, target_name: str, now: datetime) -> None:
    """Add local_date/local_time to every event.

    Timestamps that land in the future cannot be device-local, so they are
    re-interpreted in the vendor's timezone.
    """
    target = _zone(target_name)
    server = _zone(SERVER_TIME_ZONE)
    for event in state.get("events") or []:
        date_value, time_value = event.get("date"), event.get("time")
        if not date_value or not time_value:
            continue
        try:
            naive = datetime.strptime(f"{date_value} {time_value}", "%Y-%m-%d %H:%M")
        except ValueError:
            continue
        event["raw_date"], event["raw_time"] = date_value, time_value
        local = naive.replace(tzinfo=target)
        if local > now + timedelta(minutes=2):
            local = naive.replace(tzinfo=server).astimezone(target)
            event["time_converted_from"] = SERVER_TIME_ZONE
        event["local_date"] = local.strftime("%Y-%m-%d")
        event["local_time"] = local.strftime("%H:%M")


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
                "pet_visits": {},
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
                _normalise_events(state, self.hass.config.time_zone, dt_util.now())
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
            try:
                messages = await self.api.get_messages(1, 30)
            except NottyError:
                messages = []
            data["messages"] = messages
            data["latest_message"] = messages[0] if messages else None
            data["pet_visits"] = {
                pet.get("pet_id"): [
                    msg for msg in messages
                    if pet.get("name")
                    and str(pet["name"]).lower() in str(msg.get("sub_title", "")).lower()
                ]
                for pet in data["pets"]
            }
            for pet in data["pets"]:
                try:
                    data["memos"][pet["pet_id"]] = await self.api.get_pet_memos(pet["pet_id"])
                except (NottyError, KeyError):
                    data["memos"][pet["pet_id"]] = []
            try:
                data["unread"] = await self.api.get_unread_count()
            except NottyError:
                pass
            return data
        except NottyAuthError as exc:
            raise ConfigEntryAuthFailed(f"authentication failed: {exc}") from exc
        except NottyError as exc:
            raise UpdateFailed(str(exc)) from exc
