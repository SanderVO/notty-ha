"""Switches: device settings plus one switch per schedule entry."""
from __future__ import annotations

from homeassistant.components.switch import SwitchEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN, FEEDER, LITTER, WATER
from .coordinator import NottyCoordinator
from .entity import NottyDeviceEntity

# kind, key, name, icon, state field
SWITCHES = (
    (LITTER, "dnd", "Do not disturb", "mdi:weather-night", "switch_dnd"),
    (LITTER, "key_lock", "Panel lock", "mdi:lock", "switch_key"),
    (LITTER, "litter_remind", "Litter reminder", "mdi:bell", "open_litter_remind"),
    (LITTER, "bag_remind", "Waste bag reminder", "mdi:delete-alert", "open_garbagebag_remind"),
    (FEEDER, "lock", "Panel lock", "mdi:lock", "lock"),
    (FEEDER, "desiccant_remind", "Desiccant reminder", "mdi:water-off", "open_filter_remind"),
    (WATER, "uvc", "UV sterilisation", "mdi:lightbulb-on", "uvc_switch"),
    (WATER, "filter_remind", "Filter reminder", "mdi:air-filter", "open_filter_remind"),
)


def plan_id(plan: dict) -> int | None:
    for key in ("plan_id", "id", "task_id"):
        if plan.get(key) is not None:
            return int(plan[key])
    return None


def plan_time(plan: dict) -> str:
    for key in ("time", "plan_time", "start_time", "utc_create"):
        if plan.get(key):
            return str(plan[key])
    return "schedule"


def plan_enabled(plan: dict) -> bool:
    for key in ("is_open", "open", "switch", "enable", "status", "task_status"):
        if key in plan:
            return bool(plan[key])
    return True


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator: NottyCoordinator = hass.data[DOMAIN][entry.entry_id]["coordinator"]

    entities = []
    for kind, key, name, icon, field in SWITCHES:
        for udid in coordinator.data.get("by_kind", {}).get(kind, {}):
            entities.append(NottySwitch(coordinator, kind, udid, key, name, icon, field))

    known: set[tuple[str, int]] = set()
    plan_entities = []

    def collect_plans() -> list[PlanSwitch]:
        found = []
        for (kind, udid), plans in coordinator.data.get("plans", {}).items():
            for plan in plans or []:
                pid = plan_id(plan)
                if pid is None or (kind, pid) in known:
                    continue
                known.add((kind, pid))
                found.append(PlanSwitch(coordinator, kind, udid, plan))
        return found

    plan_entities = collect_plans()
    async_add_entities(entities + plan_entities)

    def _add_new_plans() -> None:
        new = collect_plans()
        if new:
            async_add_entities(new)

    coordinator.async_add_listener(_add_new_plans)


class NottySwitch(NottyDeviceEntity, SwitchEntity):
    def __init__(self, coordinator, kind: str, user_device_id: int, key: str,
                 name: str, icon: str, field: str) -> None:
        super().__init__(coordinator, kind, user_device_id)
        self._key = key
        self._field = field
        self._attr_name = name
        self._attr_icon = icon
        self._attr_unique_id = f"{kind}_{user_device_id}_{key}"

    @property
    def is_on(self) -> bool:
        return bool(self._device.get(self._field))

    async def async_turn_on(self, **kwargs) -> None:
        await self._async_set(True)

    async def async_turn_off(self, **kwargs) -> None:
        await self._async_set(False)

    async def _async_set(self, enabled: bool) -> None:
        api = self.coordinator.api
        udid = self.user_device_id
        dev = self._device
        begin = dev.get("dnd_begin_time", "22:00")
        end = dev.get("dnd_end_time", "07:00")

        if self.kind == LITTER:
            if self._key == "dnd":
                await api.set_dnd(udid, enabled, begin, end)
            elif self._key == "key_lock":
                await api.set_key_lock(udid, enabled)
            elif self._key == "litter_remind":
                await api.set_litter_reminder(
                    udid, enabled, int(dev.get("default_remaining_days") or 20)
                )
            elif self._key == "bag_remind":
                await api.set_bag_reminder(
                    udid, enabled, int(dev.get("garbage_bag_cycle_time") or 7)
                )
        elif self.kind == FEEDER:
            if self._key == "lock":
                await api.feeder_set_lock(udid, enabled)
            elif self._key == "desiccant_remind":
                await api.feeder_set_desiccant(udid, enabled, dev.get("remaining_days", 30))
        elif self.kind == WATER:
            if self._key == "uvc":
                await api.set_uvc(udid, enabled)
            elif self._key == "filter_remind":
                await api.set_filter_remind(udid, enabled, dev.get("remaining_days", 30))

        await self.coordinator.async_request_refresh()


class PlanSwitch(NottyDeviceEntity, SwitchEntity):
    """One schedule entry, on/off."""

    _attr_icon = "mdi:calendar-clock"

    def __init__(self, coordinator, kind: str, user_device_id: int, plan: dict) -> None:
        super().__init__(coordinator, kind, user_device_id)
        self._plan_id = plan_id(plan)
        self._attr_name = f"Schedule {plan_time(plan)}"
        self._attr_unique_id = f"{kind}_{user_device_id}_plan_{self._plan_id}"

    @property
    def _plan(self) -> dict:
        for plan in self.coordinator.data.get("plans", {}).get((self.kind, self.user_device_id), []):
            if plan_id(plan) == self._plan_id:
                return plan
        return {}

    @property
    def is_on(self) -> bool:
        return plan_enabled(self._plan) if self._plan else False

    @property
    def extra_state_attributes(self):
        plan = self._plan
        if not plan:
            return None
        return {
            "plan_id": self._plan_id,
            "time": plan.get("time"),
            "quantity": plan.get("quantity") or plan.get("qty"),
            "plan_type_id": plan.get("plan_type_id"),
        }

    async def async_turn_on(self, **kwargs) -> None:
        await self._set(True)

    async def async_turn_off(self, **kwargs) -> None:
        await self._set(False)

    async def _set(self, enabled: bool) -> None:
        await self.coordinator.api.open_plan(
            self.kind, self.user_device_id, self._plan_id, enabled
        )
        await self.coordinator.async_request_refresh()
