"""Button platform for HA Activity Grid.

A single 'Generate dashboard YAML' button per config entry. Pressing it
looks up this instance's actual day-sensor entity IDs from the entity
registry (not a hardcoded guess), builds the grid-card and badge-styles
YAML from them, and posts both as a persistent notification for
copy-paste into a dashboard editor.
"""
from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.entity import DeviceInfo

from .const import DOMAIN
from .yaml_templates import build_badge_yaml, build_grid_yaml

# The existing grid cards on your dashboards are 6 columns wide; the
# button caps at 6 days even if forecast_days is set higher, so the
# generated YAML matches what's already deployed. Edit here (or just
# hand-edit the generated YAML's day_entities list / column count) if
# you want a wider grid.
GRID_WIDTH = 6


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities):
    async_add_entities([GenerateDashboardYamlButton(entry)])


class GenerateDashboardYamlButton(ButtonEntity):
    """Posts ready-to-paste dashboard YAML as a persistent notification."""

    _attr_has_entity_name = True
    _attr_name = "Generate dashboard YAML"
    _attr_icon = "mdi:content-copy"

    def __init__(self, entry: ConfigEntry):
        self._entry = entry
        self._attr_unique_id = f"{entry.entry_id}_generate_yaml"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name="HA Activity Grid",
            manufacturer="Custom",
            model="Open-Meteo Activity Scoring",
            entry_type="service",
        )

    def _day_entity_ids(self) -> list[str]:
        """Resolve this entry's day-sensor entity IDs, ordered day 0..N.

        Reads the entity registry rather than guessing entity_ids from
        naming conventions, so this stays correct even if the sensors
        were renamed after setup.
        """
        registry = er.async_get(self.hass)
        entries = er.async_entries_for_config_entry(registry, self._entry.entry_id)

        indexed: list[tuple[int, str]] = []
        for entity_entry in entries:
            if entity_entry.domain != "sensor":
                continue
            unique_id = entity_entry.unique_id or ""
            if "_day_" not in unique_id:
                continue
            suffix = unique_id.rsplit("_day_", 1)[-1]
            if not suffix.isdigit():
                continue
            indexed.append((int(suffix), entity_entry.entity_id))

        indexed.sort(key=lambda pair: pair[0])
        return [entity_id for _, entity_id in indexed]

    async def async_press(self) -> None:
        day_entities = self._day_entity_ids()

        if not day_entities:
            message = (
                "Couldn't find any day sensors for this HA Activity Grid "
                "instance. Make sure the integration finished setting up "
                "and try again."
            )
        else:
            grid_days = day_entities[:GRID_WIDTH]
            today_entity = day_entities[0]
            grid_yaml = build_grid_yaml(grid_days)
            badge_yaml = build_badge_yaml(today_entity)
            message = (
                f"**Grid card** — paste as a new dashboard card "
                f"({len(grid_days)} days):\n\n"
                f"```yaml\n{grid_yaml}```\n\n"
                "**Badge separator styles** — paste into an existing "
                "bubble-card separator's `styles` field (replaces that "
                "key only):\n\n"
                f"```yaml\n{badge_yaml}```"
            )

        await self.hass.services.async_call(
            "persistent_notification",
            "create",
            {
                "title": "HA Activity Grid — dashboard YAML",
                "message": message,
                "notification_id": f"{self._entry.entry_id}_generated_yaml",
            },
            blocking=True,
        )
