# Design and input parameters

What a designer can change, and which results it moves. Use it to plan
design options and operations ([app-design](app-design.md)) and to check
that a variant really changes the physics: a variant that only changes a
label gives the same numbers.

Field names are Python (`snake_case`). TypeScript uses camelCase where the
SDK types the field (`warmUpDays`, `contextReachM`,
`energySettings: { uValues: { extWall } }`); some Python fields have no
typed TypeScript name yet, so check the TypeScript source before you use
one. Material keys are kebab-case keys of a plain object in both SDKs
(`"rho-solar"`, `"pv-efficiency"`).

## Contents
1. Outdoor: geometry and materials
2. Installations (canopies, sails, pergolas, PV)
3. Rooms: daylight factor
4. Rooms: energy balance (annual)
5. Rooms: heat-wave week (operations)
6. Run inputs and settings
7. What you cannot set

Analyses: W wind speed, PWC pedestrian wind comfort, SH sun hours, DA
daylight availability, SVF sky view, SR solar radiation, UTCI, TCS comfort
statistics, WST wall surface temperature (experimental), DF daylight
factor, EB energy balance, VO view-out (experimental).

## 1. Outdoor: geometry and materials

| Change | Field | Moves | Notes |
|---|---|---|---|
| Massing: add, remove, raise a building | `buildings`: one mesh per building (`coordinates`, `indices`) | SH, DA, SVF, SR, UTCI, TCS, WST, W, PWC, VO | Metres, one frame. Close your meshes. A building read from outlines with no closed shell gets the warning `BUILDING_SHELL_NOT_CLOSED`. DF and EB use their own rooms (sections 3, 4) |
| Facade and roof material | Use `material` for facades. For roofs, use `roof-material` in a Python mesh dictionary, `roof_material` on a Python `DotBimMesh` model and `roofMaterial` in TypeScript. | UTCI, TCS, SR, WST, EB (wall and roof absorptance), DA on facade and roof sensors | `rho-solar` is solar reflectance 0–1 (absorptance = 1 − rho-solar); `emissivity` 0–1. An unknown preset becomes `default` with a warning. Roof material counts for UTCI and TCS only with `physics="advanced"` (the default) |
| PV on a facade | material key `"pv-efficiency"` 0–0.4 | SR | The SDK does not type this key of the material object. The service reads it. |
| Trees: add, remove, size | `vegetation` points with `genus`, `height`, `crownDiameter` (a diameter) | SH, DA, SVF, SR, UTCI, TCS, WST, VO, DF. Trees also act as obstacles in W and PWC area runs | Genus picks the tree model, not its size. A missing size silently becomes 6 m high, 4 m crown. A size of 0, negative or not a number becomes the same default with the warning `TREE_SIZE_DEFAULTED` |
| Tree light | per tree `transmissivity` (0–1) | as trees | A per-tree `transmissivity` holds all year and overrides the automatic season (section 7) |
| Ground surfaces | `ground_materials` by name: `asphalt`, `concrete`, `soil`, `vegetation`, `water` (unset ground is `concrete`); per feature `albedo` (0–1), `dt-max` (0–50 K), `irrigated`, `soil-moisture` | UTCI, TCS, SR, WST | When `irrigated` and `soil-moisture` are both set, `soil-moisture` wins |
| Terrain | `ground_geometry`, `terrain_alignment` (`as-is`, `auto-align`, `assume-aligned`) | all but W, PWC | Unset: buildings that start at z = 0 are seated on the terrain with their roof parts and trees; buildings already on the terrain stay; a mixed scene warns `TERRAIN_ALIGNMENT_UNCLEAR` and runs as given |
| Far shade | `context_geometry` (low-poly meshes); run options `context_reach_m` (600 m; TS `contextReachM`) and `far_context` (`"height"` default, or `"off"`) | SH, DA, SVF, SR, UTCI, TCS; DF and EB through room runs | Supply distant hills in `context_geometry` |
| Global thermal controls | `wall_albedo`, `wall_absorptivity`, `canopy_transmissivity`, `ground_albedo` (0–1), `ground_dt_max` (0–50) | UTCI, TCS, WST | A quick what-if before you model materials per surface. Other analyses refuse these fields (`TypeError`). `ground_albedo` also exists, with other meanings, in `energy_settings` and in DF |

