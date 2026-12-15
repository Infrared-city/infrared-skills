# Draw results on a map or model

Start with the [grid readers, masks and scales](../interpretation/grid-conventions.md).
Decode the data once. Reuse it for each pointer position.

## Choose colours

Use a sequential palette such as `viridis` for values that increase
from low to high. For a [difference](compare-and-derive.md), use two
colours that meet at zero. Show the unit and the meaning of each end
of the scale. Keep the same colours when the user filters the data.

```python
import matplotlib.pyplot as plt
import numpy as np

# Use the masked difference from the comparison example.
limit = float(np.nanmax(np.abs(delta)))
if limit == 0:
    print("No change on the selected cells")
else:
    plt.imshow(delta, cmap="RdBu_r", origin="lower", vmin=-limit, vmax=limit)
    plt.colorbar(label="Change in UTCI (K)")
```

## Show classes

Use the [wind class names](../interpretation/wind-results.md) for the
current result. Give each name the same colour in all maps. For a
single result, you can draw one swatch for each class as follows.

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

## Draw surfaces

Use the [render buffers](../surface-results-integration.md) to clip
each texture to its outline. Show missing facade cells in a neutral
colour so the reader cannot see through the wall. For a click, read
the cell from the stored columns. This avoids a second run.

## Save a PNG

```python
from pathlib import Path

rows = result.to_list()[::-1]
png = client.weather.gen_grid_image(grid=rows, analysis_type=result.analysis_type)
Path("result.png").write_bytes(png)
```

For wind comfort, pass the criterion. For comfort statistics, pass the
subtype. In TypeScript, use `renderGridPng(rows, { analysisType })`.

## Draw the grid on terrain

The grid has no height values. Sample your terrain at each sensor in
the [run frame](../geospatial-crs.md#the-frame-rule). Draw the cells
slightly above the terrain.

```python
import numpy as np
from matplotlib.tri import LinearTriInterpolator, Triangulation

def drape_z(terrain_mesh, grid_shape, corner=(0.0, 0.0)):
    """Terrain height under every sensor of a merged grid; NaN where no triangle covers it.
    `corner` = the model point you submitted as (0, 0)."""
    v = np.asarray(terrain_mesh["coordinates"], dtype=float).reshape(-1, 3)
    f = np.asarray(terrain_mesh["indices"], dtype=int).reshape(-1, 3)
    ny, nx = grid_shape
    xs = corner[0] + np.arange(nx)          # column 0 = west
    ys = corner[1] + np.arange(ny)          # row 0 = south
    gx, gy = np.meshgrid(xs, ys)
    z = LinearTriInterpolator(Triangulation(v[:, 0], v[:, 1], f), v[:, 2])(gx, gy)
    return z.filled(np.nan)                 # (ny, nx)

z = drape_z(terrain_mesh, result.physical_grid().shape)
```

Check the terrain and the grid in a side view. Inspect the overlay
on a known building before you share the image.
