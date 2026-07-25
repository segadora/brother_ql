"""Sensor platform for the Brother QL Label Printer integration."""
from __future__ import annotations

from homeassistant.components.sensor import SensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity import EntityCategory
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    """Set up the device ID sensor for a Brother QL printer."""
    device_registry = dr.async_get(hass)
    device = device_registry.async_get_device(identifiers={(DOMAIN, entry.entry_id)})
    device_id = device.id if device else entry.entry_id

    async_add_entities([BrotherQLDeviceIdSensor(entry, device_id)])


class BrotherQLDeviceIdSensor(SensorEntity):
    """Exposes the device_id needed for the brother_ql.print_text action."""

    _attr_has_entity_name = True
    _attr_translation_key = "device_id"
    _attr_icon = "mdi:identifier"
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, entry: ConfigEntry, device_id: str) -> None:
        self._attr_unique_id = f"{entry.entry_id}_device_id"
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN, entry.entry_id)})
        self._attr_native_value = device_id
