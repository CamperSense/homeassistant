"""Asynchroner Client für die camperSense-Cloud-API (Sanctum-Token).

Nutzt ausschließlich öffentliche App-Endpunkte — dieselben, die die iOS-App
spricht: POST /api/auth/login (einmalig im Config-Flow), GET /api/devices,
GET /api/devices/{id}. Laravel-Resources wrappen in {"data": …} — hier
zentral entpackt.
"""

from __future__ import annotations

from typing import Any

import aiohttp


class CampersenseApiError(Exception):
    """Cloud nicht erreichbar / unerwartete Antwort."""


class CampersenseAuthError(CampersenseApiError):
    """Token ungültig oder Zugangsdaten falsch (401/422 beim Login)."""


class CampersenseClient:
    def __init__(self, session: aiohttp.ClientSession, base_url: str, token: str | None = None) -> None:
        self._session = session
        self._base = base_url.rstrip("/")
        self._token = token

    async def async_login(self, email: str, password: str) -> str:
        """E-Mail/Passwort → Sanctum-Token. Das Passwort wird NICHT gespeichert."""
        payload = await self._request(
            "POST",
            "/api/auth/login",
            json={"email": email, "password": password},
            auth=False,
            auth_error_status=(401, 422),
        )
        token = payload.get("token")
        if not isinstance(token, str) or not token:
            raise CampersenseApiError("Login-Antwort ohne Token")
        self._token = token
        return token

    async def async_devices(self) -> list[dict[str, Any]]:
        payload = await self._request("GET", "/api/devices")
        data = payload.get("data")
        return data if isinstance(data, list) else []

    async def async_device(self, device_id: str) -> dict[str, Any]:
        payload = await self._request("GET", f"/api/devices/{device_id}")
        data = payload.get("data")
        if not isinstance(data, dict):
            raise CampersenseApiError(f"Unerwartete Antwort für Gerät {device_id}")
        return data

    async def _request(
        self,
        method: str,
        path: str,
        json: dict | None = None,
        auth: bool = True,
        auth_error_status: tuple[int, ...] = (401,),
    ) -> dict[str, Any]:
        headers = {"Accept": "application/json"}
        if auth:
            if not self._token:
                raise CampersenseAuthError("Kein Token hinterlegt")
            headers["Authorization"] = f"Bearer {self._token}"

        try:
            async with self._session.request(
                method,
                f"{self._base}{path}",
                json=json,
                headers=headers,
                timeout=aiohttp.ClientTimeout(total=30),
            ) as resp:
                if resp.status in auth_error_status:
                    raise CampersenseAuthError(f"HTTP {resp.status}")
                if resp.status >= 400:
                    raise CampersenseApiError(f"HTTP {resp.status} für {path}")
                body = await resp.json()
        except aiohttp.ClientError as err:
            raise CampersenseApiError(f"Cloud nicht erreichbar: {err}") from err

        return body if isinstance(body, dict) else {}
