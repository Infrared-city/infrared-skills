# Interior: energy balance (`energy-balance`)

The heating and cooling energy **need** of each zone over one year, from an hourly room model
(ISO 13790 hourly method). It is not delivered energy: no boiler, heat pump or chiller efficiency
applies. The annual model, the heat wave, the design loads and own wall layers are validated against
EnergyPlus. For API and SDK users only (SDK 1.3 or later). Call code: [../python/interior.md](../python/interior.md).

SDK 1.0 and 1.1 send the old monthly method. The server refuses it with HTTP 422: upgrade.

## Modes

| Mode | Request member | Gives |
|---|---|---|
| Annual need (default) | none | kWh/m2 a for each zone, also the 12 monthly sums |
| Annual with own layers | `annual_model=EnergyAnnualModel(layers=HeatWaveLayers(...))` | the same, with the mass of your wall, roof, floor, partition and slab layers |
| Design loads | `sizing=EnergySizing(...)` (needs `annual_model.layers`) | design heating and cooling load of each zone, W (`result.sizing`) |
| Heat wave | `heat_wave={...}` | free-running room temperatures in a window of days |

Do not give `annual_model` with `heat_wave`. The server refuses that, and `sizing` without
layers, with HTTP 422 before the job runs. Check `converged` before you use a design peak.
`EnergySizing` members are all optional: `ddy` (the DDY file text; default: design days from the
weather), `heating_method` (`"en-12831"` default, or `"hw8"`), factors, and room options.

## Inputs

- **Area run (main path):** `run_area_and_wait(eb, polygon, buildings=...)`. The engine makes the zones
  from each building mesh (`zoning`: `"storeys"` (default) or `"perimeter-core"`, `storey_height`
  3 m), or takes your own rooms (`analytical_model`, each zone names its `building`), or both.
  Terrain, context, installations, trees and ground materials of the area shade the buildings.
- **Weather:** one full hourly year (8760 or 8784 values) of dry-bulb temperature and the three solar
  series. `EnergyBalanceModelRequest.from_weather(parse_epw("site.epw"), ...)` fills them and the
  optional sky radiation, pressure, wind speed and humidity. Other weather is refused before any job.
- **Settings:** `energy_settings=EnergySettings(...)` (U-values, glazing, set-points, gains,
  ventilation, `heat_recovery`, `airtightness`, `construction_class`), `energy_operation`,
  `energy_schedules`. With no settings the model computes a typical new building.
- **Presets:** `construction_preset` and `use_preset` (`dwelling@2`, `office@2`, `school@2`,
  `retail@2`); `list_energy_presets()` lists them. A value you give beside a preset wins.
- **One building's own values:** put `energy-settings` in the attributes of that building.

Defaults: walls 0.28, flat roofs 0.24, ground floors 0.28 W/m2K. Glazing U 1.1, g-value 0.60,
frame fraction 0.30. Set-points 20 and 26 C. Window share 0.30 per facing. The guide table
"What you can set for energy" lists every name, unit and default.

## Heat wave

Rooms run free (no heating, no cooling) through a window of days, after warm-up days.
Default window: the hottest 7 days of the weather (at most 31 days, `"MM-DD"`).
Options: `night_ventilation`, `solar_shading`, `cooling` (a room unit), `layers`, `comfort`.
Per room you get the peak air, operative, SET, PET and UTCI temperatures, hours over 26 and 31 C,
hot nights, CIBSE TM59 night hours and EN 16798 adaptive hours. The annual values are empty.
A run with more than 25 million hourly values (rooms x hours x 7) has no hourly profile
(`ENERGY_HEATWAVE_HOURLY_CAPPED`): give a shorter window or a smaller area.

## Rules and limits

- Keep one building whole in one request. A storey sent alone loses heat through its slabs.
- One job carries at most 4000 zones. A larger building is one job of its own.
- Zones with no `building` do not run on an area.
- The fast price counts 10 zones per building. `preview_area(..., exact=True)` plans the real jobs.
  A heat-wave run costs the same as an annual run.
- An area run takes no payload keys `rooms`, `barriers`, `openings` or `buildings`: give the buildings
  as the buildings layer of the call. Those keys are for a single job (`client.analyses.execute`).

## Result

`EnergyAreaResult`: `result.buildings()` gives one row per building (`building_id`, `heating_kwh`,
`cooling_kwh`, ...). `result.heat_wave` holds the heat-wave values (`None` for an annual run).
`result.sizing["heating.load-w"]` holds the design loads (an empty map for other modes).
Warnings: `HOURLY_SKY_DEFAULT`, `ENERGY_BUILDING_SETTINGS_IGNORED`, `AUTO_ZONES_FAILED`,
`BUILDING_OVER_ZONE_CAP`, `ENERGY_HEATWAVE_HUMIDITY_DEFAULT`, `ENERGY_HEATWAVE_RANGE`.
