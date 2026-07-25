"""The Brother QL Label Printer integration."""
from __future__ import annotations

import voluptuous as vol
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST, CONF_PORT, Platform
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import config_validation as cv, device_registry as dr

from .const import (
    ATTR_ALIGN,
    ATTR_CUT,
    ATTR_DEVICE_ID,
    ATTR_FONT,
    ATTR_FONT_SIZE,
    ATTR_LABEL_COUNT,
    ATTR_MARGIN,
    ATTR_ORIENTATION,
    ATTR_TEXT,
    ATTR_THRESHOLD,
    CONF_LABEL_SIZE,
    CONF_MODEL,
    DEFAULT_ALIGN,
    DEFAULT_CUT,
    DEFAULT_FONT,
    DEFAULT_FONT_SIZE,
    DEFAULT_LABEL_COUNT,
    DEFAULT_MARGIN,
    DEFAULT_ORIENTATION,
    DEFAULT_THRESHOLD,
    DOMAIN,
    FONT_FILES,
    SERVICE_PRINT_TEXT,
)
from .printer import BrotherQLPrintError, print_text

PLATFORMS: list[Platform] = [Platform.BINARY_SENSOR, Platform.BUTTON, Platform.SENSOR]

PRINT_TEXT_SCHEMA = vol.Schema(
    {
        vol.Required(ATTR_DEVICE_ID): cv.string,
        vol.Required(ATTR_TEXT): cv.string,
        vol.Optional(ATTR_FONT_SIZE, default=DEFAULT_FONT_SIZE): vol.All(
            vol.Coerce(int), vol.Range(min=8, max=999)
        ),
        vol.Optional(ATTR_ALIGN, default=DEFAULT_ALIGN): vol.In(
            ["left", "center", "right"]
        ),
        vol.Optional(ATTR_ORIENTATION, default=DEFAULT_ORIENTATION): vol.In(
            ["standard", "rotated"]
        ),
        vol.Optional(ATTR_MARGIN, default=DEFAULT_MARGIN): vol.All(
            vol.Coerce(int), vol.Range(min=0, max=100)
        ),
        vol.Optional(ATTR_THRESHOLD, default=DEFAULT_THRESHOLD): vol.All(
            vol.Coerce(int), vol.Range(min=0, max=100)
        ),
        vol.Optional(ATTR_LABEL_COUNT, default=DEFAULT_LABEL_COUNT): vol.All(
            vol.Coerce(int), vol.Range(min=1, max=50)
        ),
        vol.Optional(ATTR_CUT, default=DEFAULT_CUT): cv.boolean,
        vol.Optional(ATTR_FONT, default=DEFAULT_FONT): vol.In(list(FONT_FILES)),
    }
)


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up a Brother QL printer from a config entry."""
    hass.data.setdefault(DOMAIN, {})
    hass.data[DOMAIN][entry.entry_id] = entry

    device_registry = dr.async_get(hass)
    device_registry.async_get_or_create(
        config_entry_id=entry.entry_id,
        identifiers={(DOMAIN, entry.entry_id)},
        manufacturer="Brother",
        model=entry_data(entry)[CONF_MODEL],
        name=entry.title,
    )

    entry.async_on_unload(entry.add_update_listener(_async_update_listener))

    _async_register_service(hass)

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)

    if unload_ok:
        hass.data[DOMAIN].pop(entry.entry_id, None)

        if not hass.data[DOMAIN]:
            hass.services.async_remove(DOMAIN, SERVICE_PRINT_TEXT)

    return unload_ok


async def _async_update_listener(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Reload the entry when its options are updated."""
    await hass.config_entries.async_reload(entry.entry_id)


def entry_data(entry: ConfigEntry) -> dict:
    """Return the entry data merged with any options overrides."""
    return {**entry.data, **entry.options}


def _async_register_service(hass: HomeAssistant) -> None:
    if hass.services.has_service(DOMAIN, SERVICE_PRINT_TEXT):
        return

    async def _handle_print_text(call: ServiceCall) -> None:
        device_registry = dr.async_get(hass)
        device = device_registry.async_get(call.data[ATTR_DEVICE_ID])
        if device is None:
            raise HomeAssistantError(f"Unknown device '{call.data[ATTR_DEVICE_ID]}'")

        entry_id = next(iter(device.config_entries), None)
        entry = hass.data.get(DOMAIN, {}).get(entry_id)
        if entry is None:
            raise HomeAssistantError("Device is not a Brother QL printer")

        data = entry_data(entry)

        try:
            await hass.async_add_executor_job(
                lambda: print_text(
                    host=data[CONF_HOST],
                    port=data[CONF_PORT],
                    model=data[CONF_MODEL],
                    label_size=data[CONF_LABEL_SIZE],
                    text=call.data[ATTR_TEXT],
                    font_size=call.data[ATTR_FONT_SIZE],
                    margin=call.data[ATTR_MARGIN],
                    align=call.data[ATTR_ALIGN],
                    orientation=call.data[ATTR_ORIENTATION],
                    threshold=call.data[ATTR_THRESHOLD],
                    label_count=call.data[ATTR_LABEL_COUNT],
                    cut=call.data[ATTR_CUT],
                    font=call.data[ATTR_FONT],
                )
            )
        except BrotherQLPrintError as err:
            raise HomeAssistantError(str(err)) from err

    hass.services.async_register(
        DOMAIN, SERVICE_PRINT_TEXT, _handle_print_text, schema=PRINT_TEXT_SCHEMA
    )
