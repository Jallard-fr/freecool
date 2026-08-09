"""Constants for the Freecool integration."""
from __future__ import annotations

DOMAIN = "freecool"

PLATFORMS = ["binary_sensor", "sensor", "switch"]

# Config / options keys
CONF_INDOOR_SENSOR = "indoor_sensor"
CONF_OUTDOOR_SENSOR = "outdoor_sensor"
CONF_IDEAL_TEMPERATURE = "ideal_temperature"
CONF_TOLERANCE = "tolerance"
CONF_MORNING_START = "morning_start"
CONF_MORNING_END = "morning_end"
CONF_EVENING_START = "evening_start"
CONF_EVENING_END = "evening_end"
CONF_ACTIVE_MONTHS = "active_months"
CONF_NOTIFY_PERSONS = "notify_persons"
CONF_NOTIFY_TARGETS = "notify_targets"

# Defaults
DEFAULT_IDEAL_TEMPERATURE = 22.0
DEFAULT_TOLERANCE = 1.0
DEFAULT_MORNING_START = "06:00:00"
DEFAULT_MORNING_END = "09:00:00"
DEFAULT_EVENING_START = "21:00:00"
DEFAULT_EVENING_END = "23:30:00"
# May through September (northern hemisphere summer season)
DEFAULT_ACTIVE_MONTHS = ["5", "6", "7", "8", "9"]

UPDATE_INTERVAL_MINUTES = 5

# Keywords used to auto-suggest indoor/outdoor sensors during setup
INDOOR_KEYWORDS = ["intérieur", "interieur", "interior", "indoor", "inside", "salon", "living"]
OUTDOOR_KEYWORDS = ["extérieur", "exterieur", "exterior", "outdoor", "outside", "dehors", "jardin"]

STATE_OPEN = "open"
STATE_CLOSED = "closed"

PERIOD_MORNING = "morning"
PERIOD_EVENING = "evening"

FRENCH_MONTHS = {
    "1": "Janvier",
    "2": "Février",
    "3": "Mars",
    "4": "Avril",
    "5": "Mai",
    "6": "Juin",
    "7": "Juillet",
    "8": "Août",
    "9": "Septembre",
    "10": "Octobre",
    "11": "Novembre",
    "12": "Décembre",
}

NOTIFICATION_ICONS = {
    STATE_OPEN: "mdi:window-open-variant",
    STATE_CLOSED: "mdi:window-closed-variant",
}

NOTIFICATION_EMOJI = {
    STATE_OPEN: "🪟",
    STATE_CLOSED: "🔒",
}

NOTIFY_TAG = "freecool_routine"

SIGNAL_FREECOOL_UPDATE = f"{DOMAIN}_update"
