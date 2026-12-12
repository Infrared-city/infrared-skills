# Wind speed (`wind-speed`)

Wind speed near pedestrian height, for one speed and one direction. Cells are m/s.
Use it for the flow field. For comfort over a year, use pedestrian wind comfort.

Run: shape of the call is in [../python/weather-and-time.md](../python/weather-and-time.md#wind).
Doc: <https://infrared.city/docs/sdk/1.0/python/analyses/index.md>

```python
from infrared_sdk import WindModelRequest
from infrared_sdk.analyses.types import AnalysesName

request = WindModelRequest(
    analysis_type=AnalysesName.wind_speed,
    wind_speed=4.5,         # float, m/s, > 0 and <= 30. Do not round an EPW mean.
    wind_direction=270,     # whole degrees (int), wind FROM this bearing (270 = from the west)
)
# SDK 1.3: run_area_and_wait and merge_area_jobs blend overlapping tiles along wind_direction by default.
result = client.run_area_and_wait(request, polygon, buildings=buildings, vegetation=trees)
speed = result.physical_grid()          # m/s, NaN = no value
```

## Parameters

| Field | Type | Note |
|---|---|---|
| `wind_speed` | float | `> 0` and `<= 30` m/s (0 or > 30 is refused in 1.3). Rounding 3.9 to 3 shifts every cell by -23 % |
| `wind_direction` | int | Meteorological: 0 = from north, 90 = from east. Values outside 0-360 wrap. A fraction is refused |
| `latitude`, `longitude` | optional | Ignored by wind |

Wind takes buildings and trees (`vegetation`). It has no `ground_geometry`, no `context_geometry`, no `installations` (dropped with a warning) and no facade sensors. In SDK 1.3, `terrain_alignment` has no effect on wind: raised buildings move to z = 0 automatically (`WIND_GEOMETRY_MOVED_TO_GROUND`).

## Tiles

Wind tiles are 512 m with a step of 256 m, so they overlap. In SDK 1.3 (Python and TypeScript),
`run_area_and_wait` and `merge_area_jobs` (`mergeAreaJobs`) use directional blending by default so
overlaps merge seamlessly along `wind_direction` (pass `strategy="default"` to get the legacy centre
crop). On SDK 1.0, call `merge_area_jobs(schedule, strategy="directional_blend", wind_direction_deg=...)`.

## Pitfalls

- One snapshot only. Run several directions for a yearly picture, or use pedestrian wind comfort.
- 270 means from the west. This is easy to invert.
- Plot with a fixed scale (0 to 15 m/s, open top bin), not the grid min and max.

Read the result: [../interpretation/wind-results.md](../interpretation/wind-results.md)
