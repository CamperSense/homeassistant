"""Konstanten + Metrik-Katalog der camperSense-Integration.

BEWUSST ohne Home-Assistant-Imports: `data.py` und der Selbsttest
(tests/selftest.py) laufen damit auch ohne installiertes HA. Der Katalog ist
der Port von `app/Services/TelemetryHistory::METRICS` (Backend) bzw.
`availableMetrics` (App) — BEIDE synchron halten, wenn Klassen dazukommen.
"""

from __future__ import annotations

DOMAIN = "campersense"

DEFAULT_BASE_URL = "https://cloud.smartcamper.app"
CONF_BASE_URL = "base_url"
CONF_TOKEN = "token"
CONF_EMAIL = "email"

# Polling-Takt: die Cloud selbst bekommt Daten alle 5 min (WLAN) / 30 min (LTE),
# mit verbundener App auch 1×/min (BLE-Live-Relay) — 60 s ist also so frisch,
# wie die Daten überhaupt werden, und für das Backend vernachlässigbare Last.
UPDATE_INTERVAL_S = 60

# Frische-Politik — Port von app/Services/SensorFreshness.php (§3b.2):
# Advertiser stale ab age > max(2·iv, 900 s); Connect-Klassen (BMS/Neigung)
# reicht 2·iv. Fehlt `age` (alte Firmware) → nie als veraltet behandeln.
FALLBACK_IV_S = 1800
MIN_STALE_S = 900
CONNECT_CLASSES = ("litime", "level")

# Metrik-Katalog je Sensorklasse:
# (key, Name, Einheit, device_class | None, state_class | None, Nachkommastellen)
# device_class/state_class als Strings (HA-StrEnums nehmen die 1:1), damit
# dieses Modul HA-frei bleibt.
METRICS: dict[str, list[tuple[str, str, str | None, str | None, str | None, int]]] = {
    "ruuvi": [
        ("t", "Temperatur", "°C", "temperature", "measurement", 1),
        ("h", "Feuchte", "%", "humidity", "measurement", 0),
    ],
    "victron": [
        ("soc", "Ladezustand", "%", "battery", "measurement", 0),
        ("v", "Spannung", "V", "voltage", "measurement", 2),
        ("i", "Strom", "A", "current", "measurement", 2),
        ("vin", "Eingangsspannung", "V", "voltage", "measurement", 2),
        ("vout", "Ausgangsspannung", "V", "voltage", "measurement", 2),
        ("iin", "Eingangsstrom", "A", "current", "measurement", 1),
        ("iout", "Ladestrom", "A", "current", "measurement", 1),
    ],
    "mopeka": [
        ("level_mm", "Füllstand", "mm", None, "measurement", 0),
    ],
    "litime": [
        ("soc", "Ladezustand", "%", "battery", "measurement", 0),
        ("v", "Spannung", "V", "voltage", "measurement", 2),
        ("i", "Strom", "A", "current", "measurement", 2),
        ("t", "Temperatur", "°C", "temperature", "measurement", 0),
        ("ah", "Restkapazität", "Ah", None, "measurement", 1),
    ],
    "bthome": [
        ("t", "Temperatur", "°C", "temperature", "measurement", 1),
        ("h", "Feuchte", "%", "humidity", "measurement", 0),
        ("lux", "Helligkeit", "lx", "illuminance", "measurement", 0),
        ("moist", "Bodenfeuchte", "%", "moisture", "measurement", 0),
        ("co2", "CO₂", "ppm", "carbon_dioxide", "measurement", 0),
        ("voc", "VOC", "µg/m³", "volatile_organic_compounds", "measurement", 0),
        ("bat", "Batterie", "%", "battery", "measurement", 0),
        ("v", "Spannung", "V", "voltage", "measurement", 2),
        ("i", "Strom", "A", "current", "measurement", 2),
        ("w", "Leistung", "W", "power", "measurement", 1),
    ],
    "level": [
        ("roll", "Rollwinkel", "°", None, "measurement", 1),
        ("pitch", "Nickwinkel", "°", None, "measurement", 1),
        ("yaw", "Gierwinkel", "°", None, "measurement", 1),
    ],
}
