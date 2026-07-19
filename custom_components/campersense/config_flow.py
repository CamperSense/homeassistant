"""Config-Flow: Cloud-Login mit E-Mail/Passwort → gespeichert wird NUR der Token."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_EMAIL, CONF_PASSWORD
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import CampersenseApiError, CampersenseAuthError, CampersenseClient
from .const import CONF_BASE_URL, CONF_TOKEN, DEFAULT_BASE_URL, DOMAIN

USER_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_EMAIL): str,
        vol.Required(CONF_PASSWORD): str,
        vol.Required(CONF_BASE_URL, default=DEFAULT_BASE_URL): str,
    }
)

REAUTH_SCHEMA = vol.Schema({vol.Required(CONF_PASSWORD): str})


class CampersenseConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def _login(self, base_url: str, email: str, password: str) -> str:
        client = CampersenseClient(async_get_clientsession(self.hass), base_url)
        return await client.async_login(email, password)

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            email = user_input[CONF_EMAIL].strip().lower()
            base_url = user_input[CONF_BASE_URL].strip().rstrip("/")
            try:
                token = await self._login(base_url, email, user_input[CONF_PASSWORD])
            except CampersenseAuthError:
                errors["base"] = "invalid_auth"
            except CampersenseApiError:
                errors["base"] = "cannot_connect"
            else:
                await self.async_set_unique_id(email)
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title=email,
                    data={CONF_EMAIL: email, CONF_BASE_URL: base_url, CONF_TOKEN: token},
                )

        return self.async_show_form(step_id="user", data_schema=USER_SCHEMA, errors=errors)

    async def async_step_reauth(self, entry_data: Mapping[str, Any]) -> ConfigFlowResult:
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        entry = self._get_reauth_entry()
        if user_input is not None:
            try:
                token = await self._login(
                    entry.data.get(CONF_BASE_URL, DEFAULT_BASE_URL),
                    entry.data[CONF_EMAIL],
                    user_input[CONF_PASSWORD],
                )
            except CampersenseAuthError:
                errors["base"] = "invalid_auth"
            except CampersenseApiError:
                errors["base"] = "cannot_connect"
            else:
                return self.async_update_reload_and_abort(
                    entry, data_updates={CONF_TOKEN: token}
                )

        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=REAUTH_SCHEMA,
            errors=errors,
            description_placeholders={"email": entry.data.get(CONF_EMAIL, "")},
        )
