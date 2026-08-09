"""Switch to enable/disable the Freecool automatic routine."""
from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity

from .const import DOMAIN
from .coordinator import FreecoolCoordinator
from .entity import FreecoolEntity


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    coordinator: FreecoolCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([FreecoolAutoModeSwitch(coordinator)])


class FreecoolAutoModeSwitch(FreecoolEntity, SwitchEntity, RestoreEntity):
    """Enables/disables automatic notifications for the Freecool routine."""

    _attr_translation_key = "auto_mode"
    _attr_icon = "mdi:home-thermometer-outline"

    def __init__(self, coordinator: FreecoolCoordinator) -> None:
        super().__init__(coordinator, "auto_mode")

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        last_state = await self.async_get_last_state()
        if last_state is not None:
            self.coordinator.async_set_auto_enabled(last_state.state == "on")

    @property
    def is_on(self) -> bool:
        return self.coordinator.data.auto_enabled

    async def async_turn_on(self, **kwargs: Any) -> None:
        self.coordinator.async_set_auto_enabled(True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        self.coordinator.async_set_auto_enabled(False)
