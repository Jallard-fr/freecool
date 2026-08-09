"""Binary sensors for Freecool."""
from __future__ import annotations

from homeassistant.components.binary_sensor import BinarySensorDeviceClass, BinarySensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN, STATE_OPEN
from .coordinator import FreecoolCoordinator
from .entity import FreecoolEntity


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    coordinator: FreecoolCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        [
            FreecoolWindowStateBinarySensor(coordinator),
            FreecoolRoutineActiveBinarySensor(coordinator),
        ]
    )


class FreecoolWindowStateBinarySensor(FreecoolEntity, BinarySensorEntity):
    """Reflects the ideal window state: on = should be open, off = should be closed."""

    _attr_translation_key = "window_state"
    _attr_device_class = BinarySensorDeviceClass.WINDOW

    def __init__(self, coordinator: FreecoolCoordinator) -> None:
        super().__init__(coordinator, "window_state")

    @property
    def is_on(self) -> bool:
        return self.coordinator.data.recommended_action == STATE_OPEN

    @property
    def icon(self) -> str:
        return "mdi:window-open-variant" if self.is_on else "mdi:window-closed-variant"

    @property
    def extra_state_attributes(self) -> dict:
        data = self.coordinator.data
        return {
            "indoor_temperature": data.indoor_temperature,
            "outdoor_temperature": data.outdoor_temperature,
            "ideal_temperature": data.ideal_temperature,
            "tolerance": data.tolerance,
            "action_required": data.action_required,
            "period": data.period,
        }


class FreecoolRoutineActiveBinarySensor(FreecoolEntity, BinarySensorEntity):
    """On when the automatic routine is enabled AND currently required."""

    _attr_translation_key = "routine_active"

    def __init__(self, coordinator: FreecoolCoordinator) -> None:
        super().__init__(coordinator, "routine_active")

    @property
    def is_on(self) -> bool:
        return self.coordinator.data.routine_active

    @property
    def icon(self) -> str:
        data = self.coordinator.data
        if not data.auto_enabled:
            return "mdi:radar"
        if data.routine_active:
            return "mdi:bell-ring"
        return "mdi:bell-sleep-outline"

    @property
    def extra_state_attributes(self) -> dict:
        data = self.coordinator.data
        return {
            "auto_enabled": data.auto_enabled,
            "action_required": data.action_required,
            "in_season": data.in_season,
            "period": data.period,
        }
