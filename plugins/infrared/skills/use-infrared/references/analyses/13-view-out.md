# View-out (experimental)

Use `view-out` to check the view from each facade cell. The analysis
uses buildings, trees, installations, terrain and context.
No weather or time window is necessary.

## Choose what to see

- Supply your own park or water polygons as `areas`. Public data has no park or sea layer.
  In `layers`, use named GeoJSON polygons in longitude and latitude.
  Give objects as `landmarks` with mesh IDs and coordinates in local metres.
- For a tower, keep it in `buildings` and give its landmark the same ID.
  With two IDs, the building hides the landmark, and the run warns
  `VIEW_LANDMARK_OVERLAPS_BUILDING`.

Trees can block the view. Check the targets, buildings and trees on
one map. Set `RUN_BUDGET` to the approved token cap. Keep the polygon
and buildings for [wall temperature](14-wall-surface-temperature.md).

```python
import os
from infrared_sdk import InfraredClient, ViewOutModelRequest

client = InfraredClient()
budget = int(os.getenv("RUN_BUDGET", "0"))
polygon = {"type": "Polygon", "coordinates": [[
    [16.371, 48.208], [16.374, 48.208], [16.374, 48.210],
    [16.371, 48.210], [16.371, 48.208],
]]}
buildings = client.buildings.get_area(polygon)
trees = client.vegetation.get_area(polygon).features
park = {"type": "Feature", "id": "park", "properties": {},
        "geometry": {"type": "Polygon", "coordinates": [[
            [16.372, 48.209], [16.373, 48.209], [16.373, 48.2095],
            [16.372, 48.2095], [16.372, 48.209],
        ]]}}
inputs = dict(buildings=buildings, vegetation=trees,
              layers={"areas": {"type": "FeatureCollection", "features": [park]}})
view = ViewOutModelRequest(analysis_type="view-out", outputs=["composition", "areas"])
plan = client.preview_area(polygon, payload=view, exact=True, **inputs)
print(plan.would_bill_jobs, plan.estimated_cost_tokens)
if plan.estimated_cost_tokens is None or plan.estimated_cost_tokens > budget:
    raise ValueError("Check the view plan and budget")
view_result = client.run_area_and_wait(view, polygon, max_tokens=budget, **inputs)
print(view_result.warnings, list(view_result.named_columns))
```

Include `"landmarks"` in `outputs` if you also supply that layer.
Check [`VIEW_FEATURES_NOT_SUPPORTED`](../warnings-and-refusals.md).

## Read the columns

Read the IDs from `view_result.named_columns` or `project.stats()`.
Each column holds a float32 array. NaN means no value.
`columns.physical_values()` gives only the first measure.

Share of view and share of silhouette are two measures. A distant tower
can be fully visible in silhouette and still take a small share of the view.
Check which percentage you display. `outputs=["composition"]` gives the shares of
sky, terrain, buildings and vegetation, and open space below the horizon.
It also gives the median view distance in metres. A covered sensor or
a sensor that faces straight up or down has no reading.

`feature_reach_m` (`featureReachM`) defaults to 2,500 m. Increasing it
can include a distant landmark. Also give the buildings and hills
between the site and the target as [`context_geometry`](11-terrain-and-context.md).
Set `context_reach_m` to cover them. Increasing `feature_reach_m` alone
can leave out obstacles. Check `VIEW_TARGET_OUT_OF_REACH`.

Keep at most 16 view targets per tile (areas and landmarks together).
The SDK refuses a tile with more before it sends any job. The SDK can
split a large building into several jobs. Check the plan after
you change the number of landmarks or the sensor spacing.

See [View-out](https://infrared.city/docs/sdk/#view-out).
