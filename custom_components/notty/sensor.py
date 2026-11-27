"""Sensors for every device type, each pet, and the account."""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN, FEEDER, LITTER, LITTER_MODES, NAME, STATUS_LABELS, WATER
from .coordinator import SERVER_TIME_ZONE as COORDINATOR_SERVER_TZ
from .coordinator import NottyCoordinator, _zone
from .entity import NottyDeviceEntity, PetEntity


@dataclass(frozen=True, kw_only=True)
class DeviceSensorDescription(SensorEntityDescription):
    value_fn: Callable[[dict[str, Any]], Any]


def _last_event(dev: dict[str, Any]) -> dict[str, Any]:
    events = dev.get("events") or []
    return events[0] if events else {}


LITTER_SENSORS: tuple[DeviceSensorDescription, ...] = (
    DeviceSensorDescription(
        key="mode", name="Mode", icon="mdi:robot-vacuum",
        value_fn=lambda d: LITTER_MODES.get(d.get("mode"), d.get("mode")),
    ),
    DeviceSensorDescription(
        key="status", name="Status", icon="mdi:state-machine",
        value_fn=lambda d: STATUS_LABELS.get(d.get("status"), f"Status {d.get('status')}"),
    ),
    DeviceSensorDescription(
        key="today_clean_count", name="Cleanings today", icon="mdi:counter",
        state_class=SensorStateClass.TOTAL_INCREASING,
        value_fn=lambda d: d.get("today_clean_count"),
    ),
    DeviceSensorDescription(
        key="toilet_count", name="Total visits", icon="mdi:cat",
        state_class=SensorStateClass.TOTAL_INCREASING,
        value_fn=lambda d: d.get("toilet_count"),
    ),
    DeviceSensorDescription(
        key="remaining_days", name="Litter days left", icon="mdi:calendar-clock",
        native_unit_of_measurement="d", state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda d: d.get("remaining_days"),
    ),
    DeviceSensorDescription(
        key="garbage_bag_remaining_days", name="Waste bag days left",
        icon="mdi:delete-clock", native_unit_of_measurement="d",
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda d: d.get("garbage_bag_remaining_days"),
    ),
    DeviceSensorDescription(
        key="auto_delay", name="Auto-clean delay", icon="mdi:timer-outline",
        native_unit_of_measurement="min", state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda d: d.get("auto_delay"),
    ),
    DeviceSensorDescription(
        key="dnd_begin", name="Do-not-disturb start", icon="mdi:weather-night",
        value_fn=lambda d: d.get("dnd_begin_time"),
    ),
    DeviceSensorDescription(
        key="dnd_end", name="Do-not-disturb end", icon="mdi:weather-sunset-up",
        value_fn=lambda d: d.get("dnd_end_time"),
    ),
    DeviceSensorDescription(
        key="last_event", name="Last event", icon="mdi:history",
        value_fn=lambda d: _last_event(d).get("event"),
    ),
    DeviceSensorDescription(
        key="last_event_time", name="Last event time", icon="mdi:clock-outline",
        value_fn=lambda d: " ".join(
            filter(None, (_last_event(d).get("local_date"), _last_event(d).get("local_time")))
        ) or None,
    ),
    DeviceSensorDescription(
        key="litter_cd", name="Litter countdown (raw)", icon="mdi:information-outline",
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda d: d.get("litter_cd"),
    ),
)

FEEDER_SENSORS: tuple[DeviceSensorDescription, ...] = (
    DeviceSensorDescription(
        key="qty", name="Portion size", icon="mdi:food-variant",
        native_unit_of_measurement="g", state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda d: d.get("qty"),
    ),
    DeviceSensorDescription(
        key="plan_qty", name="Planned portions", icon="mdi:calendar-check",
        value_fn=lambda d: d.get("plan_qty"),
    ),
    DeviceSensorDescription(
        key="remaining_days", name="Desiccant days left", icon="mdi:water-off",
        native_unit_of_measurement="d", state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda d: d.get("remaining_days"),
    ),
    DeviceSensorDescription(
        key="power", name="Battery level", icon="mdi:battery",
        native_unit_of_measurement="%", device_class=SensorDeviceClass.BATTERY,
        state_class=SensorStateClass.MEASUREMENT, value_fn=lambda d: d.get("power"),
    ),
    DeviceSensorDescription(
        key="last_event", name="Last event", icon="mdi:history",
        value_fn=lambda d: _last_event(d).get("event"),
    ),
)

