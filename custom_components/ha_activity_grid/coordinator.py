"""Data coordinator for HA Activity Grid.

Fetches an Open-Meteo daily forecast for a configured lat/long and
computes the same bike / grill / terrace suitability scores that
weatherConditions.php used to compute from Pirate Weather data.
"""
from __future__ import annotations

import logging
import math
from datetime import timedelta

import aiohttp
import async_timeout

from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import (
    BIKE_GREEN_ABOVE,
    BIKE_RED_BELOW,
    CONDITION_DATA,
    DAILY_PARAMS,
    GRILL_GREEN_ABOVE,
    GRILL_RED_BELOW,
    ICON_PENALTIES,
    OPEN_METEO_URL,
    TEMP_BANDS,
    TERRACE_GREEN_AT_OR_ABOVE,
    TERRACE_RED_BELOW,
    WIND_COLOR_BANDS,
    WIND_OVERRIDE_ELIGIBLE_ICONS,
    WIND_OVERRIDE_MS,
    WMO_ICON_MAP,
)

_LOGGER = logging.getLogger(__name__)


def _resolve_icon(weather_code: int, wind_speed_ms: float) -> str:
    icon = WMO_ICON_MAP.get(weather_code, "cloudy")
    if wind_speed_ms >= WIND_OVERRIDE_MS and icon in WIND_OVERRIDE_ELIGIBLE_ICONS:
        return "wind"
    return icon


def _precip_type(rain_sum: float, showers_sum: float, snowfall_sum: float) -> str:
    # snowfall_sum from Open-Meteo is in cm; treat any nonzero as snow.
    if snowfall_sum and snowfall_sum > 0:
        return "snow"
    if (rain_sum or 0) + (showers_sum or 0) > 0:
        return "rain"
    return "none"


def _rain_score(precip_type: str, precip_probability: float, precip_accumulation_mm: float) -> float:
    """Port of the PHP rainScore calculation.

    PHP compared precipAccumulation (mm) against 0.2 and scaled by 1/0.3,
    which are Pirate Weather-mm-scale constants. Kept as-is for parity.
    """
    if precip_type == "rain":
        if precip_accumulation_mm < 0.2:
            probability = (precip_probability or 0) / 100.0  # Open-Meteo gives 0-100
            return 1 - (probability * precip_accumulation_mm * (1 / 0.3))
        return 0.0
    return 1.0


def _temp_band(temp_mean: float):
    band = TEMP_BANDS[0]
    for floor, feel, score, color in TEMP_BANDS:
        if temp_mean >= floor:
            band = (floor, feel, score, color)
    return band[1], band[2], band[3]


def _wind_color(wind_speed_ms: float) -> str:
    for floor, color in WIND_COLOR_BANDS:
        if wind_speed_ms > floor:
            return color
    return "green"


def _bucket(value: float, red_below: float, green_at_or_above: float, green_strictly_above: bool) -> str:
    if value < red_below:
        return "RED"
    if green_strictly_above:
        if value > green_at_or_above:
            return "GREEN"
    else:
        if value >= green_at_or_above:
            return "GREEN"
    return "ORANGE"


