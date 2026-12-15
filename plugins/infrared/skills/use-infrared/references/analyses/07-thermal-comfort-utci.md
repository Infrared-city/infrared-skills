# Thermal comfort index (`thermal-comfort-index`, UTCI)

## Contents

- [Weather](#the-weather-path) · [Physics and class hours](#physics-tiers-and-class-hour-layers-sdk-13-preview) · [Parameters](#parameters)
- [Pitfalls](#pitfalls)

The felt outdoor temperature in degrees C at about 1.5 m, from air temperature, humidity, wind
and radiation. The mean radiant temperature is computed inside the model from your geometry.

**In 1.0, set `physics="advanced"`.** A bare call uses `standard`.
Without trees and ground materials we saw about 1 K of spread and a flat
map. **Never show that map as a site result.** It hides the differences
between surfaces. Supply `vegetation`, `ground_materials` and the
[site terrain](11-terrain-and-context.md). The advanced tier models the
heat that walls and ground release after sunset. It is the default in
the 1.3 builds and was already the default in Python 1.1.4rc13.

## The weather path

Choose the window and get the weather rows from a station (`filter_weather_data`)
or your EPW file (`parse_epw`). Build the base request. Then use `from_weatherfile_payload`
to add the place, window and weather. It checks for gaps before submission.

```python
from infrared_sdk import UtciModelRequest
from infrared_sdk.analyses.types import AnalysesName, UtciModelBaseRequest
from infrared_sdk.models import Location, TimePeriod

tp = TimePeriod(start_month=7, start_day=15, start_hour=12,
                end_month=7, end_day=15, end_hour=16)
rows = client.weather.filter_weather_data(identifier=station_uuid, time_period=tp)

request = UtciModelRequest.from_weatherfile_payload(
    payload=UtciModelBaseRequest(
        analysis_type=AnalysesName.thermal_comfort_index,
        physics="advanced",                    # ground and wall afterglow after sunset
        # optional comfort materials: wall_albedo=0.4, ground_albedo=0.2, canopy_transmissivity=0.03, ...
    ),
    location=Location(latitude=48.208, longitude=16.371),
    time_period=tp, weather_data=rows,
)
# Python 1.0, buildings at z = 0. In 1.3 the base request accepts both fields.
request.ground_geometry = {"terrain": terrain}
request.terrain_alignment = "auto-align"
result = client.run_area_and_wait(request, polygon,
                                  buildings=buildings, vegetation=trees, ground_materials=ground)
utci = result.physical_grid()           # degrees C, NaN = no value
```

TypeScript has no base request. Put the place, the window and the weather in the input:

```ts
const period = { start: { month: 7, day: 15, hour: 12 }, end: { month: 7, day: 15, hour: 16 } };
const stations = await client.weather.getWeatherFileFromLocation(48.208, 16.371);
const weatherData = await client.weather.filterWeatherData(stations[0].uuid, { period });
// or your own file: weather: client.weather.parseEpw(text) in place of weatherData
const result = await client.runAreaAndWait({
  analysisType: "thermal-comfort-index", physics: "advanced",
  latitude: 48.208, longitude: 16.371, dateFilters: { period }, weatherData,
}, polygon, { buildings, vegetation, groundMaterials });
const utci = areaGridValuesF32(result as AreaResult);   // degrees C, NaN = no value
```

## Physics tiers and class-hour layers (SDK 1.3, preview)

Read [versions-and-preview](../versions-and-preview.md) first. In 1.3 builds:
- See [physics tiers](../analyses-at-a-glance.md) for aliases and retired names.
- `advanced-wind` uses local wind from buildings and trees. A job costs
  about 5 times as much as a grid job. If the SDK cannot plan local
  wind, it warns `LOCAL_WIND_UNAVAILABLE`, uses the supplied wind and
  bills the job as `advanced`.
  Check the price preview and [repeat billing](../saved-city.md#price-cache-and-repeats).
- The base request accepts `ground_geometry`, `installations` and `terrain_alignment`.
- If [comfort statistics](08-thermal-comfort-statistics.md) give the same value everywhere,
  set `utci_output="histogram"` for UTCI category hours per cell.
  In a saved city, select the share layers by their facts.
  Each ground layer gives the percent of hours at or above a threshold in degrees C.
  The thresholds are -40, -27, -13, 0, 9, 26, 32, 38 and 46. Look for `role` equal to `part`
  and `facts.part` equal to `hours-share-utci-ge-<edge>`. Subtract adjacent layers for one class.

## Parameters

- `Location` is required. Weather: picked by `from_weatherfile_payload`. The model calculates mean radiant temperature.
- **Rain and soil moisture (SDK 1.3):** `from_weatherfile_payload` pulls rain (`mm/h`) and `soil_moisture_init` (wire `soil-moisture-init`, 336 h prior rain) from EPW and catalog weather; pass `include_precipitation=False` to disable both, or `precipitation=` to override. Missing pre-window hours emit a warning without failing the run.
- Thermal controls for UTCI, TCS and experimental wall surface temperature include `wall_albedo`, `wall_absorptivity`, `canopy_transmissivity`,
  `ground_albedo` and `ground_dt_max`. Use 0 to 1 for the fractions
  and 0 to 50 for `ground_dt_max`. Other analyses refuse the thermal
  controls. Daylight factor and `energy_settings` have their own
  `ground_albedo` fields. The first match wins for thermal materials.
  The SDK uses the building or tree entry first, then the
  request field, then the built-in value. See [building materials](../byo-inputs.md).
- A winter window (Dec to Feb) is one `TimePeriod`.
- For UTCI and TCS, fast mode is on by default for windows longer than
  one week. Set `fast=False` for the full calculation.
- Weather history (optional): the SDK adds the 36 hours before the window, so walls are warm at the
  start of an evening window. It comes from the EPW file or the first catalog row. Keep that first row
  when you cut the list. A gap can leave the run without history and without a warning.
- Trees and ground materials change the result a lot. Pass them: a run with none is not a result.
- The window may include dark hours. The `advanced` tier (default in SDK 1.3; pass `physics=None` to opt out to `standard`) models the ground and wall afterglow after
  sunset: asphalt and concrete stay warm for hours, soil and grass cool fast. The standard tier
  keeps a wall afterglow of about 3 hours and a ground lag of about 43 minutes for all materials.
  Air temperature comes from the weather file.
- The stored type of the grid can change. Always read it with `physical_grid()`.
- No facade or point sensors here. Terrain (`ground_geometry`) works; `context_geometry` also works in SDK 1.3 when `ground_geometry` is provided.
- Warnings from server or SDK checks are collected in `result.warnings` ([../warnings-and-refusals.md](../warnings-and-refusals.md)).

## Pitfalls

- The grid is one aggregate over the window. It is not a single hour and not an annual mean.
- Material changes the value strongly: sunny asphalt and shaded grass can differ by 10 to 15 C
  three metres apart. Calculate a separate mean for each material.
- After sunset the spread between materials comes from the afterglow. Run with `physics="advanced"`,
  or the evening hours show almost no material spread.
- For the share of time in comfort, heat stress or cold stress, use the statistics analysis.

Read the result: [../interpretation/thermal-results.md](../interpretation/thermal-results.md)
