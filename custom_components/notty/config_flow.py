"""Config flow: fully automatic email-code login.

The backend accepts codes requested by this client when the login scene id is 1
and the anonymous headers carry the region — verified against the live API.
"""
from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import NottyApi, NottyAuthError, NottyError
from .const import (
    CONF_EMAIL,
    CONF_REGION,
    CONF_REFRESH_TOKEN,
    CONF_TOKEN,
    CONF_USER_ID,
    DEFAULT_REGION,
    DOMAIN,
    NAME,
)

_LOGGER = logging.getLogger(__name__)


class NottyConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    def __init__(self) -> None:
        self._email: str = ""
        self._region: str = DEFAULT_REGION
        self._regions: list[str] | None = None

    async def _region_field(self):
        """Dropdown of the vendor's own region codes, text box as fallback."""
        if self._regions is None:
            session = async_get_clientsession(self.hass)
            try:
                data = await NottyApi.get_countries(session)
            except NottyError:
                data = []
            self._regions = sorted(
                {str(item["region_code"]) for item in data if item.get("region_code")}
            )
        return vol.In(self._regions) if self._regions else str

    async def async_step_user(self, user_input: dict[str, Any] | None = None):
        errors: dict[str, str] = {}
        if user_input is not None:
            self._email = user_input[CONF_EMAIL].strip().lower()
            self._region = (user_input.get(CONF_REGION) or DEFAULT_REGION).upper()
            session = async_get_clientsession(self.hass)
            try:
                await NottyApi.request_email_code(session, self._email, self._region)
            except NottyError:
                errors["base"] = "cannot_send"
            else:
                return await self.async_step_code()

        region_field = await self._region_field()
        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_EMAIL): str,
                    vol.Optional(CONF_REGION, default=DEFAULT_REGION): region_field,
                }
            ),
            errors=errors,
            description_placeholders={"name": NAME},
        )

    async def async_step_code(self, user_input: dict[str, Any] | None = None):
        errors: dict[str, str] = {}
        if user_input is not None:
            session = async_get_clientsession(self.hass)
            try:
                creds = await NottyApi.login_with_code(
                    session, self._email, user_input["code"].strip(), self._region
                )
                await NottyApi(
                    session,
                    creds["access_token"],
                    region=self._region,
                    user_id=creds.get("user_id"),
                ).verify()
            except NottyAuthError:
                errors["base"] = "invalid_code"
            except NottyError:
                errors["base"] = "cannot_connect"
            else:
                await self.async_set_unique_id(self._email)
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title=self._email,
                    data={
                        CONF_EMAIL: self._email,
                        CONF_TOKEN: creds["access_token"],
                        CONF_REFRESH_TOKEN: creds.get("refresh_token"),
                        CONF_USER_ID: creds.get("user_id"),
                        CONF_REGION: self._region,
                    },
                )

        return self.async_show_form(
            step_id="code",
            data_schema=vol.Schema({vol.Required("code"): str}),
            errors=errors,
            description_placeholders={"email": self._email},
        )

    async def async_step_reauth(self, entry_data: dict[str, Any]):
        self._email = entry_data.get(CONF_EMAIL, "")
        self._region = entry_data.get(CONF_REGION) or DEFAULT_REGION
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(self, user_input: dict[str, Any] | None = None):
        errors: dict[str, str] = {}
        session = async_get_clientsession(self.hass)
        if user_input is not None:
            self._region = (user_input.get(CONF_REGION) or self._region).upper()
            try:
                creds = await NottyApi.login_with_code(
                    session, self._email, user_input["code"].strip(), self._region
                )
            except NottyAuthError:
                errors["base"] = "invalid_code"
            except NottyError:
                errors["base"] = "cannot_connect"
            else:
                entry = self.hass.config_entries.async_get_entry(self.context["entry_id"])
                if entry is not None:
                    self.hass.config_entries.async_update_entry(
                        entry,
                        data={
                            **entry.data,
                            CONF_TOKEN: creds["access_token"],
                            CONF_REFRESH_TOKEN: creds.get("refresh_token"),
                            CONF_USER_ID: creds.get("user_id"),
                            CONF_REGION: self._region,
                        },
                    )
                    await self.hass.config_entries.async_reload(entry.entry_id)
                return self.async_abort(reason="reauth_successful")
        else:
            try:
                await NottyApi.request_email_code(session, self._email, self._region)
            except NottyError:
                pass

        region_field = await self._region_field()
        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=vol.Schema(
                {
                    vol.Required("code"): str,
                    vol.Optional(CONF_REGION, default=self._region): region_field,
                }
            ),
            errors=errors,
            description_placeholders={"email": self._email},
        )

    async def async_step_token(self, user_input: dict[str, Any] | None = None):
        errors: dict[str, str] = {}
        if user_input is not None:
            session = async_get_clientsession(self.hass)
            token = user_input[CONF_TOKEN].strip()
            region = (user_input.get(CONF_REGION) or DEFAULT_REGION).upper()
            try:
                user = await NottyApi(session, token, region=region).verify()
            except NottyError:
                errors["base"] = "invalid_token"
            else:
                return self.async_create_entry(
                    title=user.get("email") or "Notty",
                    data={
                        CONF_EMAIL: user.get("email", ""),
                        CONF_TOKEN: token,
                        CONF_REGION: region,
                    },
                )
        region_field = await self._region_field()
        return self.async_show_form(
            step_id="token",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_TOKEN): str,
                    vol.Optional(CONF_REGION, default=DEFAULT_REGION): region_field,
                }
            ),
            errors=errors,
        )

    async def async_step_import(self, import_data: dict[str, Any]):
        return self.async_create_entry(
            title=import_data.get(CONF_EMAIL) or "Notty",
            data={
                CONF_EMAIL: import_data.get(CONF_EMAIL, ""),
                CONF_TOKEN: import_data[CONF_TOKEN],
                CONF_REGION: import_data.get(CONF_REGION, DEFAULT_REGION),
            },
        )