class ActivityGridCoordinator(DataUpdateCoordinator):
    """Fetches Open-Meteo and computes per-day activity scores."""

    def __init__(self, hass, latitude: float, longitude: float, forecast_days: int, update_interval_minutes: int):
        super().__init__(
            hass,
            _LOGGER,
            name="ha_activity_grid",
            update_interval=timedelta(minutes=update_interval_minutes),
        )
        self.latitude = latitude
        self.longitude = longitude
        self.forecast_days = forecast_days

    async def _async_update_data(self):
        params = {
            "latitude": self.latitude,
            "longitude": self.longitude,
            "daily": ",".join(DAILY_PARAMS),
            "wind_speed_unit": "ms",
            "timezone": "auto",
            "forecast_days": self.forecast_days,
        }
        try:
            async with async_timeout.timeout(20):
                session = aiohttp.ClientSession()
                try:
                    async with session.get(OPEN_METEO_URL, params=params) as resp:
                        if resp.status != 200:
                            raise UpdateFailed(f"Open-Meteo returned HTTP {resp.status}")
                        payload = await resp.json()
                finally:
                    await session.close()
        except (aiohttp.ClientError, TimeoutError) as err:
            raise UpdateFailed(f"Error contacting Open-Meteo: {err}") from err

        daily = payload.get("daily")
        if not daily or "time" not in daily:
            raise UpdateFailed("Unexpected Open-Meteo response format")

        return self._compute_days(daily)

    def _compute_days(self, daily: dict) -> list[dict]:
        days = []
        times = daily["time"]

        for i, date_str in enumerate(times):
            weather_code = daily["weather_code"][i]
            temp_high = daily["temperature_2m_max"][i]
            temp_low = daily["temperature_2m_min"][i]
            precip_sum = daily["precipitation_sum"][i] or 0.0
            precip_probability = daily["precipitation_probability_max"][i] or 0
            rain_sum = daily["rain_sum"][i] or 0.0
            showers_sum = daily["showers_sum"][i] or 0.0
            snowfall_sum = daily["snowfall_sum"][i] or 0.0
            wind_speed = daily["wind_speed_10m_max"][i] or 0.0
            uv_index = daily.get("uv_index_max", [None] * len(times))[i]

            precip_type = _precip_type(rain_sum, showers_sum, snowfall_sum)
            icon = _resolve_icon(weather_code, wind_speed)
            condition = CONDITION_DATA.get(icon, CONDITION_DATA["cloudy"])

            rain_score = _rain_score(precip_type, precip_probability, precip_sum)

            bike_condition_rain = condition["bike"] * rain_score
            grill_condition_rain = condition["grill"] * rain_score
            terrace_condition_rain = condition["terrace"] * rain_score

            wind_score = 100 - (wind_speed * 2)
            temp_mean = ((temp_high * 6) + temp_low) / 7
            temp_feel, temp_score, temp_color = _temp_band(temp_mean)
            wind_color = _wind_color(wind_speed)

            try:
                temp_log = math.log(temp_mean, 22) if temp_mean > 0 else None
            except ValueError:
                temp_log = None

            bike_score = (0.85 * bike_condition_rain) + (0.05 * temp_score) + (0.1 * wind_score)
            grill_score = (0.7 * grill_condition_rain) + (0.2 * temp_score) + (0.1 * wind_score)
            terrace_score = (0.3 * terrace_condition_rain) + (0.55 * temp_score) + (0.15 * wind_score)

            penalty = ICON_PENALTIES.get(icon)
            if penalty:
                bike_score += penalty["bike"]
                grill_score += penalty["grill"]
                terrace_score += penalty["terrace"]

            bike_bucket = _bucket(bike_score, BIKE_RED_BELOW, BIKE_GREEN_ABOVE, green_strictly_above=True)
            grill_bucket = _bucket(grill_score, GRILL_RED_BELOW, GRILL_GREEN_ABOVE, green_strictly_above=True)
            terrace_bucket = _bucket(
                terrace_score, TERRACE_RED_BELOW, TERRACE_GREEN_AT_OR_ABOVE, green_strictly_above=False
            )

            day_of_week = _day_of_week(date_str)

            days.append(
                {
                    "date": date_str,
                    "dayOfWeek": day_of_week,
                    "daysFromToday": i,
                    "conditionIcon": icon,
                    "weather": icon,
                    "mdi": condition["mdi"],
                    "temperatureHigh": temp_high,
                    "temperatureLow": temp_low,
                    "tempMean": round(temp_mean, 2),
                    "tempLog": round(temp_log, 4) if temp_log is not None else None,
                    "tempFeel": temp_feel,
                    "tempColor": temp_color,
                    "tempScore": temp_score,
                    "windSpeed": wind_speed,
                    "windScore": round(wind_score, 2),
                    "windColor": wind_color,
                    "uvIndex": uv_index,
                    "precipType": precip_type,
                    "precipProbability": precip_probability,
                    "precipAccumulation": precip_sum,
                    "rainScore": round(rain_score, 4),
                    "bikeConditionRainScore": round(bike_condition_rain, 2),
                    "grillConditionRainScore": round(grill_condition_rain, 2),
                    "terraceConditionRainScore": round(terrace_condition_rain, 2),
                    "bikeScore": round(bike_score, 2),
                    "grillScore": round(grill_score, 2),
                    "terraceScore": round(terrace_score, 2),
                    "bike": bike_bucket,
                    "grill": grill_bucket,
                    "terrace": terrace_bucket,
                }
            )

        return days


def _day_of_week(date_str: str) -> str:
    import datetime

    return datetime.date.fromisoformat(date_str).strftime("%a")
