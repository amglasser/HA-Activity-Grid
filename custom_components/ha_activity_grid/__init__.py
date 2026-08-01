"""HA Activity Grid: Open-Meteo based bike/grill/terrace activity scoring.

Internal replacement for the old weatherConditions.php + PirateWeather
REST-sensor pipeline. Same scoring math, ported to Python, running as a
first-class HA integration instead of polling an external PHP endpoint.
"""
from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from .const import (
    CONF_FORECAST_DAYS,
    CONF_LATITUDE,
    CONF_LONGITUDE,
    CONF_UPDATE_INTERVAL,
    DEFAULT_FORECAST_DAYS,
    DEFAULT_UPDATE_INTERVAL_MINUTES,
    DOMAIN,
)
from .coordinator import ActivityGridCoordinator

PLATFORMS = ["sensor", "button"]


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    data = {**entry.data, **entry.options}

    coordinator = ActivityGridCoordinator(
        hass,
        latitude=data[CONF_LATITUDE],
        longitude=data[CONF_LONGITUDE],
        forecast_days=data.get(CONF_FORECAST_DAYS, DEFAULT_FORECAST_DAYS),
        update_interval_minutes=data.get(CONF_UPDATE_INTERVAL, DEFAULT_UPDATE_INTERVAL_MINUTES),
    )
    await coordinator.async_config_entry_first_refresh()

    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = coordinator

    entry.async_on_unload(entry.add_update_listener(_async_update_listener))

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def _async_update_listener(hass: HomeAssistant, entry: ConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        hass.data[DOMAIN].pop(entry.entry_id)
    return unload_ok
