"""Online-Status der Box — dieselbe 45-min-Regel wie App/Web (serverseitig)."""

from __future__ import annotations

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import CampersenseConfigEntry
from .coordinator import CampersenseCoordinator
from .entity import CampersenseEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: CampersenseConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data
    async_add_entities(OnlineSensor(coordinator, device_id) for device_id in coordinator.data)


class OnlineSensor(CampersenseEntity, BinarySensorEntity):
    _attr_device_class = BinarySensorDeviceClass.CONNECTIVITY
    _attr_translation_key = "online"

    def __init__(self, coordinator: CampersenseCoordinator, device_id: str) -> None:
        super().__init__(coordinator, device_id)
        self._attr_unique_id = f"{device_id}_online"

    @property
    def is_on(self) -> bool | None:
        return self.device.online if self.device else None
