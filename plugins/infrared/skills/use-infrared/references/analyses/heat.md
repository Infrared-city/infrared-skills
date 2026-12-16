# Heat and thermal comfort

**Contents**

- [Thermal comfort index](#thermal-comfort-index) · [Thermal comfort statistics](#thermal-comfort-statistics) · [Wall surface temperature](#wall-surface-temperature)

Use the analysis ID as `analysis_type` or `analysisType`.
See [site layers](../inputs.md#which-analysis-uses-which-layer), [time windows](../inputs.md#weather-and-time-periods)
and [results](../results.md#ground-grids). For code see [Python](../python/reference.md#heat) and [TypeScript](../typescript/reference.md#heat).

## Thermal comfort index

### Purpose

Use `thermal-comfort-index` (UTCI) to estimate the temperature people feel
at about 1.5 m. The model calculates mean radiant temperature from geometry
and combines it with air temperature, wind and humidity.

### Inputs

Use buildings, trees and ground materials. Missing layers can hide differences
between streets. Add [terrain and context](../inputs.md#terrain-and-far-context)
for a slope or distant shade. Ground runs need terrain for context.
Give `ground_geometry`, `installations` and `terrain_alignment` on the base request.
Installations can change radiation without changing the wind.

Use `from_weatherfile_payload` with a location, time period and matching
station rows or a parsed EPW. It selects the columns and checks for gaps.

### Parameters

Use `UtciModelBaseRequest` and `UtciModelRequest`.

| Field | Values |
|---|---|
| `latitude`, `longitude` | Required site location in degrees, −90 to 90 and −180 to 180 |
| `time_period` | Required inclusive daily window |
| `dry_bulb_temperature`, `relative_humidity`, `wind_speed` | Hourly air temperature (°C), humidity (%) and wind (m/s) |
| `horizontal_infrared_radiation_intensity`, `diffuse_horizontal_radiation`, `direct_normal_radiation`, `global_horizontal_radiation` | Four hourly radiation columns in Wh/m² |
| `precipitation` | Optional rain in mm/h. The builder reads complete hourly rain for evaporative cooling. Supply an override or disable rain and initial moisture with `include_precipitation=False`. |
| `soil_moisture_init` | Optional initial water content in m³/m³. The builder uses the previous 336 hours of rain. If incomplete, check for a warning. Without a value the ground starts half wet. |
| `weather_history` | Optional 36 preceding hours in file fields, oldest first. See the time rules below. |
| `wall_albedo`, `wall_absorptivity`, `canopy_transmissivity`, `ground_albedo` | Optional fractions from 0 to 1 |
| `ground_dt_max` | Optional ground temperature difference from 0 to 50 K |
| `fast` | Boolean. Default fast calculation for windows longer than one week. Set false for the full calculation. |
| `utci_output` | Omit for the usual result. Set `histogram` for UTCI category hours. |

Choose `physics` for all three models. An unknown value fails request construction.

The SDK defaults to `physics="advanced"`. It uses roof materials
and models the heat that walls and ground release after sunset.

- Set `physics="standard"` for the simpler model. It ignores roof
  materials. In Python, an explicit `physics=None` omits the field.
  The service then uses `standard`.
- `advanced-wind` adds local wind from buildings and trees.
  See [wind warnings](../sdk-overview.md#warnings) if local wind is missing.

`advanced-moist` is an older name for `standard`. Retired `v1` and `detail` select standard physics with a warning.
For thermal materials the building or tree entry takes precedence over a request override,
then the built-in value applies. Other analyses refuse the thermal controls.
Daylight factor and `energy_settings` have separate ground albedo fields.

### Time period

Use one period for December through February. The daily range can include evening hours.
For warm walls at the start of the window, the builder reads history from
the EPW or `weatherHistory` on the first catalog row. Keep that row.
Windows across calendar months use no history. A gap can remove history without a warning.

### Outputs

The ground map gives mean UTCI in °C over the selected hours.

- If [comfort statistics](#thermal-comfort-statistics) give the same value everywhere,
  set `utci_output="histogram"` for UTCI category hours per cell.
  In a saved city, select the share layers by their facts.
  Each ground layer gives the percent of hours at or above a threshold in degrees C.
  The thresholds are -40, -27, -13, 0, 9, 26, 32, 38 and 46. Look for `role` equal to `part`
  and `facts.part` equal to `hours-share-utci-ge-<edge>`. Subtract adjacent layers for one class.

### How to read

Check the distribution by ground material and shade before you choose a threshold.

Each range includes its lower limit and excludes its upper limit.

| UTCI (°C) | Stress class |
|---|---|
| 46 or more | Extreme heat stress |
| 38 to 46 | Very strong heat stress |
| 32 to 38 | Strong heat stress |
| 26 to 32 | Moderate heat stress |
| **9 to 26** | **No thermal stress** |
| 0 to 9 | Slight cold stress |
| −13 to 0 | Moderate cold stress |
| −27 to −13 | Strong cold stress |
| −40 to −27 | Very strong cold stress |
| below −40 | Extreme cold stress |

Check the [thermal inputs](#thermal-comfort-index).
Compare areas with the same ground material and shade.

### Limits

The mean cannot describe each hour. Validate night readings for the site.
There are no facade or point sensors. Read [warnings](../sdk-overview.md#warnings)
for missing inputs, clamped hours or unavailable local wind.

## Thermal comfort statistics

### Purpose

Use `thermal-comfort-statistics` (TCS) to find how often people experience one UTCI band.

### Inputs

Use the [UTCI site layers and weather](#thermal-comfort-index).

### Parameters

Use `TcsModelBaseRequest` and `TcsModelRequest`. Apply the [thermal fields](#thermal-comfort-index).
Supply one `subtype` per call. Wire values are `thermal-comfort`, `heat-stress` and `cold-stress`.

| `TcsSubtype` | Counts the hours with |
|---|---|
| `thermal_comfort` | UTCI of at least 9 °C and below 26 °C |
| `heat_stress` | UTCI of 26 °C or more |
| `cold_stress` | UTCI below 9 °C |

### Time period

Use the [UTCI window and history rules](#thermal-comfort-index). Keep weather and hours fixed across designs.

### Outputs

Each ground cell gives the percentage of selected hours in the requested band.

### How to read

Read the percentage against the window length. Run three requests to see all three bands.

### Limits

A uniform 100% can hide differences. Check the warnings and use [UTCI class hours](#thermal-comfort-index)
to examine other thresholds. There are no facade or point sensors.

## Wall surface temperature

### Purpose

Use experimental `wall-surface-temperature` to find walls that heat the street, nearby rooms and people.

### Inputs

Use the [UTCI inputs](#thermal-comfort-index). Include wall materials, green facades, installations and trees.

### Parameters

Use `WallSurfaceTemperatureBaseRequest` and `WallSurfaceTemperatureRequest`.
Apply the [shared thermal parameters](#thermal-comfort-index) with the same weather builder.
The model supplies wall groups automatically.

### Time period

Use the [UTCI window](#thermal-comfort-index). The daily profile covers 24 hours.

### Outputs

The result gives outside temperatures for wall groups and a ground UTCI map, both in °C.
The ground map shows how hot people feel. Use `result.wall_surface_temperature` in Python.

### How to read

To show wall temperatures on the [view-out](sun-and-solar.md#view-out) cells, use
**identical polygons and buildings** for both runs. Different origins
can silently assign temperatures to the wrong cells.

Check `summary_frame()` with pandas
or `summaryColumns()` in TypeScript. Use `daily_profile` (`dailyProfile`)
for the 24-hour profile and `quads()` for rectangles in a viewer.
In TypeScript, start at `result.wallSurfaceTemperature` and use `topBuildings`.

### Limits

A wall inside another building can have no group. Check
`WALL_PARTS_INSIDE_BUILDINGS` if a building looks incomplete.
`WALL_GROUPS_WHOLE_FACES` means a very large tile groups whole faces
instead of cut pieces.
For a saved city, run `update` directly. You cannot import this result
with `take_over`.

See the wall examples in [Python](../python/reference.md#heat) and [TypeScript](../typescript/reference.md#heat).
