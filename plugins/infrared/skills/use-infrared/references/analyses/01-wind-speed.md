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
    wind_speed=4.5,         # float, m/s, 0 or more. Do not round an EPW mean.
    wind_direction=270,     # whole degrees (int), wind FROM this bearing (270 = from the west)
)
result = client.run_area_and_wait(request, polygon, buildings=buildings, vegetation=trees)
speed = result.physical_grid()          # m/s, NaN = no value; tiles join with no seams
```

## Parameters

| Field | Type | Note |
|---|---|---|
| `wind_speed` | float | 0 or more (m/s). Rounding 3.9 to 3 shifts every cell by -23 % |
| `wind_direction` | int | Meteorological: 0 = from north, 90 = from east. Values outside 0-360 wrap. A fraction is refused |
| `latitude`, `longitude` | optional | Ignored by wind |

Wind takes buildings, trees and ground. It reads no terrain, no `context_geometry` near the tile and no facade sensors. Each building stands on z = 0 with its height above its own ground, also when your scene sits on terrain. `terrain_alignment` has no effect on wind.

## Tiles

Wind tiles overlap. The SDK blends wind speed along the wind direction by itself, so the tiles
join with no seams. You do not need a `strategy` argument (`run_area_and_wait`, `runAreaAndWait`,
and a merge with no `strategy` all blend). In Python, pedestrian wind comfort computes the wind fields
first and then classifies the blended wind, so its classes do not step at a tile edge either
(details in [02](02-pedestrian-wind-comfort.md)).

## Pitfalls

- One snapshot only. Run several directions for a yearly picture, or use pedestrian wind comfort.
- 270 means from the west. This is easy to invert.
- Plot with a fixed scale (0 to 15 m/s, open top bin), not the grid min and max.

Read the result: [../interpretation/wind-results.md](../interpretation/wind-results.md)
