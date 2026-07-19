"""Pure Parser: API-Antworten → normalisierte Datenstrukturen.

Ohne HA-Imports (Selbsttest gegen echtes API-Fixture, tests/selftest.py).
Quelle ist `GET /api/devices/{id}` (DeviceDetailResource): das provisionierte
Sensor-Register + `last_state` = der zuletzt geparste Geräte-Payload
(Firmware-Vertrag 2: ts/iv/up/link/wifi/gps/lte/sensors[age,fage,…]).
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .const import CONNECT_CLASSES, FALLBACK_IV_S, METRICS, MIN_STALE_S


@dataclass
class MetricValue:
    value: float
    age: int | None  # Sekunden seit Messung (None = alte Firmware ohne age)
    fresh: bool


@dataclass
class SensorData:
    mac: str
    cls: str
    label: str
    rssi: int | None
    metrics: dict[str, MetricValue] = field(default_factory=dict)


@dataclass
class DeviceData:
    device_id: str
    name: str
    online: bool
    firmware: str | None
    link: str | None  # "wifi" | "lte" — Uplink des letzten Zyklus
    wifi_ssid: str | None
    wifi_rssi: int | None
    lte_rssi: int | None
    latitude: float | None
    longitude: float | None
    gps_speed: float | None
    gps_sats: int | None
    sensors: dict[str, SensorData] = field(default_factory=dict)  # key = MAC (upper)


def _num(v) -> float | None:
    return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def _stale_threshold(iv, cls: str) -> int:
    """Port von SensorFreshness::threshold (§3b.2)."""
    iv_s = int(iv) if isinstance(iv, (int, float)) and int(iv) > 0 else FALLBACK_IV_S
    if cls in CONNECT_CLASSES:
        return 2 * iv_s
    return max(2 * iv_s, MIN_STALE_S)


def _metric_age(sensor: dict, key: str) -> int | None:
    """Feld-Alter (fage, BTHome-Feld-Carry) vor Sensor-age — wie SensorFreshness::metricAge."""
    fage = sensor.get("fage")
    if isinstance(fage, dict) and isinstance(fage.get(key), (int, float)):
        return int(fage[key])
    age = sensor.get("age")
    return int(age) if isinstance(age, (int, float)) else None


def parse_device(detail: dict) -> DeviceData:
    """`GET /api/devices/{id}` (bereits data-entpackt) → DeviceData."""
    state = detail.get("last_state") or {}
    if not isinstance(state, dict):
        state = {}

    wifi = state.get("wifi") if isinstance(state.get("wifi"), dict) else {}
    lte = state.get("lte") if isinstance(state.get("lte"), dict) else {}
    gps = state.get("gps") if isinstance(state.get("gps"), dict) else {}

    # Werte des letzten Payloads je MAC (age/fage inklusive).
    by_mac: dict[str, dict] = {}
    for s in state.get("sensors") or []:
        if isinstance(s, dict) and isinstance(s.get("mac"), str):
            by_mac[s["mac"].upper()] = s

    sensors: dict[str, SensorData] = {}
    for reg in detail.get("sensors") or []:
        if not isinstance(reg, dict) or not isinstance(reg.get("mac"), str):
            continue
        mac = reg["mac"].upper()
        cls = str(reg.get("class") or "")
        raw = by_mac.get(mac, {})
        data = SensorData(
            mac=mac,
            cls=cls,
            label=str(reg.get("label") or mac),
            rssi=int(raw["rssi"]) if isinstance(raw.get("rssi"), (int, float)) else None,
        )
        threshold = _stale_threshold(state.get("iv"), cls)
        for key, *_rest in METRICS.get(cls, []):
            value = _num(raw.get(key))
            if value is None:
                continue
            age = _metric_age(raw, key)
            data.metrics[key] = MetricValue(
                value=value,
                age=age,
                # Ohne age (alte Firmware) nie als veraltet behandeln.
                fresh=age is None or age <= threshold,
            )
        sensors[mac] = data

    lat, lon = _num(gps.get("lat")), _num(gps.get("lon"))

    return DeviceData(
        device_id=str(detail.get("device_id") or ""),
        name=str(detail.get("name") or detail.get("device_id") or ""),
        online=bool(detail.get("online")),
        firmware=detail.get("firmware_version") or None,
        link=state.get("link") if state.get("link") in ("wifi", "lte") else None,
        wifi_ssid=wifi.get("ssid") if isinstance(wifi.get("ssid"), str) else None,
        wifi_rssi=int(wifi["rssi"]) if isinstance(wifi.get("rssi"), (int, float)) else None,
        lte_rssi=int(lte["rssi"]) if isinstance(lte.get("rssi"), (int, float)) else None,
        latitude=lat,
        longitude=lon,
        gps_speed=_num(gps.get("spd")),
        gps_sats=int(gps["sats"]) if isinstance(gps.get("sats"), (int, float)) else None,
        sensors=sensors,
    )
