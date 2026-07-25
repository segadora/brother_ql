"""Binary sensor platform for the Brother QL Label Printer integration."""
from __future__ import annotations

import asyncio
from datetime import timedelta

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity import EntityCategory
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import entry_data
from .const import DOMAIN

SCAN_INTERVAL = timedelta(seconds=60)
CONNECT_TIMEOUT = 5


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    """Set up the connectivity binary sensor for a Brother QL printer."""
    async_add_entities([BrotherQLConnectivityBinarySensor(entry)])


class BrotherQLConnectivityBinarySensor(BinarySensorEntity):
    """Reports whether the printer currently accepts TCP connections.

    Home Assistant supplies the "Connectivity" name/translation from the
    device class automatically, since has_entity_name is set and no explicit
    name/translation_key is given here.
    """

    _attr_has_entity_name = True
    _attr_device_class = BinarySensorDeviceClass.CONNECTIVITY
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_should_poll = True

    def __init__(self, entry: ConfigEntry) -> None:
        self._entry = entry
        self._attr_unique_id = f"{entry.entry_id}_connectivity"
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN, entry.entry_id)})

    async def async_update(self) -> None:
        """Probe the printer with a short TCP connection attempt."""
        data = entry_data(self._entry)
        try:
            async with asyncio.timeout(CONNECT_TIMEOUT):
                _, writer = await asyncio.open_connection(
                    data[CONF_HOST], data[CONF_PORT]
                )
            writer.close()
            await writer.wait_closed()
        except (OSError, asyncio.TimeoutError):
            self._attr_is_on = False
        else:
            self._attr_is_on = True
