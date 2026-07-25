"""Config flow for the Brother QL Label Printer integration."""
from __future__ import annotations

import asyncio
from typing import Any

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.const import CONF_HOST, CONF_NAME, CONF_PORT
from homeassistant.core import callback
from homeassistant.helpers.selector import (
    SelectOptionDict,
    SelectSelector,
    SelectSelectorConfig,
)

from brother_ql.labels import ALL_LABELS
from brother_ql.models import ALL_MODELS

from .const import CONF_LABEL_SIZE, CONF_MODEL, DEFAULT_LABEL_SIZE, DEFAULT_PORT, DOMAIN

MODEL_OPTIONS = [
    SelectOptionDict(value=model.identifier, label=model.identifier)
    for model in ALL_MODELS
]
LABEL_OPTIONS = [
    SelectOptionDict(value=label.identifier, label=f"{label.identifier} ({label.name})")
    for label in ALL_LABELS
]


class CannotConnect(Exception):
    """Error raised when the printer cannot be reached."""


async def _validate_connection(host: str, port: int) -> None:
    """Check that the given host/port accepts TCP connections."""
    try:
        async with asyncio.timeout(5):
            reader, writer = await asyncio.open_connection(host, port)
            writer.close()
            await writer.wait_closed()
    except (OSError, asyncio.TimeoutError) as err:
        raise CannotConnect from err


def _schema(defaults: dict[str, Any] | None = None) -> vol.Schema:
    defaults = defaults or {}
    return vol.Schema(
        {
            vol.Required(CONF_NAME, default=defaults.get(CONF_NAME, "")): str,
            vol.Required(CONF_HOST, default=defaults.get(CONF_HOST, "")): str,
            vol.Required(CONF_PORT, default=defaults.get(CONF_PORT, DEFAULT_PORT)): int,
            vol.Required(
                CONF_MODEL, default=defaults.get(CONF_MODEL, ALL_MODELS[0].identifier)
            ): SelectSelector(SelectSelectorConfig(options=MODEL_OPTIONS)),
            vol.Required(
                CONF_LABEL_SIZE, default=defaults.get(CONF_LABEL_SIZE, DEFAULT_LABEL_SIZE)
            ): SelectSelector(SelectSelectorConfig(options=LABEL_OPTIONS)),
        }
    )


class BrotherQLConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for a Brother QL printer."""

    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None):
        errors: dict[str, str] = {}
        if user_input is not None:
            await self.async_set_unique_id(
                f"{user_input[CONF_HOST]}:{user_input[CONF_PORT]}"
            )
            self._abort_if_unique_id_configured()

            try:
                await _validate_connection(
                    user_input[CONF_HOST], user_input[CONF_PORT]
                )
            except CannotConnect:
                errors["base"] = "cannot_connect"
            else:
                return self.async_create_entry(
                    title=user_input[CONF_NAME] or user_input[CONF_HOST],
                    data=user_input,
                )

        return self.async_show_form(
            step_id="user", data_schema=_schema(user_input), errors=errors
        )

    @staticmethod
    @callback
    def async_get_options_flow(
        config_entry: config_entries.ConfigEntry,
    ) -> BrotherQLOptionsFlow:
        return BrotherQLOptionsFlow(config_entry)


class BrotherQLOptionsFlow(config_entries.OptionsFlow):
    """Handle options (edit host/model/label size) for an existing printer."""

    def __init__(self, config_entry: config_entries.ConfigEntry) -> None:
        self._config_entry = config_entry

    async def async_step_init(self, user_input: dict[str, Any] | None = None):
        errors: dict[str, str] = {}
        current = {**self._config_entry.data, **self._config_entry.options}

        if user_input is not None:
            try:
                await _validate_connection(
                    user_input[CONF_HOST], user_input[CONF_PORT]
                )
            except CannotConnect:
                errors["base"] = "cannot_connect"
            else:
                self.hass.config_entries.async_update_entry(
                    self._config_entry,
                    data={**self._config_entry.data, **user_input},
                    title=user_input[CONF_NAME] or user_input[CONF_HOST],
                )
                return self.async_create_entry(title="", data={})

        return self.async_show_form(
            step_id="init", data_schema=_schema(user_input or current), errors=errors
        )
