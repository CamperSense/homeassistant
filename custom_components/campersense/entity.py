"""Gemeinsame Basis: jede camperSense-Box ist EIN HA-Gerät."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import CampersenseCoordinator
from .data import DeviceData


class CampersenseEntity(CoordinatorEntity[CampersenseCoordinator]):
    _attr_has_entity_name = True

    def __init__(self, coordinator: CampersenseCoordinator, device_id: str) -> None:
        super().__init__(coordinator)
        self._device_id = device_id

    @property
    def device(self) -> DeviceData | None:
        return self.coordinator.data.get(self._device_id)

    @property
    def available(self) -> bool:
        return super().available and self.device is not None

    @property
    def device_info(self) -> DeviceInfo:
        device = self.device
        return DeviceInfo(
            identifiers={(DOMAIN, self._device_id)},
            name=device.name if device else self._device_id,
            manufacturer="camperSense",
            model="camperSense Box",
            sw_version=device.firmware if device else None,
            configuration_url="https://cloud.smartcamper.app",
        )