WATER_SENSORS: tuple[DeviceSensorDescription, ...] = (
    DeviceSensorDescription(
        key="mode", name="Mode", icon="mdi:water-pump",
        value_fn=lambda d: d.get("mode"),
    ),
    DeviceSensorDescription(
        key="remaining_days", name="Filter days left", icon="mdi:air-filter",
        native_unit_of_measurement="d", state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda d: d.get("remaining_days"),
    ),
    DeviceSensorDescription(
        key="today_drink_count", name="Drinks today", icon="mdi:cup-water",
        state_class=SensorStateClass.TOTAL_INCREASING,
        value_fn=lambda d: d.get("today_drink_count"),
    ),
    DeviceSensorDescription(
        key="today_drink_duration", name="Time drinking today",
        icon="mdi:timer", native_unit_of_measurement="s",
        device_class=SensorDeviceClass.DURATION,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda d: d.get("today_drink_duration"),
    ),
    DeviceSensorDescription(
        key="last_event", name="Last event", icon="mdi:history",
        value_fn=lambda d: _last_event(d).get("event"),
    ),
)

SENSOR_SETS = {LITTER: LITTER_SENSORS, FEEDER: FEEDER_SENSORS, WATER: WATER_SENSORS}

# key, name, unit, icon, field, device_class, state_class
PET_SENSORS = (
    ("weight", "Weight", "kg", "mdi:weight-kilogram", "today_weight",
     SensorDeviceClass.WEIGHT, SensorStateClass.MEASUREMENT),
    ("weight_yesterday", "Weight yesterday", "kg", "mdi:weight-kilogram", "yesterday_weight",
     SensorDeviceClass.WEIGHT, SensorStateClass.MEASUREMENT),
    ("weight_change", "Weight change", None, "mdi:delta", "diff_weight_str", None, None),
    ("visits_today", "Visits today", None, "mdi:cat", "today_wc_count",
     None, SensorStateClass.TOTAL_INCREASING),
    ("visits_yesterday", "Visits yesterday", None, "mdi:cat", "yesterday_wc_count", None, None),
    ("time_in_box", "Time in box today", "s", "mdi:timer", "today_wc_duration",
     SensorDeviceClass.DURATION, SensorStateClass.MEASUREMENT),
    ("sex", "Sex", None, "mdi:gender-male-female", "sex_name", None, None),
    ("age", "Age", None, "mdi:cake", "age", None, None),
    ("birthday", "Birthday", None, "mdi:calendar-heart", "birthday", None, None),
    ("collar_id", "Collar id", None, "mdi:tag", "collar_id",
     None, None),
)


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator: NottyCoordinator = hass.data[DOMAIN][entry.entry_id]["coordinator"]
    entities: list[SensorEntity] = []

    for kind, descriptions in SENSOR_SETS.items():
        for udid in coordinator.data.get("by_kind", {}).get(kind, {}):
            for description in descriptions:
                entities.append(DeviceSensor(coordinator, kind, udid, description))
            entities.append(SharedUsersSensor(coordinator, kind, udid))
            entities.append(DeviceIdSensor(coordinator, kind, udid))
            entities.append(DailyEventsSensor(coordinator, kind, udid))

    known_pets: set[int] = set()

    def collect_pets() -> list[SensorEntity]:
        new: list[SensorEntity] = []
        for pet in coordinator.data.get("pets", []):
            pet_id = pet.get("pet_id")
            if pet_id is None or pet_id in known_pets:
                continue
            known_pets.add(pet_id)
            for key, name, unit, icon, field, device_class, state_class in PET_SENSORS:
                new.append(
                    PetSensor(coordinator, pet_id, key, name, unit, icon, field, device_class, state_class)
                )
            new.append(PetMemosSensor(coordinator, pet_id))
            new.append(PetLastVisitSensor(coordinator, pet_id))
            new.append(PetIdSensor(coordinator, pet_id))
        return new

    entities.extend(collect_pets())
    entities.append(AccountUnreadSensor(coordinator))
    entities.append(AccountLastMessageSensor(coordinator))
    async_add_entities(entities)

    def _add_new_pets() -> None:
        new = collect_pets()
        if new:
            async_add_entities(new)

    coordinator.async_add_listener(_add_new_pets)


