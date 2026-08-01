"""Generates copy-paste-ready Lovelace card YAML for HA Activity Grid.

Kept as plain string templates (not yaml.dump) so the exact formatting,
JS template literals, and button-card [[[ ]]] syntax come out byte-for-byte
matching what a human would hand-write in the dashboard YAML editor.
Placeholders are substituted with str.replace rather than str.format/f-strings
because the JS body is full of literal `{` `}` characters that would
otherwise need constant escaping.
"""
from __future__ import annotations

_GRID_TEMPLATE = """type: custom:button-card
name: Outdoor Activities
show_name: false
show_icon: false
entity: __TODAY_ENTITY__
variables:
  day_entities:
__ENTITY_LIST__
styles:
  card:
    - background: rgba(0,0,0,0.05)
    - border-radius: 16px
    - padding: 20px 12px
    - display: grid
  name:
    - font-size: 18px
    - font-weight: 600
    - text-align: left
    - padding-bottom: 8px
    - grid-area: n
  custom_fields:
    grid:
      - grid-area: g
      - display: grid
      - grid-template-columns: repeat(__COLUMNS__, 1fr)
      - grid-template-rows: auto
      - gap: 4px
      - width: 100%
custom_fields:
  grid: |
    [[[
      const ids = variables.day_entities;
      const days = ids.map(id => hass.states[id]).filter(Boolean).map(s => s.attributes);
      if (!days.length) return '';
      const mdis   = ['mdi:bicycle','mdi:grill','mdi:beer','mdi:weather-windy',null];
      const fields = ['bike','grill','terrace','windColor','weatherIcon'];
      const colorMap = {
        'green':  { bg: '#4CAF50', fg: '#1a1a1a' },
        'orange': { bg: '#FF9800', fg: '#ffffff' },
        'red':    { bg: '#F44336', fg: '#ffffff' },
      };
      const tempMap = {
        'COLD':    { bg: '#00008B', fg: '#ffffff' },
        'COOL':    { bg: '#87CEEB', fg: '#1a1a1a' },
        'MILD':    { bg: '#FFD700', fg: '#1a1a1a' },
        'WARM':    { bg: '#FF7F50', fg: '#1a1a1a' },
        'HOT':     { bg: '#DC143C', fg: '#ffffff' },
        'VERY HOT':{ bg: '#FF0000', fg: '#ffffff' },
      };
      function chip(value, mdi) {
        const c = colorMap[value?.toLowerCase()] || { bg: '#e0e0e0', fg: '#555' };
        return `<div style="background:${c.bg};color:${c.fg};border-radius:8px;display:flex;align-items:center;justify-content:center;height:40px;width:55px">
          <ha-icon icon="${mdi}" style="--mdc-icon-size:30px;color:${c.fg};"></ha-icon>
        </div>`;
      }
      function weatherChip(d) {
        const c = tempMap[d.tempFeel?.toUpperCase()] || { bg: '#e0e0e0', fg: '#555' };
        return `<div style="background:${c.bg};color:${c.fg};border-radius:8px;display:flex;flex-direction:column;align-items:center;justify-content:center;height:60px;width:55px;gap:4px;">
          <ha-icon icon="${d.mdi}" style="--mdc-icon-size:30px;color:${c.fg};"></ha-icon>
          <span style="font-size:11px;font-weight:600;line-height:1.5;">${d.tempFeel}</span>
        </div>`;
      }
      function headerCell(day) {
        return `<div style="text-align:center;font-size:16px;font-weight:700;color:var(--primary-text-color);height:24px;display:flex;align-items:center;justify-content:center;">${day.dayOfWeek.substring(0,3)}</div>`;
      }
      let out = '<div style="display:contents">';
      days.forEach(d => out += headerCell(d));
      fields.forEach((field, fi) => {
        days.forEach(d => {
          if (field === 'weatherIcon') {
            out += weatherChip(d);
          } else {
            out += chip(d[field], mdis[fi]);
          }
        });
      });
      out += '</div>';
      return out;
    ]]]
"""

_BADGE_TEMPLATE = """styles: "${(() => {
  const sensor = hass.states['__TODAY_ENTITY__'];
  const a = sensor ? sensor.attributes : null;
  const bikeCol = a ? a.bike.toLowerCase() : 'grey';
  const beerCol = a ? a.terrace.toLowerCase() : 'grey';
  const grillCol = a ? a.grill.toLowerCase() : 'grey';

  return `
    .bubble-sub-button-1 {
      background-color: ${bikeCol} !important;
    }
    .bubble-sub-button-2 {
      background-color: ${beerCol} !important;
    }
    .bubble-sub-button-3 {
      background-color: ${grillCol} !important;
    }
    /* Ensure the icons remain visible (white/black) on the colored background */
    .bubble-sub-button-icon {
      --mdc-icon-size: 20px;
      color: white !important;
    }
  `;
})()}
"
# Paste the 'styles:' line above into an existing bubble-card separator's
# config (it replaces that card's own 'styles' key) - it only sets colors
# on sub-buttons 1/2/3, it doesn't create the separator or its sub_button
# icons themselves.
"""


def build_grid_yaml(day_entities: list[str]) -> str:
    """Grid card YAML sized to however many day entities are passed in."""
    entity_list = "\n".join(f"    - {entity_id}" for entity_id in day_entities)
    return (
        _GRID_TEMPLATE
        .replace("__TODAY_ENTITY__", day_entities[0])
        .replace("__ENTITY_LIST__", entity_list)
        .replace("__COLUMNS__", str(len(day_entities)))
    )


def build_badge_yaml(today_entity: str) -> str:
    """Badge-separator 'styles' field YAML, keyed to a single day entity (today)."""
    return _BADGE_TEMPLATE.replace("__TODAY_ENTITY__", today_entity)
