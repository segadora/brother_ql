"""Button platform for the Brother QL Label Printer integration."""
from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import entry_data
from .const import CONF_LABEL_SIZE, CONF_MODEL, DOMAIN
from .printer import BrotherQLPrintError, print_text


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    """Set up the test print button for a Brother QL printer."""
    async_add_entities([BrotherQLTestPrintButton(entry)])


class BrotherQLTestPrintButton(ButtonEntity):
    """Button that prints a test label on the printer."""

    _attr_has_entity_name = True
    _attr_translation_key = "test_print"
    _attr_icon = "mdi:printer-check"

    def __init__(self, entry: ConfigEntry) -> None:
        self._entry = entry
        self._attr_unique_id = f"{entry.entry_id}_test_print"
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN, entry.entry_id)})

    async def async_press(self) -> None:
        """Print a test label using the printer's configured defaults."""
        data = entry_data(self._entry)

        try:
            await self.hass.async_add_executor_job(
                lambda: print_text(
                    host=data[CONF_HOST],
                    port=data[CONF_PORT],
                    model=data[CONF_MODEL],
                    label_size=data[CONF_LABEL_SIZE],
                    text=f"Test print\n{self._entry.title}",
                    font_size=90,
                )
            )
        except BrotherQLPrintError as err:
            raise HomeAssistantError(str(err)) from err
