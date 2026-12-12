# Thermal comfort index (`thermal-comfort-index`, UTCI)

The felt outdoor temperature in degrees C at about 1.5 m, from air temperature, humidity, wind
and radiation. The mean radiant temperature is computed inside the model from your geometry.

Use the rich path for every real result: `physics="advanced"`, your `ground_materials`, your trees
(`vegetation`) and your terrain (`ground_geometry` with `terrain_alignment="auto-align"`). The
standard tier with no materials gives about 1 K spread and flat, one-colour maps. `advanced` gives the
same grid in daylight and adds the ground and wall afterglow after sunset, at the same price.
Python 1.3 uses `physics="advanced"` by default. TypeScript and Python 1.0 use `standard` when `physics` is unset: set it.

## The weather path

1. Make the time window. 2. Get the weather rows: a catalog station (`filter_weather_data`) or your EPW
file (`parse_epw`). 3. Make the base request with no weather. 4. `from_weatherfile_payload` adds the
place, the window and the weather. It refuses a gap in the weather before any job.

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
# SDK 1.0.0: UtciModelBaseRequest has no terrain fields. Set them on the built request.
# SDK 1.3: you can also pass ground_geometry and terrain_alignment in the base request.
request.ground_geometry = {"terrain": terrain}   # your terrain mesh (11-terrain-and-context.md)
request.terrain_alignment = "auto-align"          # seats the buildings on the terrain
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

Minimal call (a smoke test of the plumbing, not for real results): leave out `physics`,
`ground_materials`, `vegetation` and `ground_geometry`. The map is flat. Do not show it as a result.

## Physics tiers and class-hour layers (SDK 1.3, preview)

Read [versions-and-preview](../versions-and-preview.md) first. In 1.3 builds:
- `physics` takes `standard`, `advanced` or `advanced-wind`. Leave it unset for the default tier (`advanced`). `advanced-moist` is the old name of `standard`. `v1` and `detail` are retired and run as `standard`.
- `advanced-wind` is `advanced` with the local wind of the site: the wind speed of each cell comes from the buildings and trees around it. It costs several times more for each tile (we measured 5 to 20 times). A repeat is free only inside the same 12-hour UTC window.
- The base request takes the terrain fields: `ground_geometry`, `installations`, `terrain_alignment` (no need to set them on the built request).
- `utci_output="histogram"` (TypeScript `utciOutput: "histogram"`) saves, in a saved city, the hours of each UTCI stress class. The city then has one ground share layer per edge. Find a share layer by its facts: `role` is `part` and `facts.part` is `hours-share-utci-ge-<edge>`. Do not parse the layer id. Each layer holds the percent of the window hours at or above the edge. The edges are -40, -27, -13, 0, 9, 26, 32, 38 and 46 degrees C. The share inside one class is the difference of two layers. Use these layers when the plain statistic is the same in every cell (see [08](08-thermal-comfort-statistics.md)).
- UTCI sends the 36 hours before the window (see "Weather history" under Parameters). The job key changes, so a repeat of an old run is paid again.

## Parameters

- `Location` is required. Weather: picked by `from_weatherfile_payload`. Do not pass an MRT array.
- **Rain and soil moisture (SDK 1.3):** `from_weatherfile_payload` pulls rain (`mm/h`) and `soil_moisture_init` (wire `soil-moisture-init`, 336 h prior rain) from EPW and catalog weather; pass `include_precipitation=False` to disable both, or `precipitation=` to override. Missing pre-window hours emit a warning without failing the run.
- Comfort materials (UTCI and TCS only): `wall_albedo`, `wall_absorptivity`, `canopy_transmissivity`,
  `ground_albedo`, `ground_dt_max`. The first match wins: entry of one building or tree, then the
  request field, then the built-in value. Facade `material` and `roof-material` on building entries also apply ([../byo-inputs.md](../byo-inputs.md)).
- A winter window (Dec to Feb) is one `TimePeriod`.
- A window inside one calendar month runs every hour. A window over more than one month runs in
  clustered mode by default: about 1,000 representative hours.
- Weather history (optional): the SDK adds the 36 hours before the window, so walls are warm at the
  start of an evening window. It comes from the EPW file or the first catalog row. Keep that first row
  when you cut the list. Without it the walls start cold, with no warning. Clustered mode does not use it.
- Trees and ground materials change the result a lot. Pass them: a run with none is not a result.
- The window may include dark hours. The `advanced` tier (default in SDK 1.3; pass `physics=None` to opt out to `standard`) models the ground and wall afterglow after
  sunset: asphalt and concrete stay warm for hours, soil and grass cool fast. The standard tier
  keeps a wall afterglow of about 3 hours and a ground lag of about 43 minutes for all materials.
  Neither has memory over days. The air temperature is the weather file value.
- The stored type of the grid can change. Always read it with `physical_grid()`.
- No facade sensors here. Terrain (`ground_geometry`) works; `context_geometry` also works in SDK 1.3 when `ground_geometry` is provided.
- Warnings from server or SDK checks are collected in `result.warnings` ([../warnings-and-refusals.md](../warnings-and-refusals.md)).

## Pitfalls

- The grid is one aggregate over the window. It is not a single hour and not an annual mean.
- Material changes the value strongly: sunny asphalt and shaded grass can differ by 10 to 15 C
  three metres apart. Do not average across material classes.
- After sunset the spread between materials comes from the afterglow. Run with `physics="advanced"`,
  or the evening hours show almost no material spread.
- For the share of time in comfort, heat stress or cold stress, use the statistics analysis.

Read the result: [../interpretation/thermal-results.md](../interpretation/thermal-results.md)
