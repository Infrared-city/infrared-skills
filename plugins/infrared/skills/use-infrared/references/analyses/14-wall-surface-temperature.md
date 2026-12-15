# Wall surface temperature (experimental)

Use `wall-surface-temperature` to find walls that stay hot after sunset.
It returns the outside temperature of wall groups and a ground UTCI map.
Both use °C. The ground map measures how hot people feel.

Start with the [UTCI weather and site inputs](07-thermal-comfort-utci.md).
Include wall materials, trees and shade. Check the exact price with the
same layers before you run.

```python
from infrared_sdk import WallSurfaceTemperatureBaseRequest, WallSurfaceTemperatureRequest

request = WallSurfaceTemperatureRequest.from_weatherfile_payload(
    WallSurfaceTemperatureBaseRequest(analysis_type="wall-surface-temperature"),
    location, period, rows,
)
layers = dict(buildings=buildings, vegetation=trees, ground_materials=ground)
plan = client.preview_area(polygon, payload=request, exact=True, **layers)
# Check the plan and set budget to the approved number of tokens.
result = client.run_area_and_wait(request, polygon, max_tokens=budget, **layers)
walls = result.wall_surface_temperature
hottest = walls.top_buildings("max-c", 10)
```

A group covers one building, one plan cell (about 5 m), one of four
orientations and a 3 m height band. Check `summary_frame()` with pandas
or `summaryColumns()` in TypeScript. Use `daily_profile` (`dailyProfile`)
for the 24-hour profile and `quads()` for rectangles in a viewer.
In TypeScript, start at `result.wallSurfaceTemperature` and use `topBuildings`.

A wall inside another building can have no group. Check
`WALL_PARTS_INSIDE_BUILDINGS` if a building looks incomplete.
`WALL_GROUPS_WHOLE_FACES` means a large tile uses whole faces.
For a saved city, run `update` directly. You cannot import this result
with `take_over`.

See [Wall surface temperature](https://infrared.city/docs/sdk/#wall-surface-temperature).
