"""Ein Coordinator pollt alle Geräte des Kontos (60 s, s. const)."""

from __future__ import annotations

import asyncio
import logging
from datetime import timedelta

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import CampersenseAuthError, CampersenseApiError, CampersenseClient
from .const import DOMAIN, UPDATE_INTERVAL_S
from .data import DeviceData, parse_device

_LOGGER = logging.getLogger(__name__)


class CampersenseCoordinator(DataUpdateCoordinator[dict[str, DeviceData]]):
    """data = {device_id: DeviceData} für alle beanspruchten Geräte."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry, client: CampersenseClient) -> None:
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            config_entry=entry,
            update_interval=timedelta(seconds=UPDATE_INTERVAL_S),
        )
        self.client = client

    async def _async_update_data(self) -> dict[str, DeviceData]:
        try:
            summaries = await self.client.async_devices()
            ids = [d["device_id"] for d in summaries if isinstance(d.get("device_id"), str)]
            details = await asyncio.gather(*(self.client.async_device(i) for i in ids))
        except CampersenseAuthError as err:
            raise ConfigEntryAuthFailed("Token abgelaufen — bitte neu anmelden") from err
        except CampersenseApiError as err:
            raise UpdateFailed(str(err)) from err

        return {d.device_id: d for d in (parse_device(detail) for detail in details) if d.device_id}