A facade material can be as simple as `{"version": 1, "preset": "brick"}`.
If a Python mesh dictionary uses `roof_material` or `roofMaterial`, the SDK
ignores the field and warns `MATERIAL_KEY_MISSPELT`.

### View-out

Use [view-out](analyses/13-view-out.md) for facade cells. Set `outputs`
to the measures you need. `"composition"` gives the parts of the view
and median distance. For `"areas"` or `"landmarks"`, give the matching
`areas` or `landmarks` layer with an ID for each target. Keep at most
16 view targets per tile. Set `feature_reach_m` for distant targets
and `context_reach_m` for buildings and hills that block the view.

## 2. Installations (canopies, sails, pergolas, PV)

The SDK has no canopy or PV object. An installation is a thin two-sided
mesh in `installations` (metres, building frame) with an optional
`material`: `{"version": 1, "preset": ...}` plus `transmittance` 0–1 for
sails and meshes (0 is opaque), or `pv-efficiency` 0–0.4 for panels.
Installation presets include `shade-sail-light`, `shade-sail-dark`,
`shade-mesh`, `pv`, `metal`, `wood`, `glass`, `green-climbing`. A roof-only
preset such as `light-roof` on a facade gives `MATERIAL_ROOF_PRESET_ON_FACADE`.

### How installations affect each analysis

If you omit `transmittance`, the preset sets the share of light that
passes through. For `glass` it is 0.60 and for `glass-reflective` it is 0.20.

| Analysis | Effect |
|---|---|
| UTCI and comfort statistics | Each piece casts shade and exchanges heat. Light transmission depends on `transmittance`. The wind does not change. |
| Wall surface temperature | Each piece shades the wall behind it. |
| Solar radiation and daylight availability | Shade depends on `transmittance`. |
| Direct sun hours and sky view factor | All pieces are opaque, including glass. |
| Daylight factor and energy balance | All pieces are opaque and shade the rooms. |
| Wind speed and pedestrian wind comfort | The SDK removes installations and warns `INSTALLATIONS_NOT_SUPPORTED`. |

- Solar radiation reports `pv_yield` (TS `pvYield`): the yield of each
  `pv` installation by id and side (`front`, `back`). It is empty when no
  installation uses the `pv` preset.
- Give installations in one place: on the call, in layers, or on the
  request. Two places are refused.

## 3. Rooms: daylight factor

| Change | Field | Notes |
|---|---|---|
| Walls, slabs, windows | `barriers` and `openings`, or `analytical_model` from `read_gbxml(path)` (rooms with their windows) | |
| Rooms | `rooms` | Optional. Without it, each building mesh becomes rooms |
| Glass light transmittance | per opening, else `glazing_transmittance` (0.63) | Solar-control glass lowers it; out-of-range values are clamped |
| Window size | `window_area` | Each room uses its own windows; the floor-wide estimate uses 2.0 m² unless you set it |
| Surface finishes | `room_reflectances` (floor 0.2, walls 0.5, ceiling 0.7) | |
| Outside | `context_geometry`, `ground_geometry`, `installations`; `daylight_bounces` (1 or 2) with `ground_albedo` | Without neighbours the result is too bright; how much depends on the scene. Unset bounces use a faster split-flux method |
| Sensor grid | `grid_size` (0.5 m), `analysis_height` (0.8 m) | |

Results: value per sensor in %, per-room mean, min and max. The
daylight-factor request has no typed TypeScript fields yet.

## 4. Rooms: energy balance (annual)

