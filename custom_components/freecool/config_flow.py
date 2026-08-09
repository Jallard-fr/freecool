"""Config flow for the Freecool integration."""
from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import selector

from .const import (
    CONF_ACTIVE_MONTHS,
    CONF_EVENING_END,
    CONF_EVENING_START,
    CONF_IDEAL_TEMPERATURE,
    CONF_INDOOR_SENSOR,
    CONF_MORNING_END,
    CONF_MORNING_START,
    CONF_NOTIFY_PERSONS,
    CONF_NOTIFY_TARGETS,
    CONF_OUTDOOR_SENSOR,
    CONF_TOLERANCE,
    DEFAULT_ACTIVE_MONTHS,
    DEFAULT_EVENING_END,
    DEFAULT_EVENING_START,
    DEFAULT_IDEAL_TEMPERATURE,
    DEFAULT_MORNING_END,
    DEFAULT_MORNING_START,
    DEFAULT_TOLERANCE,
    DOMAIN,
    FRENCH_MONTHS,
    INDOOR_KEYWORDS,
    OUTDOOR_KEYWORDS,
)


def _guess_sensor(hass: HomeAssistant, keywords: list[str]) -> str | None:
    """Suggest a temperature sensor whose name/entity_id matches the given keywords."""
    for state in hass.states.async_all("sensor"):
        if state.attributes.get("device_class") != "temperature":
            continue
        haystack = f"{state.entity_id} {state.name}".lower()
        if any(keyword in haystack for keyword in keywords):
            return state.entity_id
    return None


def _notify_service_options(hass: HomeAssistant) -> list[selector.SelectOptionDict]:
    services = hass.services.async_services().get("notify", {})
    return [
        selector.SelectOptionDict(value=f"notify.{service}", label=service.replace("_", " "))
        for service in sorted(services)
    ]


def _person_options(hass: HomeAssistant) -> list[selector.SelectOptionDict]:
    persons = sorted(hass.states.async_all("person"), key=lambda s: s.name)
    return [selector.SelectOptionDict(value=state.entity_id, label=state.name) for state in persons]


def _month_options() -> list[selector.SelectOptionDict]:
    return [selector.SelectOptionDict(value=value, label=label) for value, label in FRENCH_MONTHS.items()]


def _build_schema(hass: HomeAssistant, defaults: dict[str, Any]) -> vol.Schema:
    indoor_default = defaults.get(CONF_INDOOR_SENSOR) or _guess_sensor(hass, INDOOR_KEYWORDS)
    outdoor_default = defaults.get(CONF_OUTDOOR_SENSOR) or _guess_sensor(hass, OUTDOOR_KEYWORDS)

    fields: dict[Any, Any] = {
        vol.Required(CONF_INDOOR_SENSOR, default=indoor_default): selector.EntitySelector(
            selector.EntitySelectorConfig(domain="sensor", device_class="temperature")
        ),
        vol.Required(CONF_OUTDOOR_SENSOR, default=outdoor_default): selector.EntitySelector(
            selector.EntitySelectorConfig(domain="sensor", device_class="temperature")
        ),
        vol.Required(
            CONF_IDEAL_TEMPERATURE,
            default=defaults.get(CONF_IDEAL_TEMPERATURE, DEFAULT_IDEAL_TEMPERATURE),
        ): selector.NumberSelector(
            selector.NumberSelectorConfig(min=15, max=30, step=0.5, unit_of_measurement="°C", mode="box")
        ),
        vol.Required(
            CONF_TOLERANCE, default=defaults.get(CONF_TOLERANCE, DEFAULT_TOLERANCE)
        ): selector.NumberSelector(
            selector.NumberSelectorConfig(min=0.5, max=5, step=0.5, unit_of_measurement="°C", mode="box")
        ),
        vol.Required(
            CONF_MORNING_START, default=defaults.get(CONF_MORNING_START, DEFAULT_MORNING_START)
        ): selector.TimeSelector(),
        vol.Required(
            CONF_MORNING_END, default=defaults.get(CONF_MORNING_END, DEFAULT_MORNING_END)
        ): selector.TimeSelector(),
        vol.Required(
            CONF_EVENING_START, default=defaults.get(CONF_EVENING_START, DEFAULT_EVENING_START)
        ): selector.TimeSelector(),
        vol.Required(
            CONF_EVENING_END, default=defaults.get(CONF_EVENING_END, DEFAULT_EVENING_END)
        ): selector.TimeSelector(),
        vol.Required(
            CONF_ACTIVE_MONTHS, default=defaults.get(CONF_ACTIVE_MONTHS, DEFAULT_ACTIVE_MONTHS)
        ): selector.SelectSelector(
            selector.SelectSelectorConfig(options=_month_options(), multiple=True, mode="dropdown")
        ),
        vol.Optional(
            CONF_NOTIFY_PERSONS, default=defaults.get(CONF_NOTIFY_PERSONS, [])
        ): selector.SelectSelector(
            selector.SelectSelectorConfig(options=_person_options(hass), multiple=True, mode="dropdown")
        ),
        vol.Optional(
            CONF_NOTIFY_TARGETS, default=defaults.get(CONF_NOTIFY_TARGETS, [])
        ): selector.SelectSelector(
            selector.SelectSelectorConfig(options=_notify_service_options(hass), multiple=True, mode="dropdown")
        ),
    }
    return vol.Schema(fields)


class FreecoolConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle the initial setup of Freecool."""

    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> config_entries.ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            if user_input[CONF_INDOOR_SENSOR] == user_input[CONF_OUTDOOR_SENSOR]:
                errors["base"] = "same_sensor"
            else:
                await self.async_set_unique_id(DOMAIN)
                self._abort_if_unique_id_configured()
                return self.async_create_entry(title="Freecool", data=user_input)

        return self.async_show_form(
            step_id="user",
            data_schema=_build_schema(self.hass, user_input or {}),
            errors=errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: config_entries.ConfigEntry) -> FreecoolOptionsFlow:
        return FreecoolOptionsFlow(config_entry)


class FreecoolOptionsFlow(config_entries.OptionsFlow):
    """Allow reconfiguring Freecool after initial setup."""

    def __init__(self, config_entry: config_entries.ConfigEntry) -> None:
        self._entry = config_entry

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> config_entries.ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            if user_input[CONF_INDOOR_SENSOR] == user_input[CONF_OUTDOOR_SENSOR]:
                errors["base"] = "same_sensor"
            else:
                return self.async_create_entry(title="", data=user_input)

        defaults = {**self._entry.data, **self._entry.options}
        return self.async_show_form(
            step_id="init",
            data_schema=_build_schema(self.hass, defaults),
            errors=errors,
        )
