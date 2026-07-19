"""Fahrzeug-Position aus dem Modem-GNSS-Fix des letzten Zyklus."""

from __future__ import annotations

from homeassistant.components.device_tracker import TrackerEntity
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
    async_add_entities(PositionTracker(coordinator, device_id) for device_id in coordinator.data)


class PositionTracker(CampersenseEntity, TrackerEntity):
    _attr_translation_key = "position"

    def __init__(self, coordinator: CampersenseCoordinator, device_id: str) -> None:
        super().__init__(coordinator, device_id)
        self._attr_unique_id = f"{device_id}_position"

    @property
    def latitude(self) -> float | None:
        return self.device.latitude if self.device else None

    @property
    def longitude(self) -> float | None:
        return self.device.longitude if self.device else None

    @property
    def extra_state_attributes(self) -> dict:
        if not self.device:
            return {}
        out: dict = {}
        if self.device.gps_speed is not None:
            out["geschwindigkeit_kn"] = self.device.gps_speed
        if self.device.gps_sats is not None:
            out["satelliten"] = self.device.gps_sats
        return out
