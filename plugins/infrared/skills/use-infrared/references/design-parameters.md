# Design and input parameters

What a designer can change, and which results it moves. Use it to plan
design options and operations ([app-design](app-design.md)) and to check
that a variant really changes the physics: a variant that only changes a
label gives the same numbers.

Field names are Python (`snake_case`); TypeScript uses camelCase of the
same names. Defaults are from SDK 1.3 (preview); items marked **1.3** are
not in 1.0. Exact signatures: the analysis pages and the docs site.

## Contents
1. Outdoor: geometry and materials
2. Installations (canopies, sails, pergolas, PV)
3. Rooms: daylight factor
4. Rooms: energy balance (annual)
5. Rooms: heat-wave week (operations) — 1.3
6. Run inputs and settings
7. What you cannot set

Analyses: W wind speed, PWC pedestrian wind comfort, SH sun hours, DA
daylight availability, SVF sky view, SR solar radiation, UTCI, TCS comfort
statistics, DF daylight factor, EB energy balance.

## 1. Outdoor: geometry and materials

| Change | Field | Moves | Notes |
|---|---|---|---|
| Massing: add, remove, raise a building | `buildings` meshes | all | Closed meshes, metres, one frame |
| Facade and roof material | per building `material`, `roof-material`: a preset with optional `rho-solar`, `emissivity`, `pv-efficiency` (1.3) | UTCI, TCS, SR | Roof material counts for UTCI with `physics="advanced"` |
| Trees: add, remove, size | `vegetation` points with `genus`, `height`, `crownDiameter` (diameter) | W, SH, DA, SVF, SR, UTCI, TCS | Without a size the SDK uses 6 m × 4 m and warns. Per-tree `transmissivity`, `transmissivity-leaf-off` |
| Ground surfaces | `ground_materials` by name (`asphalt`, `concrete`, `soil`, `vegetation`, `water`); per feature `albedo`, `dt-max`, `irrigated`, `soil-moisture` (1.3) | UTCI, TCS, SR | |
| Terrain | `ground_geometry`, `terrain_alignment` (`as-is`, `auto-align`, `assume-aligned`) | all but W, PWC | Unset: the SDK seats buildings on the terrain and warns when unsure |
| Far shade | `context_geometry`; `context_reach_m` (600 m), `far_context` (`"height"`, `"off"`) (1.3) | SH, DA, SVF, SR, UTCI, TCS | Hills and towers far away still shade at low sun |
| Global material controls | `wall_albedo`, `wall_absorptivity`, `canopy_transmissivity`, `ground_albedo`, `ground_dt_max` | UTCI, TCS | A quick what-if before you model materials per surface |

## 2. Installations (canopies, sails, pergolas, PV)

The SDK has no canopy or PV object. An installation is a thin two-sided
mesh in `installations` (metres, building frame) with an optional
`material`: a preset plus `transmittance` 0–1 for sails and meshes, or
`pv-efficiency` 0–0.4 for panels. Presets include `shade-sail-light`,
`shade-sail-dark`, `shade-mesh`, `pv`, `metal`, `wood`, `green-climbing`,
`light-roof`, `green-roof-extensive`, `glass`.

- Seen by UTCI, TCS, SR and DA as shade (with transmittance); by SH as
  opaque; by DF and EB as an opaque occluder. Wind drops installations
  with a warning.
- Solar radiation reports `pv_yield` per installation.
- Give installations in one place only: on the call, in layers, or on
  the request.

## 3. Rooms: daylight factor

| Change | Field | Notes |
|---|---|---|
| Walls, slabs, windows | `barriers`, `openings` (or gbXML via `read_gbxml`) | Window glazing comes only from `openings` |
| Rooms | `rooms` (1.3; 1.0 `spatial_volumes`) | Needed for per-room values |
| Glass light transmittance | `glazing_transmittance` (0.63) or per opening | Solar-control glass lowers it |
| Window size | `window_area` | |
| Surface finishes | `room_reflectances` (floor 0.2, walls 0.5, ceiling 0.7) | |
| Outside | `context_geometry`, `ground_geometry`, `installations`, `daylight_bounces` (1 or 2) with `ground_albedo` | Without neighbours a room looks too bright |
| Sensor grid | `grid_size` (0.5 m), `analysis_height` (0.8 m) | |

Results: value per sensor in %, per-room mean, min and max.

## 4. Rooms: energy balance (annual)

