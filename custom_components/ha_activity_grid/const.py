"""Constants for HA Activity Grid.

This is a port of the scoring logic originally implemented in
weatherConditions.php (which used Pirate Weather). The same weighted
bike / grill / terrace scoring is preserved exactly; only the data
source (Open-Meteo) and the icon-resolution step are new.
"""

DOMAIN = "ha_activity_grid"

CONF_LATITUDE = "latitude"
CONF_LONGITUDE = "longitude"
CONF_FORECAST_DAYS = "forecast_days"
CONF_UPDATE_INTERVAL = "update_interval_minutes"

DEFAULT_FORECAST_DAYS = 8
DEFAULT_UPDATE_INTERVAL_MINUTES = 180  # matches the PHP's 3-hour cache TTL

OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"

DAILY_PARAMS = [
    "weather_code",
    "temperature_2m_max",
    "temperature_2m_min",
    "precipitation_sum",
    "precipitation_probability_max",
    "rain_sum",
    "showers_sum",
    "snowfall_sum",
    "wind_speed_10m_max",
    "wind_direction_10m_dominant",
    "uv_index_max",
    "sunrise",
    "sunset",
]

# --- Condition base scores + icon, ported 1:1 from $conditionData in the PHP ---
CONDITION_DATA = {
    "clear-day":             {"bike": 100, "grill": 100, "terrace": 100, "mdi": "mdi:weather-sunny"},
    "clear-night":           {"bike": 100, "grill": 100, "terrace": 100, "mdi": "mdi:weather-night"},
    "thunderstorm":          {"bike": 0,   "grill": 0,   "terrace": 0,   "mdi": "mdi:weather-lightning-rainy"},
    "rain":                  {"bike": 0,   "grill": 0,   "terrace": 0,   "mdi": "mdi:weather-rainy"},
    "snow":                  {"bike": 0,   "grill": 0,   "terrace": 0,   "mdi": "mdi:weather-snowy-heavy"},
    "sleet":                 {"bike": 0,   "grill": 0,   "terrace": 0,   "mdi": "mdi:weather-snowy-rainy"},
    "wind":                  {"bike": 70,  "grill": 80,  "terrace": 40,  "mdi": "mdi:weather-windy"},
    "fog":                   {"bike": 60,  "grill": 60,  "terrace": 30,  "mdi": "mdi:weather-fog"},
    "cloudy":                {"bike": 100, "grill": 100, "terrace": 60,  "mdi": "mdi:weather-cloudy"},
    "partly-cloudy-day":     {"bike": 100, "grill": 100, "terrace": 100, "mdi": "mdi:weather-partly-cloudy"},
    "partly-cloudy-night":   {"bike": 100, "grill": 100, "terrace": 100, "mdi": "mdi:weather-night-partly-cloudy"},
    "hail":                  {"bike": 0,   "grill": 0,   "terrace": 0,   "mdi": "mdi:weather-hail"},
}

# Icon-specific score penalties applied after the weighted blend, ported 1:1.
ICON_PENALTIES = {
    "rain":         {"bike": -30, "grill": -30, "terrace": -40},
    "snow":         {"bike": -30, "grill": -10, "terrace": -40},
    "sleet":        {"bike": -40, "grill": -40, "terrace": -40},
    "hail":         {"bike": -40, "grill": -40, "terrace": -40},
    "thunderstorm": {"bike": -40, "grill": -40, "terrace": -40},
}

# WMO weather_code -> base icon. Open-Meteo has no distinct "wind" or
# day/night split for daily data; wind is applied as an override below,
# and daily icons always resolve to the *-day variant.
WMO_ICON_MAP = {
    0: "clear-day",
    1: "clear-day",
    2: "partly-cloudy-day",
    3: "cloudy",
    45: "fog",
    48: "fog",
    51: "rain",
    53: "rain",
    55: "rain",
    56: "sleet",
    57: "sleet",
    61: "rain",
    63: "rain",
    65: "rain",
    66: "sleet",
    67: "sleet",
    71: "snow",
    73: "snow",
    75: "snow",
    77: "snow",
    80: "rain",
    81: "rain",
    82: "rain",
    85: "snow",
    86: "snow",
    95: "thunderstorm",
    96: "hail",
    99: "hail",
}

# Wind-speed threshold (m/s) above which a clear/partly-cloudy/cloudy day
# is re-flagged as "wind" instead, mirroring Pirate Weather's dedicated
# wind icon. ~11 m/s ≈ 40 km/h ≈ fresh breeze / early gale on the
# Beaufort scale.
WIND_OVERRIDE_MS = 11.0
WIND_OVERRIDE_ELIGIBLE_ICONS = {"clear-day", "partly-cloudy-day", "cloudy"}

TEMP_COLOR = "#191970"  # noqa: keep default sentinel documented below

# Temperature bands. PHP evaluates these as a sequence of independent
# `if` statements (not elseif), so the *last* matching (highest)
# threshold wins - i.e. pick the highest band whose floor is <= tempMean.
TEMP_BANDS = [
    (float("-inf"), "FRIGID", 0, "#191970"),
    (0, "COLD", 30, "#00008B"),
    (6, "COOL", 50, "#6495ED"),
    (13, "COOL", 70, "#87CEEB"),
    (14, "MILD", 80, "#FFD700"),
    (19, "WARM", 100, "#FF7F50"),
    (26, "HOT", 95, "#DC143C"),
    (30, "VERY HOT", 90, "#FF0000"),
]

WIND_COLOR_BANDS = [
    (15, "red"),
    (5, "orange"),
    (float("-inf"), "green"),
]

# Final bucket thresholds for the badge/grid coloring.
BIKE_RED_BELOW = 60
BIKE_GREEN_ABOVE = 90
GRILL_RED_BELOW = 60
GRILL_GREEN_ABOVE = 90
TERRACE_RED_BELOW = 60
TERRACE_GREEN_AT_OR_ABOVE = 85
