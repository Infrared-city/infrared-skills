# Python: values on facades, roofs and your own points

## Contents

- [Facades and roofs](#facades-and-roofs) · [Sensor points](#your-own-sensor-points) · [Terrain](#terrain-and-context-shade)
- [Limits](#limits)

By default the values sit on a 1 m ground grid. You can move the sensors:

| You set | Sensors land on | Comes back as |
|---|---|---|
| nothing | the ground, 1 m grid (drapes onto terrain) | `AreaResult`: `physical_grid()` |
| `analysis_surfaces` | facades, roofs or both of your buildings | `SurfaceAnalysisResult`: `columns` |
| `sensor_points` | exactly the points you give | `{"output": [...]}`, one value per point |

Only four analyses take facade and point sensors: solar radiation, sky view factor,
direct sun hours and daylight availability. UTCI, thermal comfort
statistics (TCS) and wind take no facade or point sensors.
You cannot use `analysis_surfaces` and `sensor_points` in one request.

See [Facade and roof results](https://infrared.city/docs/sdk/#facade-and-roof-runs).

## Facades and roofs

Use the [site inputs](quickstart.md#site-inputs). Set `budget` to the approved tokens for this run.

```python
import numpy as np
from infrared_sdk import InfraredClient, SvfModelRequest
from infrared_sdk.analyses.types import AnalysesName

client = InfraredClient()
request = SvfModelRequest(
    analysis_type=AnalysesName.sky_view_factors,
    analysis_surfaces="all",        # "facades", "roofs" or "all"
    surface_grid_size=3.0,          # cell size in metres, minimum 0.25
)

# Pass payload= and buildings=. Without them the job count can be too low.
preview = client.preview_area(polygon, payload=request, buildings=buildings, exact=True)
print(preview.would_bill_jobs, "jobs,", preview.sensor_count, "sensors", preview.estimated_cost_tokens, "tokens")

if preview.estimated_cost_tokens is None or preview.estimated_cost_tokens > budget:
    raise ValueError("Check the estimate and budget")
result = client.run_area_and_wait(request, polygon, buildings=buildings, max_tokens=budget, retries=0)

cols = result.columns                       # every surface of the run, by row
values = cols.physical_values()             # real values, NaN = no value
print(len(cols.ids), "surfaces,", values.shape[0], "cells")
print("min/max legend:", result.min_legend, result.max_legend)

# Per-building roll-up: area, mean and peak.
for building_id, agg in result.aggregates["buildings"].items():
    print(building_id, round(agg.mean, 1), round(agg.peak, 1))
```

A surface at exactly 0.0 is real data (a party wall, a light well). It is not a gap.
A cell with no value is NaN. Keep NaN separate from valid zeros.
Large faces at 0 can also come from overlapping solids: [../geometry-pitfalls.md](../geometry-pitfalls.md).

### Draw it fast: render buffers

One mesh per cell slows drawing. The render buffers are a few flat arrays that deck.gl,
three.js or raw WebGL read directly.

```python
buffers = cols.render_buffers()
print(buffers.values.dtype, buffers.values.shape, buffers.value_min, buffers.value_max)
```

The buffers hold the outline triangles, the frames, one value per cell, and a validity mask.
Check the mask because zero can be a real value.
Use one colour scale for roofs and facades. To draw the result later,
save the matching layout. See `FacadeLayout` and `attach_values` in the guide.

## Your own sensor points

Own points run as one job and not as an area run. Send the geometry with the points.
Coordinates are in the metre frame of your geometry. The SDK refuses very large lists.

```python
request = SvfModelRequest(
    analysis_type=AnalysesName.sky_view_factors,
    geometries=buildings,                          # your meshes, in metres
    sensor_points=[[110, 90, 1.5], [110, 130, 15.0]],
    sensor_normals=[[0, -1, 0], [0, 1, 0]],        # optional: one normal per point
)
out = client.analyses.run_and_wait(request)
print(out["output"])                               # one value per point, same order
```

## Terrain and context shade

Use `ground_geometry` for terrain. The ground grid then drapes onto it.
Without `ground_geometry`, the ground is a flat plane at z = 0, with no error.
`context_geometry` holds far objects that only cast shade.
An object inside the analysed tile goes in as a building, not as context: the tile and
its margin get no context, so the SDK leaves those triangles out (warning `CONTEXT_IN_DETAIL_ZONE`).
It needs terrain, facade sensors or own points beside it.

```python
def terrain_mesh_from_grid(elevation, step=10.0):
    """Heights in metres, shape (ny, nx), on a regular grid -> one SDK mesh."""
    elevation = np.asarray(elevation, dtype=float)
    ny, nx = elevation.shape
    gx, gy = np.meshgrid(step * np.arange(nx), step * np.arange(ny))
    verts = np.stack([gx, gy, elevation], axis=-1).reshape(-1, 3)
    i, j = np.meshgrid(np.arange(nx - 1), np.arange(ny - 1))
    a = (j * nx + i).ravel()
    b, c, d = a + 1, a + nx, a + nx + 1
    tris = np.concatenate([np.stack([a, b, d], 1), np.stack([a, d, c], 1)])
    return {"coordinates": verts.ravel().tolist(), "indices": tris.ravel().tolist()}

# A gentle slope that covers the whole polygon (about 340 m by 330 m).
slope = 2.0 + 0.5 * np.arange(40)[None, :] * np.ones((40, 1))   # rises 0.5 m per 10 m, to the east
terrain = terrain_mesh_from_grid(slope, step=10.0)

request = SvfModelRequest(
    analysis_type=AnalysesName.sky_view_factors,
    ground_geometry={"terrain": terrain},
    terrain_alignment="auto-align",   # seats buildings on the terrain
)
preview = client.preview_area(polygon, payload=request, buildings=buildings, exact=True)
print(preview.would_bill_jobs, preview.estimated_cost_tokens)
if preview.estimated_cost_tokens is None or preview.estimated_cost_tokens > budget:
    raise ValueError("Check the estimate and budget")
result = client.run_area_and_wait(request, polygon, buildings=buildings, max_tokens=budget, retries=0)
grid = result.physical_grid()          # a raster with no z: re-sample your terrain to draw it in 3D
print(grid.shape)
```

More on terrain, alignment modes and the drape:
[../analyses/11-terrain-and-context.md](../analyses/11-terrain-and-context.md).
A building mesh that comes from a BIM solid terrain: keep only the up-facing triangles.

## Limits

The SDK splits or refuses oversized input and warns you. Simplify
meshes or raise `surface_grid_size`. Preview the new plan before you run.
