# Thermal comfort index (`thermal-comfort-index`, UTCI)

## Contents

- [Weather](#the-weather-path) · [Physics and class hours](#physics-tiers-and-class-hour-layers) · [Parameters](#parameters)
- [Pitfalls](#pitfalls)

The felt outdoor temperature in degrees C at about 1.5 m, from air temperature, humidity, wind
and radiation. The mean radiant temperature is computed inside the model from your geometry.

Check the trees, ground materials and [terrain](11-terrain-and-context.md).
Missing layers can hide differences between streets.

## The weather path

Choose the window and get the weather rows from a station (`filter_weather_data`)
or your EPW file (`parse_epw`). Build the base request. Then use `from_weatherfile_payload`
to add the place, window and weather. It checks for gaps before submission.

Use the Python [site inputs](../python/quickstart.md#site-inputs) and the
[weather source](../python/weather-and-time.md#weather-source). Set `station_uuid` to the selected station ID.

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
    location=Location(latitude=lat, longitude=lon),
    time_period=tp, weather_data=rows,
)
# If you have a terrain mesh and the buildings start at z = 0, add these two lines.
request.ground_geometry = {"terrain": terrain}
request.terrain_alignment = "auto-align"
```

Use this request in the [preview and run](../python/quickstart.md#preview-and-run) example. Pass
`vegetation=trees` and `ground_materials=ground` to both calls.

In TypeScript, start with the [site inputs](../typescript/quickstart.md#site-inputs).
Use the following payload in the [preview and run](../typescript/quickstart.md#preview-and-run).
Include `vegetation` and `groundMaterials` in both calls.

```ts
const period = { start: { month: 7, day: 15, hour: 12 }, end: { month: 7, day: 15, hour: 16 } };
const stations = await client.weather.getWeatherFileFromLocation(lat, lon, 100);
const weatherData = await client.weather.filterWeatherData(stations[0].uuid, { period });
// or your own file: weather: client.weather.parseEpw(text) in place of weatherData
const payload = {
  analysisType: "thermal-comfort-index", physics: "advanced",
  latitude: lat, longitude: lon, dateFilters: { period }, weatherData,
} as const;
```

## Physics tiers and class-hour layers

- Choose a [physics level](../analyses-at-a-glance.md#physics-tiers-for-utci-and-tcs).
- The base request accepts `ground_geometry`, `installations` and `terrain_alignment`.
- If [comfort statistics](08-thermal-comfort-statistics.md) give the same value everywhere,
  set `utci_output="histogram"` for UTCI category hours per cell.
  In a saved city, select the share layers by their facts.
  Each ground layer gives the percent of hours at or above a threshold in degrees C.
  The thresholds are -40, -27, -13, 0, 9, 26, 32, 38 and 46. Look for `role` equal to `part`
  and `facts.part` equal to `hours-share-utci-ge-<edge>`. Subtract adjacent layers for one class.

## Parameters

- `Location` is required. Weather: picked by `from_weatherfile_payload`. The model calculates mean radiant temperature.
- For EPW and catalog weather, `from_weatherfile_payload` reads rain
  (mm/h) and uses earlier rain for `soil_moisture_init`. Use
  `include_precipitation=False` to disable both or `precipitation=`
  to supply rain. Check the warnings for missing rain data.
- Thermal controls for UTCI, TCS and experimental wall surface temperature include `wall_albedo`, `wall_absorptivity`, `canopy_transmissivity`,
  `ground_albedo` and `ground_dt_max`. Use 0 to 1 for the fractions
  and 0 to 50 for `ground_dt_max`. Other analyses refuse the thermal
  controls. Daylight factor and `energy_settings` have their own
  `ground_albedo` fields. The first match wins for thermal materials.
  The SDK uses the building or tree entry first, then the
  request field, then the built-in value. See [building materials](../byo-inputs.md).
- A winter window (Dec to Feb) is one `TimePeriod`.
- For UTCI and TCS, set `fast=False` for the full calculation.
- Weather history (optional): the SDK adds the 36 hours before the window, so walls are warm at the
  start of an evening window. It comes from the EPW file or the first catalog row. Keep that first row
  when you cut the list. Windows across calendar months use no history. A gap can leave the run without history and without a warning.
- The window can include hours after sunset.
- No facade or point sensors here. Terrain (`ground_geometry`) works; `context_geometry` also works when `ground_geometry` is provided.
- Warnings from server or SDK checks are collected in `result.warnings` ([../warnings-and-refusals.md](../warnings-and-refusals.md)).

## Pitfalls

- The grid is one aggregate over the window. It is not a single hour and not an annual mean.
- Check the distribution for each material before you select a threshold.
- For the share of time in comfort, heat stress or cold stress, use the statistics analysis.

Read the result: [../interpretation/thermal-results.md](../interpretation/thermal-results.md)