| Change | Field | Defaults |
|---|---|---|
| Insulation | `energy_settings.u_values`: `ext_wall`, `flat_roof`, `ground_floor`, `door`, `interior_wall`, `interior_floor` (W/m²K) | 0.28, 0.24, 0.28; `door` has no default, give one |
| Glazing | `energy_settings.glazing`: `u_value` (centre of glass, not the whole window), `shgc`, `frame_fraction`, `frame_u_value`, `edge_psi` | 1.1, 0.60, 0.30, 1.4, 0.06 W/mK |
| Use | `energy_settings.occupancy`: `heating_setpoint`, `cooling_setpoint`, `internal_gains` (all gains, W/m²), `ventilation_per_floor_area` (m³/(h·m²)) | 20 °C, 26 °C, 2.55, 0.85 |
| Air | `energy_settings.airtightness.n50` (air changes at 50 Pa; replaces `ach_infiltration`), `ach_infiltration`, `heat_recovery` (0–0.95, ventilation air only) | 0.10 1/h, 0 |
| Mass | `energy_settings.construction_class` (`very-light`, `light`, `medium`, `heavy`, `very-heavy`), or `internal_heat_capacity` (10,000–1,000,000 J/(m²·K) of floor) | `medium` |
| Presets | `energy_settings.construction_preset` (for example `at/pre-1919@1`), `energy_settings.use_preset` (`dwelling@2`, `office@2`, `school@2`, `retail@2`); `list_energy_presets()` | A value you give beside a preset wins |
| Schedules | `energy_operation` (`continuous` or `intermittent`, hours, `weekdays` or `all`); `energy_schedules`: hourly `heating_setpoint`, `cooling_setpoint`, `internal_gains_factor`, `ventilation_factor` (24 values, or weekday and weekend profiles) | Gains and ventilation are factors (1.0 = constant) |
| Zoning (area runs) | `zoning.mode` (`storeys` or `perimeter-core`), `zoning.storey_height`, `zoning.wwr` (per facing `n`, `e`, `s`, `w`), `zoning.perimeter_depth`, `zoning.min_core_width` | `storeys`, 3.0 m, 0.30, 4.57 m, 3.0 m |
| Context | `context_geometry`, `installations`; trees and ground materials in area runs and saved cities only | A single energy job does not use trees or ground materials |

Read annual heating and cooling need in kWh/m² per year for each zone.
The buildings table gives kWh per building. The result excludes boiler,
heat pump and chiller efficiency.

## 5. Rooms: heat-wave week (operations)

`heat_wave=HeatWave(...)` runs an hourly room
model for a window of up to 31 days (default: the hottest 7 days of the
weather year; `warm_up_days` 7). The annual values are then NaN.

| Operation | Field | Defaults |
|---|---|---|
| Night ventilation, window opening | `night_ventilation`: `mode` (`single-sided`, `cross`), `opening_fraction`, `opening_height`, `fan_ach`, `schedule`, `only_when_cooler`, `min_room_temperature` | single-sided, 0.1, 1.0 m, no fan, open 22:00–07:00, true, 20 °C |
| Blinds, shutters, film | `solar_shading`: `type` (`external-shutter`, `external-blind`, `internal-blind`, `film`), `schedule`, `close_above_irradiance` (W/m² on the glass), `orientations` (`n`, `e`, `s`, `w`) | external-blind, closed 09:00–19:00, no limit, every side |
| Room air conditioner | `cooling`: `type` (`portable-single-hose`, `portable-dual-hose`, `split`, `ideal`), `capacity` (W), `setpoint`, `schedule`, `rooms`, `eer`, `exhaust_flow` | portable-single-hose, 2600 W, 26 °C, every hour, every room |
| Wall, roof, floor build-up | `layers.wall`, `layers.roof`, `layers.floor`: each 1–20 layers inside to outside, with `thickness` (m), `conductivity`, `density`, `specific_heat` | |
| Occupant | `comfort`: `air_speed`, `clothing`, `metabolic_rate` | 0.1 m/s, 0.5 clo, 1.0 met |
| Other | `hourly_profile`, `initial_mass_temperature`, `moisture_gains` | profile on by default |

If the whole run exceeds 25 million hourly values (rooms × hours × 7),
the SDK omits all hourly profiles and keeps the room summaries.
Check for `ENERGY_HEATWAVE_HOURLY_CAPPED`. Use a shorter window or
a smaller area if you need hourly values.

Results per room (`EnergyAreaResult.heat_wave`, TS `heatWave`): peak air
and operative temperature (with the hour of the window), peak SET, PET and
UTCI, Kelvin-hours of room air above 26 °C and above 31 °C, hot nights
(room air above 26 °C), TM59 night hours and share, EN 16798-1 hours above
the adaptive limit (category II), mean air change, and the hourly profile.
With `cooling` set, the air conditioner reports delivered and electric
energy (`delivered_kwh`, `electricity_kwh`).

