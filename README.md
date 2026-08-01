# HA Activity Grid

A Home Assistant integration that replaces `weatherConditions.php` +
the `sensor.gh_weekly_weather_array` REST sensor. Pulls a daily forecast
from **Open-Meteo** (no API key needed) for a configured lat/long and
computes the same bike / grill / terrace suitability scoring the PHP
script used to compute from Pirate Weather data — just running natively
inside Home Assistant instead of polling an external endpoint.

## What it creates

One sensor per forecast day (default 8 days, configurable 1-16):

- `sensor.ha_activity_grid_today` (day 0)
- `sensor.ha_activity_grid_day_1` ... `sensor.ha_activity_grid_day_7`

Each sensor's **state** is that day's bike score (0-100+). Every other
computed value lives in **attributes**:

`dayOfWeek, date, conditionIcon, weather, mdi, temperatureHigh,
temperatureLow, tempMean, tempFeel, tempColor, tempScore, windSpeed,
windScore, windColor, uvIndex, precipType, precipProbability,
precipAccumulation, rainScore, bikeScore, grillScore, terraceScore,
bike, grill, terrace`

Note: the condition slug (e.g. `cloudy`, `rain`, `clear-day`) is under
`conditionIcon` / `weather`, not `icon` — `icon` is a reserved Home
Assistant attribute name (it overrides the entity's frontend icon), so
using it as a data field silently collides with the entity's own
`mdi:bike` icon.

`bike` / `grill` / `terrace` are the bucketed `RED` / `ORANGE` / `GREEN`
strings the existing dashboard card logic expects.

## Generating dashboard YAML

Alongside the day sensors, this integration creates one button entity:
`button.ha_activity_grid_generate_dashboard_yaml`.

Press it (from its entity page, or add it to a dashboard as a button
card) and it posts a persistent notification containing:

1. A full **grid card** (`custom:button-card`), sized to the first 6
   day sensors it finds for this instance.
2. A **badge separator styles** snippet - the `styles:` field to paste
   into an existing bubble-card separator to color its sub-buttons by
   today's bike/grill/terrace condition.

Both are generated from this instance's *actual* entity IDs (read from
the entity registry, not guessed from a naming convention), so the
output stays correct even after a rename or a `forecast_days` change.
Copy either block straight into a dashboard's YAML editor.

## Installing

### Option A — HACS custom repository (recommended, matches HA-Mini-Weather)

1. Push this folder's contents to a GitHub repo, e.g. `you/HA-Activity-Grid`.
2. In Home Assistant: HACS → the "..." menu → **Custom repositories** →
   add the repo URL, category **Integration**.
3. Search HACS for "HA Activity Grid" and install it.
4. Restart Home Assistant.
5. Settings → Devices & Services → **Add Integration** → "HA Activity Grid".
   Latitude/longitude default to your HA instance's home location — adjust
   if you want it centered elsewhere, then submit.

### Option B — manual copy (no GitHub repo needed)

1. Copy `custom_components/ha_activity_grid/` into your HA config's
   `custom_components/` directory (via Samba, the File Editor add-on,
   SSH, etc.), so you end up with
   `/config/custom_components/ha_activity_grid/manifest.json`.
2. Restart Home Assistant.
3. Settings → Devices & Services → **Add Integration** → "HA Activity Grid".

## After installing

Once the sensors exist and you've confirmed their entity IDs, the next
step is wiring up:

1. A 3-badge "Outdoor Activities" summary card (today only) for
   `amsterdam-mobile`.
2. A full 8-day grid card (same visual style as the existing
   "Outdoor Activities" button-card on `dashboard-weather`) for the
   bottom-left column of `dashboard-amsterdam`.

Come back and let me know once it's installed and I'll build those two
cards against the real entity IDs.
