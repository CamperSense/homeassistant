#!/usr/bin/env python3
"""Selbsttest OHNE Home Assistant: parst ein ECHTES API-Fixture
(fixture_device_detail.json — Capture von GET /api/devices/{id} des
Demo-Seeds) durch data.parse_device und prüft den Entity-Vertrag.

Laufen lassen:  python3 integrations/home-assistant/tests/selftest.py
"""

import copy
import json
import pathlib
import sys
import types

# Paket-Shim: const/data sind bewusst HA-frei, aber `campersense/__init__.py`
# importiert homeassistant — deshalb das Paket OHNE __init__-Ausführung
# registrieren und nur die reinen Module laden.
_pkg_dir = pathlib.Path(__file__).resolve().parents[1] / "custom_components" / "campersense"
_pkg = types.ModuleType("campersense")
_pkg.__path__ = [str(_pkg_dir)]
sys.modules["campersense"] = _pkg

from campersense.const import METRICS  # noqa: E402
from campersense.data import parse_device  # noqa: E402

fixture = json.loads((pathlib.Path(__file__).parent / "fixture_device_detail.json").read_text())
detail = fixture["data"]

d = parse_device(detail)

assert d.device_id == "smartcamper-demo01", d.device_id
assert d.online is True
assert d.firmware == "demo-2.5.0"
assert d.link in ("wifi", "lte"), f"link={d.link}"
assert d.latitude is not None and d.longitude is not None, "Demo hat GPS"

# Jeder registrierte Sensor taucht auf; jede Metrik-Entity hätte einen Wert.
assert len(d.sensors) == len(detail["sensors"]), (len(d.sensors), len(detail["sensors"]))
entity_count = 0
for mac, s in d.sensors.items():
    assert s.cls in METRICS, f"Klasse {s.cls} fehlt im Katalog"
    assert s.label, mac
    for key in s.metrics:
        assert any(m[0] == key for m in METRICS[s.cls]), f"{s.cls}:{key} nicht im Katalog"
        assert isinstance(s.metrics[key].value, float)
        entity_count += 1
assert entity_count >= 8, f"nur {entity_count} Metriken — Demo-Seed hat mehr"

# Frische: age über der Schwelle -> fresh=False (Entity wird unavailable).
stale = copy.deepcopy(detail)
stale["last_state"]["iv"] = 300
for s in stale["last_state"]["sensors"]:
    s["age"] = 99999
d2 = parse_device(stale)
assert all(not m.fresh for s in d2.sensors.values() for m in s.metrics.values()), "stale nicht erkannt"

# Alte Firmware ohne age -> nie stale (rückwärtskompatibel).
legacy = copy.deepcopy(detail)
for s in legacy["last_state"]["sensors"]:
    s.pop("age", None)
    s.pop("fage", None)
d3 = parse_device(legacy)
assert all(m.fresh for s in d3.sensors.values() for m in s.metrics.values()), "ohne age muss fresh gelten"

# Robustheit: Gerät ganz ohne last_state (frisch geflasht) crasht nicht.
empty = {"device_id": "x", "name": None, "online": False, "sensors": [], "last_state": None}
d4 = parse_device(empty)
assert d4.sensors == {} and d4.latitude is None

print(f"selftest ok — {len(d.sensors)} Sensoren, {entity_count} Metrik-Entities, "
      f"link={d.link}, gps=({d.latitude:.4f},{d.longitude:.4f})")
