"""Diagnostic sensor for Freecool."""
from __future__ import annotations

from homeassistant.components.sensor import SensorEntity, SensorStateClass
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import UnitOfTemperature
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .coordinator import FreecoolCoordinator
from .entity import FreecoolEntity


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    coordinator: FreecoolCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([FreecoolTemperatureGapSensor(coordinator)])


class FreecoolTemperatureGapSensor(FreecoolEntity, SensorEntity):
    """Indoor minus outdoor temperature, useful to graph the cooling opportunity."""

    _attr_translation_key = "temperature_gap"
    _attr_icon = "mdi:thermometer-lines"
    _attr_native_unit_of_measurement = UnitOfTemperature.CELSIUS
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, coordinator: FreecoolCoordinator) -> None:
        super().__init__(coordinator, "temperature_gap")

    @property
    def native_value(self) -> float | None:
        data = self.coordinator.data
        if data.indoor_temperature is None or data.outdoor_temperature is None:
            return None
        return round(data.indoor_temperature - data.outdoor_temperature, 1)

    @property
    def extra_state_attributes(self) -> dict:
        data = self.coordinator.data
        return {
            "recommended_action": data.recommended_action,
            "indoor_temperature": data.indoor_temperature,
            "outdoor_temperature": data.outdoor_temperature,
        }
