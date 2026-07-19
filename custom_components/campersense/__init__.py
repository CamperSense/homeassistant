"""camperSense — Cloud-Polling-Integration (Sensoren, Online-Status, Position)."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import CampersenseClient
from .const import CONF_BASE_URL, CONF_TOKEN, DEFAULT_BASE_URL
from .coordinator import CampersenseCoordinator

PLATFORMS = [Platform.SENSOR, Platform.BINARY_SENSOR, Platform.DEVICE_TRACKER]

CampersenseConfigEntry = ConfigEntry[CampersenseCoordinator]


async def async_setup_entry(hass: HomeAssistant, entry: CampersenseConfigEntry) -> bool:
    client = CampersenseClient(
        async_get_clientsession(hass),
        entry.data.get(CONF_BASE_URL, DEFAULT_BASE_URL),
        entry.data[CONF_TOKEN],
    )
    coordinator = CampersenseCoordinator(hass, entry, client)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: CampersenseConfigEntry) -> bool:
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