class DeviceSensor(NottyDeviceEntity, SensorEntity):
    entity_description: DeviceSensorDescription

    def __init__(self, coordinator, kind: str, user_device_id: int, description) -> None:
        super().__init__(coordinator, kind, user_device_id)
        self.entity_description = description
        self._attr_unique_id = f"{kind}_{user_device_id}_{description.key}"

    @property
    def native_value(self):
        return self.entity_description.value_fn(self._device)

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        if self.entity_description.key != "last_event":
            return None
        events = (self._device.get("events") or [])[:10]
        if not events:
            return None
        return {
            "recent_events": events,
            "raw_time": f"{events[0].get('raw_date')} {events[0].get('raw_time')}".strip(),
            "converted_from": events[0].get("time_converted_from"),
        }


class PetSensor(PetEntity, SensorEntity):
    def __init__(self, coordinator, pet_id: int, key: str, name: str, unit, icon: str,
                 field: str, device_class, state_class) -> None:
        super().__init__(coordinator, pet_id)
        self._field = field
        self._attr_unique_id = f"pet_{pet_id}_{key}"
        self._attr_name = name
        self._attr_icon = icon
        if unit:
            self._attr_native_unit_of_measurement = unit
        if device_class:
            self._attr_device_class = device_class
        if state_class:
            self._attr_state_class = state_class

    @property
    def native_value(self):
        if self._field in ("today_wc_count", "yesterday_wc_count", "today_wc_duration"):
            counts = self.coordinator.data.get("pet_visit_counts", {}).get(self.pet_id)
            if counts:
                key = {
                    "today_wc_count": "today",
                    "yesterday_wc_count": "yesterday",
                    "today_wc_duration": "seconds_today",
                }[self._field]
                return counts.get(key)
        return self._pet.get(self._field)

    @property
    def extra_state_attributes(self):
        if self._field not in ("today_wc_count", "yesterday_wc_count", "today_wc_duration"):
            return None
        counts = self.coordinator.data.get("pet_visit_counts", {}).get(self.pet_id)
        return {"source": counts.get("source")} if counts else None


def _memo_text(memo: dict) -> str | None:
    for key in ("content", "memo", "text", "note", "memo_content", "title"):
        value = memo.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
    return None


class PetMemosSensor(PetEntity, SensorEntity):
    """Shows the newest memo as text; all of them live in the attributes."""

    _attr_name = "Memo"
    _attr_icon = "mdi:note-text"

    def __init__(self, coordinator, pet_id: int) -> None:
        super().__init__(coordinator, pet_id)
        self._attr_unique_id = f"pet_{pet_id}_memos"

    @property
    def _memos(self) -> list[dict]:
        return self.coordinator.data.get("memos", {}).get(self.pet_id, []) or []

    @property
    def native_value(self):
        for memo in self._memos:
            text = _memo_text(memo)
            if text:
                return text
        return None

    @property
    def extra_state_attributes(self):
        if not self._memos:
            return None
        return {
            "count": len(self._memos),
            "memos": [
                {
                    "text": _memo_text(memo),
                    "date": memo.get("date_created") or memo.get("date") or memo.get("created_at"),
                }
                for memo in self._memos[:10]
            ],
        }


class PetLastVisitSensor(PetEntity, SensorEntity):
    """Latest litter box visit for this pet, built from the notification feed.

    State changes on every visit, which is what makes the visits show up in the
    pet device's Activity tab.
    """

    _attr_name = "Last visit"
    _attr_icon = "mdi:cat"

    def __init__(self, coordinator, pet_id: int) -> None:
        super().__init__(coordinator, pet_id)
        self._attr_unique_id = f"pet_{pet_id}_last_visit"

    @property
    def _visits(self) -> list[dict]:
        return self.coordinator.data.get("pet_visits", {}).get(self.pet_id, []) or []

    @property
    def native_value(self):
        if not self._visits:
            return None
        visit = self._visits[0]
        return visit.get("local_when") or visit.get("date_created")

    @property
    def extra_state_attributes(self):
        if not self._visits:
            return None
        return {
            "recent": [
                {
                    "when": v.get("local_when") or v.get("date_created"),
                    "event": v.get("sub_title") or v.get("title"),
                    "type": v.get("message_type_name"),
                }
                for v in self._visits[:10]
            ]
        }


