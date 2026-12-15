# Wind speed (`wind-speed`)

Wind speed near pedestrian height, for one speed and one direction. Cells are m/s.
Use it for the flow field. For comfort over a year, use pedestrian wind comfort.

Run: shape of the call is in [../python/weather-and-time.md](../python/weather-and-time.md#wind).
Doc: <https://infrared.city/docs/sdk/python/>

```python
from infrared_sdk import WindModelRequest
from infrared_sdk.analyses.types import AnalysesName

request = WindModelRequest(
    analysis_type=AnalysesName.wind_speed,
    wind_speed=4.5,         # float, m/s, > 0 and <= 30. Do not round an EPW mean.
    wind_direction=270,     # whole degrees (int), wind FROM this bearing (270 = from the west)
)
plan = client.preview_area(polygon, payload=request, buildings=buildings, vegetation=trees, exact=True)
print(plan.would_bill_jobs, plan.estimated_cost_tokens)
if plan.estimated_cost_tokens is None or plan.estimated_cost_tokens > budget:
    raise ValueError("Check the wind plan and budget")
result = client.run_area_and_wait(request, polygon, buildings=buildings,
                                  vegetation=trees, max_tokens=budget)
speed = result.physical_grid()          # m/s, NaN = no value
```

## Parameters

| Field | Type | Note |
|---|---|---|
| `wind_speed` | float | `> 0` and `<= 30` m/s. Keep the fractional part of the speed |
| `wind_direction` | int | Meteorological: 0 = from north, 90 = from east. Use whole degrees from 0 to 360. The SDK refuses fractions |
| `latitude`, `longitude` | optional | Ignored by wind |

Trees affect wind. The SDK drops installations with a warning.
The wind model uses height above ground. The SDK lowers raised
buildings for wind and ignores `terrain_alignment`.

## Tiles

Wind tiles are 512 m wide but step 256 m, so a wind analysis plans about four times the jobs of a solar or thermal analysis on the same area. Preview with `payload=`.

## Pitfalls

- One snapshot only. Run several directions for a yearly picture, or use pedestrian wind comfort.
- 270 means from the west. This is easy to invert.
- Plot with a fixed scale (0 to 15 m/s, open top bin), not the grid min and max.

Read the result: [../interpretation/wind-results.md](../interpretation/wind-results.md)
