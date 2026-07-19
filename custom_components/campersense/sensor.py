"""Sensor-Entities: je registriertem Funk-Sensor eine Entity pro Metrik,
plus Geräte-Diagnose (Uplink, LTE-/WLAN-Signal).

Entities entstehen daten-getrieben beim Setup: nur Metriken, die der Sensor
im aktuellen `last_state` WIRKLICH liefert (wie `availableMetrics` in der
App — ein Orion-Tr bekommt so nie eine tote „Strom"-Entity). Neue Metriken
erscheinen nach einem Reload der Integration.

Frische: veraltete Werte (age über der Schwelle, s. data.py) machen die
Entity `unavailable` statt den letzten Wert ewig weiterzumelden — dieselbe
Politik wie App/Web (HANDOFF-sensor-freshness).
"""

from __future__ import annotations

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.const import EntityCategory, SIGNAL_STRENGTH_DECIBELS_MILLIWATT
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import CampersenseConfigEntry
from .const import METRICS
from .coordinator import CampersenseCoordinator
from .entity import CampersenseEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: CampersenseConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data
    entities: list[SensorEntity] = []

    for device_id, device in coordinator.data.items():
        entities.append(LinkSensor(coordinator, device_id))
        entities.append(LteRssiSensor(coordinator, device_id))
        for mac, sensor in device.sensors.items():
            for key, name, unit, device_class, state_class, precision in METRICS.get(sensor.cls, []):
                if key in sensor.metrics:
                    entities.append(
                        MetricSensor(coordinator, device_id, mac, key, name, unit, device_class, state_class, precision)
                    )

    async_add_entities(entities)


class MetricSensor(CampersenseEntity, SensorEntity):
    def __init__(
        self,
        coordinator: CampersenseCoordinator,
        device_id: str,
        mac: str,
        key: str,
        name: str,
        unit: str | None,
        device_class: str | None,
        state_class: str | None,
        precision: int,
    ) -> None:
        super().__init__(coordinator, device_id)
        self._mac = mac
        self._key = key
        self._attr_unique_id = f"{device_id}_{mac.lower().replace(':', '')}_{key}"
        self._attr_native_unit_of_measurement = unit
        self._attr_device_class = SensorDeviceClass(device_class) if device_class else None
        self._attr_state_class = SensorStateClass(state_class) if state_class else None
        self._attr_suggested_display_precision = precision
        self._name_suffix = name

    @property
    def name(self) -> str:
        sensor = self.device.sensors.get(self._mac) if self.device else None
        label = sensor.label if sensor else self._mac
        return f"{label} {self._name_suffix}"

    @property
    def _metric(self):
        sensor = self.device.sensors.get(self._mac) if self.device else None
        return sensor.metrics.get(self._key) if sensor else None

    @property
    def available(self) -> bool:
        metric = self._metric
        return super().available and metric is not None and metric.fresh

    @property
    def native_value(self) -> float | None:
        metric = self._metric
        return metric.value if metric else None

    @property
    def extra_state_attributes(self) -> dict:
        metric = self._metric
        return {"messwert_alter_s": metric.age} if metric and metric.age is not None else {}


class LinkSensor(CampersenseEntity, SensorEntity):
    """Uplink des letzten Sende-Zyklus (`link`-Tag, NICHT der lte-Block)."""

    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = ["wifi", "lte"]
    _attr_translation_key = "uplink"

    def __init__(self, coordinator: CampersenseCoordinator, device_id: str) -> None:
        super().__init__(coordinator, device_id)
        self._attr_unique_id = f"{device_id}_uplink"

    @property
    def native_value(self) -> str | None:
        return self.device.link if self.device else None

    @property
    def extra_state_attributes(self) -> dict:
        if self.device and self.device.link == "wifi":
            return {"ssid": self.device.wifi_ssid, "wifi_rssi": self.device.wifi_rssi}
        return {}


class LteRssiSensor(CampersenseEntity, SensorEntity):
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_device_class = SensorDeviceClass.SIGNAL_STRENGTH
    _attr_native_unit_of_measurement = SIGNAL_STRENGTH_DECIBELS_MILLIWATT
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_entity_registry_enabled_default = False
    _attr_translation_key = "lte_rssi"

    def __init__(self, coordinator: CampersenseCoordinator, device_id: str) -> None:
        super().__init__(coordinator, device_id)
        self._attr_unique_id = f"{device_id}_lte_rssi"

    @property
    def native_value(self) -> int | None:
        return self.device.lte_rssi if self.device else None
