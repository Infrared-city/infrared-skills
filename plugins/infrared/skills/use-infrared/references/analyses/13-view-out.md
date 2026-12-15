# View-out (experimental)

Which apartments can see the park? Use `view-out` for a view from each
facade cell. It uses buildings, trees, installations, terrain and context.
No weather or time window is necessary.

## Choose what to see

- Give parks or water as `areas` and objects as `landmarks` in `layers`.
  Use named GeoJSON polygons in longitude and latitude for an area run
  or a saved city. You can also give meshes by ID in local metres.
- For a tower, keep it in `buildings` and give its landmark the same ID.
  With two IDs, the building can block the view of itself.
- The default gives the targets you supply. To see the parts of the view
  without targets, ask for composition.

```python
from infrared_sdk import ViewOutModelRequest

view = ViewOutModelRequest(analysis_type="view-out", outputs=["composition"])
plan = client.preview_area(polygon, payload=view, buildings=buildings, exact=True)
```

For all three outputs, set `outputs=["composition", "areas", "landmarks"]`
and supply both layers. Use the same layers to plan and run. The exact
plan checks the selection. The fast price can miss an invalid request.

## Read the columns

For several measures, select one from `result.named_columns`. For a
single measure, read `result.columns.physical_values()`. A distant tower can have
its whole silhouette visible and still fill very little of the view.
Check which percentage you display. Composition gives shares of sky,
terrain, buildings and vegetation together, and open space below the horizon, plus
median view distance in metres. A covered sensor or a sensor that faces
straight up or down has no reading.

`feature_reach_m` (`featureReachM`) defaults to 2,500 m. Increasing it
can include a distant landmark. Also supply the buildings and hills
between the site and the target as [context](11-terrain-and-context.md).
Check `VIEW_TARGET_OUT_OF_REACH` and keep at most 16 targets per tile.
A large building can split into several jobs. Check the plan after
you change the number of landmarks or the sensor spacing.

See [View-out](https://infrared.city/docs/sdk/#view-out).