## 6. Run inputs and settings

| Input | Field | Moves | Notes |
|---|---|---|---|
| Weather from a station | `client.weather.get_weather_file_from_location(lat=, lon=, radius=)` lists the nearest stations (metadata and `uuid`); `filter_weather_data(identifier=<uuid>, time_period=)` gives the hours; then `from_weatherfile_payload(...)` | UTCI, TCS, SR; EB with a full year | TypeScript: `getWeatherFileFromLocation(lat, lon, radius?)`, `filterWeatherData(source, filters)` |
| Weather from your file | `parse_epw(path)`; EB: `EnergyBalanceModelRequest.from_weather(...)` | UTCI, TCS, SR, EB | TypeScript: `client.weather.parseEpw(text)` and pass the result as `weather` in the input (there is no `fromWeatherfilePayload`). EB needs a full year: 8760 hours, or 8784 with `year=` set to a leap year |
| Future climate | any morphed or generated EPW | same | The SDK has no future-weather source. `climate` (for example `"2050"`) is only a label for a saved-city layer; the file decides the weather. Name the file's method in the app |
| Time window | `TimePeriod(start_month, start_day, start_hour, end_month, end_day, end_hour)` | SH, DA, SR, UTCI, TCS | Hours inclusive (08 to 18 is 11 hours a day), local standard time of the file. A window across midnight is refused before billing. For TypeScript weather inputs, use `dateFilters: { period: { start: {month, day, hour}, end: {...} } }`. DF has no time; EB uses the year |
| Location | `latitude`, `longitude` | sun, weather | For TypeScript area runs with weather, put `latitude`, `longitude` and `dateFilters` at the top level. Use `site: { latitude, longitude }` only with `WeatherDocument.modelInputs`. |
| Physics | `physics`: `advanced` (default), `None` or `standard` (runs standard), `advanced-wind` (local wind) | UTCI, TCS, WST | Check the price for the selected tier |
| Wind | `wind_speed` (m/s at 10 m, above 0, up to 30), `wind_direction` (whole degrees 0–360, where the wind comes from, 0 = north) | W | W takes one speed and direction; PWC takes hourly series |
| Comfort criteria | `criteria`: `lawson-1970`, `lawson-2001`, `lawson-lddc`, `vdi-3787`, `davenport`, `nen-8100-comfort`, `nen-8100-safety` | PWC | |
| Comfort statistic | `subtype`: `thermal-comfort`, `heat-stress`, `cold-stress` | TCS | |
| Facade and roof sensors | `analysis_surfaces` (`facades`, `roofs`, `all`), `surface_grid_size` (at least 0.25 m), `surface_offset` (distance from the surface, zero or more) | SH, DA, SVF, SR | Replaces the ground grid. UTCI, TCS and wind take no facade sensors |
| Sun accuracy | `accuracy` (`standard` default, `precision`) | SH, DA | |
| UTCI output | `utci_output="histogram"` (hours per heat-stress class per cell); `fast` | UTCI; `fast` also TCS | Use `fast=False` for the full calculation |

## 7. What you cannot set

- No sky model for daylight factor: always a CIE overcast sky, so no
  sun, no glare and no time.
- No blinds and no window opening in the annual energy run or in
  daylight factor. `energy_schedules.ventilation_factor` shapes
  ventilation over the day, but it is not a window model. Window opening
  and blinds exist only in the heat-wave week.
- The annual energy run gives energy need per zone only: no delivered
  energy, no heating or cooling system and no hourly temperatures. The
  heat-wave week has one room air conditioner and an hourly profile for
  that week.
- No season switch. Leaf-off is automatic from the month of the time
  window and the hemisphere; tropical sites stay leaf-on. A per-tree
  `transmissivity` overrides the season all year.
- No resolution setting for outdoor ground maps. Facade and roof sensor
  spacing is `surface_grid_size`; indoor daylight sensors use `grid_size`.
- The wind model uses no terrain and no installations. The SDK reads
  `ground_geometry` only to lower a raised scene to the ground (warning
  `WIND_GEOMETRY_MOVED_TO_GROUND`).
