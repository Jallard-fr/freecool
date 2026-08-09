"""Coordinator computing the Freecool window recommendation and sending notifications."""
from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import date, datetime, time as dt_time, timedelta

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import Event, HomeAssistant, State, callback
from homeassistant.helpers.event import (
    async_track_state_change_event,
    async_track_time_interval,
)
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator
import homeassistant.util.dt as dt_util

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
    NOTIFICATION_EMOJI,
    NOTIFICATION_ICONS,
    NOTIFY_TAG,
    PERIOD_EVENING,
    PERIOD_MORNING,
    STATE_CLOSED,
    STATE_OPEN,
    UPDATE_INTERVAL_MINUTES,
)

_LOGGER = logging.getLogger(__name__)


@dataclass
class FreecoolData:
    """Snapshot of the current Freecool recommendation."""

    indoor_temperature: float | None
    outdoor_temperature: float | None
    ideal_temperature: float
    tolerance: float
    recommended_action: str
    action_required: bool
    period: str | None
    in_season: bool
    auto_enabled: bool

    @property
    def routine_active(self) -> bool:
        """True when the automatic routine currently wants to act."""
        return self.auto_enabled and self.action_required and self.period is not None and self.in_season


class FreecoolCoordinator(DataUpdateCoordinator[FreecoolData]):
    """Push-based coordinator: recomputes on sensor changes and on a timer."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        super().__init__(hass, _LOGGER, name=DOMAIN)
        self.hass = hass
        self.entry = entry
        self.auto_enabled = True
        self._unsub_state: callable | None = None
        self._unsub_timer: callable | None = None
        self._last_notified_key: str | None = None
        self.data = self._compute()

    def _config(self, key: str, default):
        return self.entry.options.get(key, self.entry.data.get(key, default))

    @property
    def indoor_sensor(self) -> str:
        return self._config(CONF_INDOOR_SENSOR, None)

    @property
    def outdoor_sensor(self) -> str:
        return self._config(CONF_OUTDOOR_SENSOR, None)

    async def async_setup(self) -> None:
        """Subscribe to sensor updates and the periodic re-evaluation timer."""
        self._unsub_state = async_track_state_change_event(
            self.hass, [self.indoor_sensor, self.outdoor_sensor], self._handle_sensor_event
        )
        self._unsub_timer = async_track_time_interval(
            self.hass, self._handle_timer, timedelta(minutes=UPDATE_INTERVAL_MINUTES)
        )

    @callback
    def async_unload(self) -> None:
        if self._unsub_state:
            self._unsub_state()
            self._unsub_state = None
        if self._unsub_timer:
            self._unsub_timer()
            self._unsub_timer = None

    @callback
    def _handle_sensor_event(self, event: Event) -> None:
        self.async_refresh_data()

    @callback
    def _handle_timer(self, now: datetime) -> None:
        self.async_refresh_data()

    @callback
    def async_set_auto_enabled(self, enabled: bool) -> None:
        self.auto_enabled = enabled
        self.async_refresh_data()

    @callback
    def async_refresh_data(self) -> None:
        self.data = self._compute()
        self.async_set_updated_data(self.data)
        self.hass.async_create_task(self._maybe_notify())

    @staticmethod
    def _read_temperature(state: State | None) -> float | None:
        if state is None or state.state in ("unknown", "unavailable", ""):
            return None
        try:
            return float(state.state)
        except (TypeError, ValueError):
            return None

    def _current_period(self, now: datetime) -> str | None:
        now_time = now.time()
        if self._in_range(now_time, self._config(CONF_MORNING_START, DEFAULT_MORNING_START), self._config(CONF_MORNING_END, DEFAULT_MORNING_END)):
            return PERIOD_MORNING
        if self._in_range(now_time, self._config(CONF_EVENING_START, DEFAULT_EVENING_START), self._config(CONF_EVENING_END, DEFAULT_EVENING_END)):
            return PERIOD_EVENING
        return None

    @staticmethod
    def _in_range(now_time: dt_time, start_str: str, end_str: str) -> bool:
        start = dt_util.parse_time(start_str)
        end = dt_util.parse_time(end_str)
        if start is None or end is None:
            return False
        if start <= end:
            return start <= now_time <= end
        # Overnight window (e.g. 22:00 -> 02:00)
        return now_time >= start or now_time <= end

    def _compute(self) -> FreecoolData:
        indoor = self._read_temperature(self.hass.states.get(self.indoor_sensor))
        outdoor = self._read_temperature(self.hass.states.get(self.outdoor_sensor))
        ideal = float(self._config(CONF_IDEAL_TEMPERATURE, DEFAULT_IDEAL_TEMPERATURE))
        tolerance = float(self._config(CONF_TOLERANCE, DEFAULT_TOLERANCE))

        recommended = STATE_CLOSED
        required = False
        if indoor is not None and outdoor is not None:
            needs_cooling = indoor > ideal + tolerance
            outdoor_is_cooler = outdoor < indoor - tolerance
            outdoor_is_hotter = outdoor > indoor + tolerance
            indoor_is_comfortable = indoor <= ideal + tolerance

            if needs_cooling and outdoor_is_cooler:
                recommended = STATE_OPEN
                required = True
            elif outdoor_is_hotter and indoor_is_comfortable:
                recommended = STATE_CLOSED
                required = True
            else:
                recommended = STATE_CLOSED
                required = False

        now = dt_util.now()
        active_months = [int(m) for m in self._config(CONF_ACTIVE_MONTHS, DEFAULT_ACTIVE_MONTHS)]
        in_season = now.month in active_months
        period = self._current_period(now)

        return FreecoolData(
            indoor_temperature=indoor,
            outdoor_temperature=outdoor,
            ideal_temperature=ideal,
            tolerance=tolerance,
            recommended_action=recommended,
            action_required=required,
            period=period,
            in_season=in_season,
            auto_enabled=self.auto_enabled,
        )

    async def _maybe_notify(self) -> None:
        data = self.data
        if not data.routine_active:
            return

        today: date = dt_util.now().date()
        window_key = f"{today.isoformat()}_{data.period}_{data.recommended_action}"
        if window_key == self._last_notified_key:
            return
        self._last_notified_key = window_key
        await self._send_notification(data)

    async def _send_notification(self, data: FreecoolData) -> None:
        targets: list[str] = self._config(CONF_NOTIFY_TARGETS, [])
        if not targets:
            return

        persons: list[str] = self._config(CONF_NOTIFY_PERSONS, [])
        names = []
        for person_id in persons:
            state = self.hass.states.get(person_id)
            if state:
                names.append(state.name)

        emoji = NOTIFICATION_EMOJI[data.recommended_action]
        icon = NOTIFICATION_ICONS[data.recommended_action]
        greeting = f"Bonjour {', '.join(names)} ! " if names else ""

        if data.recommended_action == STATE_OPEN:
            title = f"{emoji} Freecool — Ouvrez les fenêtres"
            action_text = "ouvrir les fenêtres pour rafraîchir la maison"
        else:
            title = f"{emoji} Freecool — Fermez les fenêtres"
            action_text = "fermer les fenêtres pour garder la fraîcheur"

        message = (
            f"{greeting}C'est le moment de {action_text}. "
            f"Intérieur : {data.indoor_temperature}°C · Extérieur : {data.outdoor_temperature}°C "
            f"(cible {data.ideal_temperature}°C)."
        )

        service_data = {
            "title": title,
            "message": message,
            "data": {
                "tag": NOTIFY_TAG,
                "notification_icon": icon,
                "channel": "Freecool",
                "color": "#03A9F4",
                "importance": "high",
            },
        }

        for target in targets:
            service = target.split(".", 1)[1] if target.startswith("notify.") else target
            try:
                await self.hass.services.async_call(
                    "notify", service, service_data, blocking=False
                )
            except Exception:  # noqa: BLE001
                _LOGGER.exception("Freecool: échec d'envoi de la notification vers %s", target)
