# Pedestrian wind comfort (`pedestrian-wind-comfort`)

A comfort class for each cell, from a full time series of wind. The class follows one standard
that you choose. Cells hold class codes. Set `RUN_BUDGET` to the approved token cap.

## Contents

- [Safety](#safety-layer) · [Wind fields](#blended-wind-fields) · [Parameters](#parameters)
- [Pitfalls](#pitfalls)

Use the [site polygon](../python/quickstart.md#site-inputs). The example loads public buildings and trees.

```python
import os
from infrared_sdk import InfraredClient, PwcModelRequest
from infrared_sdk.analyses.types import AnalysesName, PwcCriteria
from infrared_sdk.models import TimePeriod, extract_weather_fields

client = InfraredClient()
budget = int(os.getenv("RUN_BUDGET", "0"))
buildings = client.buildings.get_area(polygon)
trees = client.vegetation.get_area(polygon).features
station_uuid = client.weather.get_weather_file_from_location(lat=lat, lon=lon)[0]["uuid"]
print(station_uuid)
year = TimePeriod(start_month=1, start_day=1, start_hour=0,
                  end_month=12, end_day=31, end_hour=23)
rows = client.weather.filter_weather_data(identifier=station_uuid, time_period=year)

request = PwcModelRequest(
    analysis_type=AnalysesName.pedestrian_wind_comfort,
    criteria=PwcCriteria.lawson_lddc,
    **extract_weather_fields(rows, ["windSpeed", "windDirection"]),   # two hourly lists
)
inputs = dict(buildings=buildings, vegetation=trees)
plan = client.preview_area(polygon, payload=request, exact=True, **inputs)
print(plan.would_bill_jobs, plan.estimated_cost_tokens)
if plan.estimated_cost_tokens is None or plan.estimated_cost_tokens > budget:
    raise ValueError("Check the wind comfort plan and budget")
result = client.run_area_and_wait(request, polygon, max_tokens=budget, **inputs)
classes = result.physical_grid()        # class codes; NaN = no value
labels = result.legend                  # class names, indexed by the code
safety = result.safety                  # yearly wind safety check; None if there is none
```

In TypeScript, use `await windComfort(client, uuid)` as the payload.
See the [quick start](../typescript/quickstart.md) for trees and buildings.

```ts
import type { InfraredClient } from "@infrared-city/infrared-sdk";
async function windComfort(client: InfraredClient, uuid: string) {
  const period = { start: { month: 1, day: 1, hour: 0 }, end: { month: 12, day: 31, hour: 23 } };
  const rows = await client.weather.filterWeatherData(uuid, { period });
  return { analysisType: "pedestrian-wind-comfort", criteria: "lawson-lddc",
    windSpeed: rows.map(r => r.windSpeed), windDirection: rows.map(r => r.windDirection) } as const;
}
```

## Safety layer

`result.safety` gives a separate yearly check for each cell. It gives the
share of hours above a speed limit and the safety class.

| Criteria (Python enum / wire string) | Safety speed | Fails when | `classes` |
|---|---|---|---|
| `lawson_lddc` / `lawson-lddc` | 15 m/s | more than 0.022 % of hours | pass, fail |
| `lawson_2001` / `lawson-2001` | 15 m/s (S15), 20 m/s (S20) | more than 0.023 % of hours | pass, S15, S20 (worst wins) |
| `davenport` / `davenport` | 15.1 m/s | 0.01 % of hours or more | pass, fail |
| `nen_8100_comfort`, `nen_8100_safety` / `nen-8100-*` | 15 m/s | 0.05 % (limited), 0.30 % (dangerous) | none, limited, dangerous |
| `vdi_3787` / `vdi-3787` | 15 m/s | 0.01 % of hours or more | pass, danger-not-excluded |
| `lawson_1970` / `lawson-1970` | none | no layer: `safety` is `None` | |

```python
if safety is not None:
    ratio = safety.ratio                 # exceedance / limit; 1 = at the limit; NaN = no value
    codes = safety.class_codes           # index into safety.classes; 0 = pass; 255 = no value
    failing = (codes > 0) & (codes < 255)
    pct = safety.exceedance              # [speeds, rows, cols], % of hours per year
    names = safety.labels                # object array of class names, None = no value
    safety.to_geotiff("pwc_safety.tif")  # GeoTIFF export (TS: safetyLayerToGeoTiff)
```

```ts
import type { AreaResult } from "@infrared-city/infrared-sdk";
function showSafety({ safety }: AreaResult) {
  if (safety) console.log(safety.classes, safety.thresholdsMs, safety.classCodes, safety.ratio);
}
```

## Blended wind fields

Check the warnings if the wind fields are missing or all hours are calm.
A fallback can change the comfort and safety maps.

## Parameters

- `criteria` (`PwcCriteria`): `vdi_3787`, `lawson_1970`, `lawson_2001`, `lawson_lddc`, `davenport`,
  `nen_8100_comfort`, `nen_8100_safety`. Wire/TypeScript strings use hyphens (`lawson-lddc`, `vdi-3787`).
- `wind_speed` and `wind_direction` are lists with one value per hour, of equal length.
  Do not mix them up with the single numbers of `wind-speed`.

## Pitfalls

- Class codes are not numbers to average. Report the area share for each class, or the mode.
- Mask NaN before you count a share: `valid = grid[~np.isnan(grid)]`.
- `nen_8100_safety` answers a safety question (storms) in its own comfort grid. For every criteria, read
  the yearly safety check in `result.safety`. A Lawson comfort grid never shows class S.
- `result.safety` is `None` for a server that does not send it, and for `lawson_1970`. It comes only with the job result archive of an area run, not with a direct (synchronous) response. `to_dict()` includes it.
- Summer-only and yearly weather give different classes. Keep the weather fixed when you compare designs.
- Use a discrete colour map and a class legend ([../recipes/rendering-results-well.md](../recipes/rendering-results-well.md)).

Read the result: [../interpretation/wind-results.md](../interpretation/wind-results.md)