class PetIdSensor(PetEntity, SensorEntity):
    _attr_name = "Pet id"
    _attr_icon = "mdi:identifier"
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coordinator, pet_id: int) -> None:
        super().__init__(coordinator, pet_id)
        self._attr_unique_id = f"pet_{pet_id}_pet_id"

    @property
    def native_value(self):
        return self.pet_id


class DailyEventsSensor(NottyDeviceEntity, SensorEntity):
    """Event count per day, from the vendor's own aggregation."""

    _attr_name = "Events today"
    _attr_icon = "mdi:calendar-today"
    _attr_state_class = SensorStateClass.TOTAL_INCREASING

    def __init__(self, coordinator, kind: str, user_device_id: int) -> None:
        super().__init__(coordinator, kind, user_device_id)
        self._attr_unique_id = f"{kind}_{user_device_id}_events_today"

    @property
    def _series(self) -> list[dict]:
        return self.coordinator.data.get("daily", {}).get(self.user_device_id, []) or []

    @property
    def native_value(self):
        # Buckets are server days (Asia/Shanghai), so look up "now" in that zone.
        now = dt_util.now(_zone(COORDINATOR_SERVER_TZ))
        for row in self._series:
            if (row.get("year"), row.get("month"), row.get("day")) == (
                now.year, now.month, now.day
            ):
                return row.get("count")
        return 0

    @property
    def extra_state_attributes(self):
        if not self._series:
            return None
        return {"daily": self._series, "bucket_timezone": COORDINATOR_SERVER_TZ}


class DeviceIdSensor(NottyDeviceEntity, SensorEntity):
    _attr_name = "Device id"
    _attr_icon = "mdi:identifier"
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coordinator, kind: str, user_device_id: int) -> None:
        super().__init__(coordinator, kind, user_device_id)
        self._attr_unique_id = f"{kind}_{user_device_id}_udid"

    @property
    def native_value(self):
        return self.user_device_id


class SharedUsersSensor(NottyDeviceEntity, SensorEntity):
    _attr_name = "Shared with"
    _attr_icon = "mdi:account-multiple"
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coordinator, kind: str, user_device_id: int) -> None:
        super().__init__(coordinator, kind, user_device_id)
        self._attr_unique_id = f"{kind}_{user_device_id}_shared_users"

    @property
    def native_value(self):
        return self.coordinator.data.get("shared", {}).get(self.user_device_id)


class AccountUnreadSensor(CoordinatorEntity[NottyCoordinator], SensorEntity):
    _attr_has_entity_name = True
    _attr_name = "Unread messages"
    _attr_icon = "mdi:bell-badge"
    _attr_unique_id = "notty_account_unread"

    def __init__(self, coordinator: NottyCoordinator) -> None:
        super().__init__(coordinator)

    @property
    def device_info(self):
        return {
            "identifiers": {(DOMAIN, "account")},
            "manufacturer": "Notty",
            "name": NAME,
            "model": "Cloud account",
        }

    @property
    def native_value(self):
        return self.coordinator.data.get("unread", 0)


class AccountLastMessageSensor(CoordinatorEntity[NottyCoordinator], SensorEntity):
    _attr_has_entity_name = True
    _attr_name = "Last message"
    _attr_icon = "mdi:message-text"
    _attr_unique_id = "notty_account_last_message"

    def __init__(self, coordinator: NottyCoordinator) -> None:
        super().__init__(coordinator)

    @property
    def device_info(self):
        return {
            "identifiers": {(DOMAIN, "account")},
            "manufacturer": "Notty",
            "name": NAME,
            "model": "Cloud account",
        }

    @property
    def native_value(self):
        msg = self.coordinator.data.get("latest_message") or {}
        return msg.get("sub_title") or msg.get("title") or msg.get("message")
