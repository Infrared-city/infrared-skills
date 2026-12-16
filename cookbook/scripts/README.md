# Python scripts

Use Python 3.11 or later. Follow the [SDK installation guide](../../plugins/infrared/skills/use-infrared/SKILL.md#preview-install)
and set `INFRARED_API_KEY` in your environment. Install Matplotlib for the maps
and Shapely 2.1 or later for the geometry examples.

| Script | What you can do |
|---|---|
| [Quick start](quickstart.py) | Draw sky view factor from public buildings. |
| [Your geometry](own_geometry.py) | Read GeoJSON and draw direct sun hours. |
| [Thermal comfort](comfort.py) | Use local weather, trees and ground materials for UTCI. |
| [Save a wind map](take_over_wind.py) | Import a completed run and try a tree variant. |
| [Blender](blender/) | Show facade results in Blender. |

The scripts use optional [estimates and token limits](../../plugins/infrared/skills/use-infrared/references/sdk-overview.md#estimates-and-limits).
For the first three scripts, answer `n` at the prompt to stop after the
free preview. The Vienna sun and comfort examples use flat ground.
If you see `FAR_SHADING_NOT_APPLIED`, check [terrain and distant shade](../../plugins/infrared/skills/use-infrared/references/inputs.md#terrain-and-far-context)
before you use the map.

## Contents

- [Save a wind map](#save-a-wind-map) · [Check a request](#check-a-request) · [Draw ground results](#draw-ground-results)
- [Terrain mesh](#terrain-mesh)

## Save a wind map

From this folder, run `python take_over_wind.py` for a free preview.
The example uses two buildings with a street between them.

To save the result, run `python take_over_wind.py --run out/wind`.
Choose a new folder. The script asks before it starts each simulation.

1. The script shows a wind estimate. If you accept, the script runs
   the analysis and saves the result as `imported`.
2. The script shows a plan for a row of trees. If you accept, the script saves
   the new design as `park`. You can still read the original map.

If you already have the result, start at `project.take_over` with the original
schedule, request and layers. The import starts no simulation. See
[Import a finished run](../../plugins/infrared/skills/use-infrared/references/saved-city.md#import-a-finished-run).

## Check a request

These examples use invalid inputs to show how to read an error.

```python
from pydantic import ValidationError
from infrared_sdk import AnalysesName, InfraredClient, WindModelRequest
from infrared_sdk.tiling.validation import PolygonValidationError

# 1. Payload errors: raised when you build the request. No network call.
try:
    WindModelRequest(analysis_type=AnalysesName.wind_speed, wind_speed=4.5, wind_direction=22.5)
except ValidationError as exc:
    print("bad request:", exc.errors()[0]["loc"])         # a fractional bearing is refused

# 2. Polygon errors: raised by preview_area.
try:
    with InfraredClient() as client:
        client.preview_area(
            {"type": "Polygon", "coordinates": [[[0, 0], [1, 1], [0, 0]]]},
            analysis_type="sky-view-factors",
        )
except PolygonValidationError as exc:
    print("bad polygon:", str(exc)[:60])
```

## Draw ground results

Use separate runs for the examples below. See the [result guide](../../plugins/infrared/skills/use-infrared/references/results.md).

### Share above a threshold

Draw the footprint mask over the grid. Check the bounds, row order and building positions before you calculate the share.

```python
import numpy as np

grid = result.physical_grid()
valid = np.isfinite(grid) & ~footprints
if not valid.any():
    raise ValueError("No valid ground cells")
share_above = (grid[valid] > threshold).mean()
```

### Wind comfort classes

```python
import matplotlib.colors as colors
import matplotlib.pyplot as plt
import numpy as np

labels = result.legend
if not labels:
    raise ValueError("Expected a class legend")
cmap = plt.get_cmap("viridis", len(labels))
norm = colors.BoundaryNorm(np.arange(len(labels) + 1) - 0.5, cmap.N)
plt.imshow(result.physical_grid(), cmap=cmap, norm=norm,
           origin="lower", interpolation="nearest")
plt.colorbar(ticks=range(len(labels))).ax.set_yticklabels(labels)
```

### UTCI change

Use the masked `delta` from the [Python example](../../plugins/infrared/skills/use-infrared/references/python/reference.md#results-and-export).

```python
import matplotlib.pyplot as plt
import numpy as np
limit = float(np.nanmax(np.abs(delta)))
if limit == 0:
    print("No change on the selected cells")
else:
    plt.imshow(delta, cmap="RdBu_r", origin="lower", vmin=-limit, vmax=limit)
    plt.colorbar(label="Change in UTCI (K)")
```

### Custom north-up GeoTIFF

Install `rasterio`. Reproject the output for a metric raster.

```python
import numpy as np
import rasterio
from rasterio.transform import from_bounds

west, south, east, north = result.bounds
grid = result.physical_grid().astype("float32")
height, width = grid.shape
with rasterio.open("result.tif", "w", driver="GTiff", height=height, width=width, count=1,
                   dtype="float32", crs="EPSG:4326", nodata=float("nan"),
                   transform=from_bounds(west, south, east, north, width, height)) as dst:
    dst.write(np.flipud(grid), 1)
```

## Terrain mesh

Use a height grid in site metres. Row zero is south.

```python
import numpy as np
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
slope = 2.0 + 0.5 * np.arange(40)[None, :] * np.ones((40, 1))   # rises 0.5 m per 10 m, to the east
terrain = terrain_mesh_from_grid(slope, step=10.0)
```

### Drape a ground result

Use the original mesh and [the site origin](../../plugins/infrared/skills/use-infrared/references/inputs.md#the-sdk-projection) from `polygon_origin(polygon)`. Check the grid bounds before you sample.

```python
from matplotlib.tri import LinearTriInterpolator, Triangulation
from infrared_sdk import lon_lat_to_local
import numpy as np

def drape_z(terrain_mesh, result, origin):
    """Sample a local terrain mesh under each cell. Return NaN outside the mesh."""

    v = np.asarray(terrain_mesh["coordinates"], dtype=float).reshape(-1, 3)
    f = np.asarray(terrain_mesh["indices"], dtype=int).reshape(-1, 3)
    ny, nx = result.physical_grid().shape
    west, south, east, north = result.bounds
    x0, y0 = lon_lat_to_local(origin, west, south)
    x1, y1 = lon_lat_to_local(origin, east, north)
    xs = x0 + (np.arange(nx) + 0.5) * (x1 - x0) / nx
    ys = y0 + (np.arange(ny) + 0.5) * (y1 - y0) / ny

    gx, gy = np.meshgrid(xs, ys)
    z = LinearTriInterpolator(Triangulation(v[:, 0], v[:, 1], f), v[:, 2])(gx, gy)
    return z.filled(np.nan)                 # (ny, nx)
z = drape_z(terrain, result, origin)
```
