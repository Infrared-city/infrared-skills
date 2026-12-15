# Wind speed (`wind-speed`)

Wind speed near pedestrian height, for one speed and one direction. Cells are m/s.
Use it for the flow field. For comfort over a year, use pedestrian wind comfort.

Set `RUN_BUDGET` to the approved token cap.

```python
import os
from infrared_sdk import InfraredClient, WindModelRequest
from infrared_sdk.analyses.types import AnalysesName

client = InfraredClient()
budget = int(os.getenv("RUN_BUDGET", "0"))
polygon = {"type": "Polygon", "coordinates": [[
    [16.371, 48.208], [16.374, 48.208], [16.374, 48.210],
    [16.371, 48.210], [16.371, 48.208],
]]}
buildings = client.buildings.get_area(polygon)
trees = client.vegetation.get_area(polygon).features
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

Trees affect wind. The SDK drops installations with a warning. A change
to shade structures alone leaves wind unchanged.
The wind model uses height above ground. The SDK lowers raised
buildings for wind and ignores `terrain_alignment`.

## Tiles

Wind speed and pedestrian wind comfort both incur charges. A small site
can need only one job. The 512 m tiles overlap at 256 m steps.
Check the [preview](../run-model.md#4-cost) with `payload=` or read
`tokens` from the saved-city price.

## Pitfalls

- One snapshot only. Run several directions for a yearly picture, or use pedestrian wind comfort.
- Plot with a fixed scale (0 to 15 m/s, open top bin), not the grid min and max.

Read the result: [../interpretation/wind-results.md](../interpretation/wind-results.md)