| Change | Field | Defaults |
|---|---|---|
| Insulation | `energy_settings.u_values`: `ext_wall`, `flat_roof`, `ground_floor`, `door` | 0.28, 0.24, 0.28 W/m²K |
| Glazing | `energy_settings.glazing`: `u_value`, `shgc`, `frame_fraction`, `frame_u_value` | 1.1, 0.60, 0.30, 1.4 |
| Use | `energy_settings.occupancy`: `heating_setpoint`, `cooling_setpoint`, `internal_gains`, `ventilation_per_floor_area` | 20 °C, 26 °C, 2.55 W/m², 0.85 m³/(h·m²) |
| Air and mass | `airtightness.n50`, `ach_infiltration`, `heat_recovery` (0–0.95), `construction_class`, `internal_heat_capacity` | medium mass |
| Presets | `construction_preset`, `use_preset` (`list_energy_presets()`) | |
| Schedules | `energy_operation` (continuous or intermittent, hours, days); `energy_schedules` (hourly setpoints, gains and ventilation factors, weekday and weekend) | |
| Zoning (area runs) | `zoning`: `storeys` or `perimeter-core`, `wwr`, `perimeter_depth` | |
| Context | trees (leaf-off in winter), `ground_materials`, `context_geometry`, `installations` | |

Results: annual and monthly heating and cooling need per zone (kWh),
floor area. This is energy need, not delivered energy; there is no
heating or cooling system model.

## 5. Rooms: heat-wave week (operations) — 1.3

`heat_wave=HeatWave(...)` runs an hourly room model for one week (default:
the hottest 7 days of the weather year, `warm_up_days` 7). It replaces the
annual values. This is where operations live:

| Operation | Field |
|---|---|
| Night ventilation, window opening | `night_ventilation`: single-sided or cross, `opening_fraction`, `opening_height`, `schedule` (22–07), `only_when_cooler`, `fan_ach` |
| Blinds, shutters, film | `solar_shading`: `type` (external shutter, external blind, internal blind, film), `schedule`, `close_above_irradiance`, `orientations` |
| Room air conditioner | `cooling`: `type` (portable, split, ideal), `capacity`, `setpoint`, `schedule`, `rooms` |
| Wall, roof, floor build-up | `layers`: `thickness`, `conductivity`, `density`, `specific_heat` |
| Occupant | `comfort`: `air_speed`, `clothing`, `metabolic_rate` |

Results per room: peak air and operative temperature (and hour), SET,
PET, UTCI, hours and Kelvin-hours above 26 and 31 °C, hot nights, TM59
night hours, EN 16798 hours, mean air change; optional hourly profile.

## 6. Run inputs and settings

| Input | Field | Moves | Notes |
|---|---|---|---|
| Weather (station) | `client.weather.get_weather_file_from_location`, `filter_weather_data`, then `from_weatherfile_payload` | UTCI, TCS, SR | TypeScript: `weatherData` in the input |
| Weather (own file) | `parse_epw`; EB: `EnergyBalanceModelRequest.from_weather` | UTCI, TCS, SR, EB | EB needs a full year (8760 or 8784 hours) |
| Future climate | any morphed or generated EPW | same | The SDK has no future-weather source; name the file's method in the app |
| Time window | `TimePeriod(...)`: hours inclusive, local standard time of the file | SH, DA, SR, UTCI, TCS | DF has no time; EB uses the year |
| Location | `latitude`, `longitude` | sun, weather, trees | Area runs fill it per tile |
| Physics | `physics`: `advanced` (1.3 default), `standard` (`None`), `advanced-wind` (local wind, about 5× the price) | UTCI, TCS | |
| Wind | `wind_speed` (m/s at 10 m, up to 30), `wind_direction` (degrees, from, 0 = north) | W | PWC takes hourly series |
| Comfort criteria | `criteria`: `lawson-1970`, `lawson-2001`, `lawson-lddc`, `vdi-3787`, `davenport`, `nen-8100-comfort`, `nen-8100-safety` | PWC | |
| Comfort statistic | `subtype`: `thermal-comfort`, `heat-stress`, `cold-stress` | TCS | |
| Facade and roof sensors | `analysis_surfaces` (`facades`, `roofs`, `all`), `surface_grid_size` (≥ 0.25 m), `surface_offset` | SH, DA, SVF, SR | Replaces the ground grid |
| Sun accuracy | `accuracy` (`standard`, `precision`) | SH, DA | |
| UTCI output | `utci_output="histogram"`; `fast` | UTCI, TCS | `fast` is on for windows over a week |

## 7. What you cannot set

- No sky model for daylight factor: always an overcast sky (no sun, no glare).
- No blinds or window opening in the annual energy run or daylight
  factor; they exist only in the heat-wave week.
- No delivered energy, HVAC system or annual hourly temperatures.
- No season or leaf-state switch: leaf-off is automatic from month and
  latitude, tuned per tree with `transmissivity-leaf-off`.
- No resolution setting for ground maps; only facade and roof sensors.
- Wind ignores terrain and installations.
