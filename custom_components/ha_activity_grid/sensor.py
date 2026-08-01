"""Sensor platform for HA Activity Grid.

Creates one sensor per forecast day (sensor.activity_grid_day_0 ...
day_N). Each sensor's state is that day's bike score; every other
computed field (grill/terrace scores, colors, temp feel, icon, etc.)
lives in attributes, matching the shape the old PHP script's
`weather_array` produced so existing dashboard card logic can be
reused with minimal changes.
"""
from __future__ import annotations

from homeassistant.components.sensor import SensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import CONF_FORECAST_DAYS, DEFAULT_FORECAST_DAYS, DOMAIN


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities):
    coordinator = hass.data[DOMAIN][entry.entry_id]
    data = {**entry.data, **entry.options}
    forecast_days = data.get(CONF_FORECAST_DAYS, DEFAULT_FORECAST_DAYS)

    entities = [
        ActivityGridDaySensor(coordinator, entry, day_index)
        for day_index in range(forecast_days)
    ]
    async_add_entities(entities)


class ActivityGridDaySensor(CoordinatorEntity, SensorEntity):
    """One forecast day's activity scoring, as computed by the coordinator."""

    _attr_has_entity_name = True
    _attr_native_unit_of_measurement = "score"
    _attr_icon = "mdi:bike"

    def __init__(self, coordinator, entry: ConfigEntry, day_index: int):
        super().__init__(coordinator)
        self.day_index = day_index
        self._entry = entry
        self._attr_unique_id = f"{entry.entry_id}_day_{day_index}"
        self._attr_translation_key = "activity_grid_day"
        self._attr_translation_placeholders = {"day": str(day_index)}
        self._attr_name = f"Day {day_index}" if day_index > 0 else "Today"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name="HA Activity Grid",
            manufacturer="Custom",
            model="Open-Meteo Activity Scoring",
            entry_type="service",
        )

    @property
    def _day_data(self) -> dict | None:
        if not self.coordinator.data or self.day_index >= len(self.coordinator.data):
            return None
        return self.coordinator.data[self.day_index]

    @property
    def native_value(self):
        day = self._day_data
        return day["bikeScore"] if day else None

    @property
    def extra_state_attributes(self):
        day = self._day_data
        if not day:
            return {}
        # Everything except bikeScore itself (already the state) stays
        # available as an attribute for dashboard cards to consume.
        # Defensively drop 'icon' even if it ever reappears upstream -
        # it's a reserved HA attribute name (frontend icon override) and
        # will silently clobber/be clobbered rather than erroring.
        return {k: v for k, v in day.items() if k != "icon"}

    @property
    def available(self) -> bool:
        return super().available and self._day_data is not None
