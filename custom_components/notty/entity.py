"""Shared entity bases."""
from __future__ import annotations

from typing import Any

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN, FEEDER, LITTER, NAME, WATER
from .coordinator import NottyCoordinator

KIND_LABEL = {LITTER: "Litter box", WATER: "Water fountain", FEEDER: "Feeder"}


class NottyDeviceEntity(CoordinatorEntity[NottyCoordinator]):
    """Base for anything attached to a physical device."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: NottyCoordinator, kind: str, user_device_id: int) -> None:
        super().__init__(coordinator)
        self.kind = kind
        self.user_device_id = user_device_id

    @property
    def _device(self) -> dict[str, Any]:
        return self.coordinator.data.get("by_kind", {}).get(self.kind, {}).get(
            self.user_device_id, {}
        )

    @property
    def available(self) -> bool:
        return super().available and bool(self._device)

    @property
    def device_info(self) -> DeviceInfo:
        dev = self._device
        return DeviceInfo(
            identifiers={(DOMAIN, f"{self.kind}_{self.user_device_id}")},
            manufacturer="Revo-loo / Notty",
            name=dev.get("alias") or dev.get("device_name") or KIND_LABEL.get(self.kind, NAME),
            model=KIND_LABEL.get(self.kind, "device"),
            sw_version=str(dev.get("version") or ""),
        )


class PetEntity(CoordinatorEntity[NottyCoordinator]):
    """Base for a pet profile."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: NottyCoordinator, pet_id: int) -> None:
        super().__init__(coordinator)
        self.pet_id = pet_id

    @property
    def _pet(self) -> dict[str, Any]:
        for pet in self.coordinator.data.get("pets", []):
            if pet.get("pet_id") == self.pet_id:
                return pet
        return {}

    @property
    def available(self) -> bool:
        return super().available and bool(self._pet)

    @property
    def device_info(self) -> DeviceInfo:
        pet = self._pet
        return DeviceInfo(
            identifiers={(DOMAIN, f"pet_{self.pet_id}")},
            manufacturer="Notty",
            name=pet.get("name") or f"Pet {self.pet_id}",
            model=pet.get("breed_name") or "Cat",
        )
