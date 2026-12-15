# Wall surface temperature (experimental)

Use `wall-surface-temperature` to find hot walls that heat the street,
the rooms behind them and the people near them.
It returns the outside temperature of wall groups and a ground UTCI map.
Both use °C. The ground map measures how hot people feel.

Start with the [UTCI weather and site inputs](07-thermal-comfort-utci.md).
Include wall materials, green facades, installations and trees. Use the same
layers for the price check and the run. Set `budget` to the approved
number of tokens.

```python
from infrared_sdk import WallSurfaceTemperatureBaseRequest, WallSurfaceTemperatureRequest

request = WallSurfaceTemperatureRequest.from_weatherfile_payload(
    WallSurfaceTemperatureBaseRequest(analysis_type="wall-surface-temperature"),
    location, period, rows,
)
layers = dict(buildings=buildings, vegetation=trees, ground_materials=ground,
              installations=installations)
plan = client.preview_area(polygon, payload=request, exact=True, **layers)
print(plan.would_bill_jobs, plan.estimated_cost_tokens)
if plan.estimated_cost_tokens is None or plan.estimated_cost_tokens > budget:
    raise ValueError("Check the wall plan and budget")
result = client.run_area_and_wait(request, polygon, max_tokens=budget, **layers)
print(result.warnings)
walls = result.wall_surface_temperature
hottest = walls.top_buildings("max-c", 10)
```

To show wall temperatures on the [view-out](13-view-out.md) cells, use
**identical polygons and buildings** for both runs. Different origins
can silently assign temperatures to the wrong cells.

```python
if view_result.columns is None:
    raise ValueError("Use the facade columns from the view-out area run")
temperatures = walls.on_facade(view_result.columns, metric="max-c")
```

Check `summary_frame()` with pandas
or `summaryColumns()` in TypeScript. Use `daily_profile` (`dailyProfile`)
for the 24-hour profile and `quads()` for rectangles in a viewer.
In TypeScript, start at `result.wallSurfaceTemperature` and use `topBuildings`.

A wall inside another building can have no group. Check
`WALL_PARTS_INSIDE_BUILDINGS` if a building looks incomplete.
`WALL_GROUPS_WHOLE_FACES` means a very large tile groups whole faces
instead of cut pieces.
For a saved city, run `update` directly. You cannot import this result
with `take_over`.

See [Wall surface temperature](https://infrared.city/docs/sdk/#wall-surface-temperature).
