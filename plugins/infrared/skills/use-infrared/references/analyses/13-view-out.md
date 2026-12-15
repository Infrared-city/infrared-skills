# View-out (experimental)

Which apartments can see the park? Use `view-out` for a view from each
facade cell. It uses buildings, trees, installations, terrain and context.
No weather or time window is necessary.

## Choose what to see

- Give parks or water as `areas` and objects as `landmarks` in `layers`.
  Use named GeoJSON polygons in longitude and latitude for an area run
  or a saved city. You can also give meshes by ID in local metres.
- For a tower, keep it in `buildings` and give its landmark the same ID.
  With two IDs, the building hides the landmark, and the run warns
  `VIEW_LANDMARK_OVERLAPS_BUILDING`.
- The default gives the targets you supply. To see the parts of the view
  without targets, ask for composition.

Check that the park and the buildings are in the same site model.
Set `budget` to the approved number of tokens.
Use the same polygon and buildings for [wall temperature](14-wall-surface-temperature.md).

```python
from infrared_sdk import ViewOutModelRequest

park = {"type": "Feature", "id": "park", "properties": {},
        "geometry": {"type": "Polygon", "coordinates": [[
            [16.372, 48.209], [16.373, 48.209], [16.373, 48.2095],
            [16.372, 48.2095], [16.372, 48.209],
        ]]}}
feature_collection = {"type": "FeatureCollection", "features": [park]}
layers = {"areas": feature_collection}
view = ViewOutModelRequest(analysis_type="view-out", outputs=["composition", "areas"])
plan = client.preview_area(polygon, payload=view, buildings=buildings,
                           layers=layers, exact=True)
print(plan.would_bill_jobs, plan.estimated_cost_tokens)
if plan.estimated_cost_tokens is None or plan.estimated_cost_tokens > budget:
    raise ValueError("Check the view plan and budget")
view_result = client.run_area_and_wait(view, polygon, buildings=buildings,
                                       layers=layers, max_tokens=budget)
print(view_result.warnings)
park_share = view_result.named_columns["feature-view-percent:park"]
```

For all three outputs, set `outputs=["composition", "areas", "landmarks"]`
and supply both layers. Use the same layers to plan and run. The exact
plan checks the selection. The fast price can miss an invalid request.

## Read the columns

Read `result.named_columns`. Each measure has one float32 array, for
example `sky-percent` or `feature-view-percent:park`. NaN means no value.
`result.columns.physical_values()` gives only the first measure, and
`result.columns` is `None` for a single-response result.

Share of view and share of silhouette are two measures. A distant tower
can be fully visible in silhouette and still take a small share of the view.
Check which percentage you display. Composition gives shares of sky,
terrain, buildings and vegetation together, and open space below the horizon, plus
median view distance in metres. A covered sensor or a sensor that faces
straight up or down has no reading.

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
