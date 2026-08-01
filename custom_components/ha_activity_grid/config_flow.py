"""Config flow for HA Activity Grid."""
from __future__ import annotations

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.core import callback

from .const import (
    CONF_FORECAST_DAYS,
    CONF_LATITUDE,
    CONF_LONGITUDE,
    CONF_UPDATE_INTERVAL,
    DEFAULT_FORECAST_DAYS,
    DEFAULT_UPDATE_INTERVAL_MINUTES,
    DOMAIN,
)


class ActivityGridConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle initial setup. Lat/long default to this HA instance's home
    location, so nothing is hardcoded - it's passed in at setup and can
    be changed later via the options flow."""

    VERSION = 1

    async def async_step_user(self, user_input=None):
        errors = {}
        if user_input is not None:
            await self.async_set_unique_id(
                f"{user_input[CONF_LATITUDE]}_{user_input[CONF_LONGITUDE]}"
            )
            self._abort_if_unique_id_configured()
            return self.async_create_entry(title="HA Activity Grid", data=user_input)

        default_lat = self.hass.config.latitude
        default_lon = self.hass.config.longitude

        schema = vol.Schema(
            {
                vol.Required(CONF_LATITUDE, default=default_lat): vol.Coerce(float),
                vol.Required(CONF_LONGITUDE, default=default_lon): vol.Coerce(float),
                vol.Required(CONF_FORECAST_DAYS, default=DEFAULT_FORECAST_DAYS): vol.All(
                    vol.Coerce(int), vol.Range(min=1, max=16)
                ),
                vol.Required(
                    CONF_UPDATE_INTERVAL, default=DEFAULT_UPDATE_INTERVAL_MINUTES
                ): vol.All(vol.Coerce(int), vol.Range(min=15, max=1440)),
            }
        )
        return self.async_show_form(step_id="user", data_schema=schema, errors=errors)

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return ActivityGridOptionsFlow(config_entry)


class ActivityGridOptionsFlow(config_entries.OptionsFlow):
    """Lets latitude/longitude/forecast_days/update_interval be changed
    after setup without deleting and re-adding the integration."""

    def __init__(self, config_entry):
        self.config_entry = config_entry

    async def async_step_init(self, user_input=None):
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)

        current = {**self.config_entry.data, **self.config_entry.options}
        schema = vol.Schema(
            {
                vol.Required(
                    CONF_LATITUDE, default=current.get(CONF_LATITUDE, self.hass.config.latitude)
                ): vol.Coerce(float),
                vol.Required(
                    CONF_LONGITUDE, default=current.get(CONF_LONGITUDE, self.hass.config.longitude)
                ): vol.Coerce(float),
                vol.Required(
                    CONF_FORECAST_DAYS, default=current.get(CONF_FORECAST_DAYS, DEFAULT_FORECAST_DAYS)
                ): vol.All(vol.Coerce(int), vol.Range(min=1, max=16)),
                vol.Required(
                    CONF_UPDATE_INTERVAL,
                    default=current.get(CONF_UPDATE_INTERVAL, DEFAULT_UPDATE_INTERVAL_MINUTES),
                ): vol.All(vol.Coerce(int), vol.Range(min=15, max=1440)),
            }
        )
        return self.async_show_form(step_id="init", data_schema=schema)
