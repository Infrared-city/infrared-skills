# Analyses at a glance

One row for each analysis: what it computes, what it needs, and what it reads from your model.
Choose an analysis name to open its guide.

| Analysis (`analysis_type`) | Computes (unit) | Key inputs | Request class |
|---|---|---|---|
| [`wind-speed`](analyses/01-wind-speed.md) | Wind speed at pedestrian height (m/s), one speed and direction | `wind_speed`, `wind_direction` | `WindModelRequest` |
| [`pedestrian-wind-comfort`](analyses/02-pedestrian-wind-comfort.md) | Comfort class per cell (Lawson, VDI, Davenport) | hourly `wind_speed` and `wind_direction` lists that you take from a weather file, `criteria` | `PwcModelRequest` |
| [`sky-view-factors`](analyses/05-sky-view-factors.md) | Open sky (%) | geometry only | `SvfModelRequest` |
| [`direct-sun-hours`](analyses/04-direct-sun-hours.md) | Hours of direct sun (h) | `time_period`, location | `SolarModelRequest` |
| [`daylight-availability`](analyses/03-daylight-availability.md) | Share of the window with enough daylight (%) | `time_period`, location | `SolarModelRequest` |
| [`solar-radiation`](analyses/06-solar-radiation.md) | Solar energy on ground, facades, roofs (kWh/m²) and PV yield (kWh per panel) | direct + diffuse radiation, `time_period` | `SolarRadiationModelRequest.from_weatherfile_payload` |
| [`thermal-comfort-index`](analyses/07-thermal-comfort-utci.md) | UTCI, felt temperature at 1.5 m (C), mean over the window | 7 hourly weather columns and rain, `time_period`, location | `UtciModelRequest.from_weatherfile_payload` |
| [`thermal-comfort-statistics`](analyses/08-thermal-comfort-statistics.md) | % of the window in comfort, heat stress or cold stress | as UTCI, plus `subtype` | `TcsModelRequest.from_weatherfile_payload` |
| [`daylight-factor`](analyses/10-interior-daylight-factor.md) (Beta) | Daylight in a room (%) | rooms, points or flat surfaces | `DaylightFactorModelRequest` |
| [`energy-balance`](analyses/12-interior-energy-balance.md) (beta) | Hourly model. Heating and cooling need in kWh/m² per year by zone, kWh by building. Heat-wave room temperatures in °C | One full year of hourly weather, location and rooms from building meshes or your own model | `EnergyBalanceModelRequest.from_weather` |
| [`view-out`](analyses/13-view-out.md) (experimental) | View shares (%) and, with composition, median view distance (m) | Facades and named targets or composition | `ViewOutModelRequest` |
| [`wall-surface-temperature`](analyses/14-wall-surface-temperature.md) (experimental) | Wall groups and ground UTCI (°C) | Same weather as UTCI | `WallSurfaceTemperatureRequest.from_weatherfile_payload` |

## Which model reads which input

"Yes" means the model reads the input.
"Not read" means the input has no effect and can pass without a warning.

| Input | UTCI, TCS | Solar radiation | Sun hours, SVF | Daylight availability | Wind, PWC |
|---|---|---|---|---|---|
| `buildings` | Yes | Yes | Yes | Yes | Yes (clipped at 100 m) |
| facade `material` | Yes | Yes | Not read | Facade and roof sensors only | Not read |
| `roof-material` | Use `advanced`. `standard` ignores it | Yes | Not read | Surface sensors only | Not read |
| `vegetation` (trees) | Yes | Yes | Yes | Yes | Obstacles in area runs |
| `ground_materials` | Yes (albedo, `irrigated`, `soil-moisture`, `dt-max`) | Yes (reflectance) | Not read | Not read | Not read |
| `installations` (shape) | Yes, shade | Yes, shade | Yes, shade | Yes, shade | Dropped with warning (`INSTALLATIONS_NOT_SUPPORTED`) |
| installation `transmittance` | Yes | Yes | Not read (opaque) | Yes | Not read |
| installation `pv` preset | Shade like an opaque piece | Shade + `pv_yield` | Shade | Shade | Not read |
| `physics` | `advanced` (default) / `standard` (`None`) / `advanced-wind` | not a field | not a field | not a field | not a field |

## Physics tiers for UTCI and TCS

The default is `advanced`. If a map looks flat, check the tree and ground
layers. Missing materials can hide differences between streets.

- `advanced` reads facade `material`, `roof-material`,
  trees, ground, `irrigated` ground, installations, and ground/wall afterglow after sunset. **In daytime
  at street level it gives almost the same grid as `standard`.**
- `standard` (opt out with `physics=None`): full daytime model without `roof-material` or full afterglow.
- `advanced-wind` adds local wind from buildings and trees.
  If the SDK cannot plan local wind,
  `LOCAL_WIND_UNAVAILABLE` means the job uses the supplied wind and
  bills as `advanced`.
  Check the price and [repeat billing](saved-city.md#price-cache-and-repeats).

## Read the numbers honestly

- UTCI is one aggregate over the window, not one hour. Night values still need validation.
- Solar radiation is one total for each cell over the window: there are no hourly values.
- All results are screening grade: good to rank design variants, not a replacement for a
  certified simulation.
