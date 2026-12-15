# Read and place a result grid

## Contents

- [Decode values](#always-read-through-the-helper) · [Grid](#the-grid) · [Masks](#masks-and-zeros)
- [Plot bounds](#plot-bounds-fix-them-for-each-analysis) · [GeoTIFF](#export-to-geotiff)

Ground grid runs return an `AreaResult`. The same rules hold for wind, solar and thermal.

## Always read through the helper

Use the SDK's readers. Never read the raw array as physical values.
It can give plausible wrong results.

| | Python | TypeScript |
|---|---|---|
| Ground grid | `result.physical_grid()` (float64, NaN = no value; `dtype=np.float32` halves memory) | `areaGridValuesF32(result)` (Float32Array) |
| Facade or roof cells | `result.columns.physical_values()` | `surfaceValuesF32(columns)` |
| Render buffers | `result.columns.render_buffers()` | `surfaceRenderBuffers(columns)` |
| Legend range | `result.min_legend`, `result.max_legend` | `result.minLegend`, `result.maxLegend` |

For wind comfort, read [class names](wind-results.md) from `result.legend`.
There is no numeric legend range. Check [units](../../SKILL.md#simulations)
before you plot a result.

## The grid

| Property | Value |
|---|---|
| Cell pitch | 1 m by 1 m |
| One tile | 512 m. A larger area is tiled |
| Outside the polygon, or off the terrain | NaN. This is "no data", not "cold" or "dark" |
| Under a building footprint, on a terrain-draped run | Can be 0.0. Mask the footprint before you measure ground values. |
| Row 0 | South edge of the grid |
| Column 0 | West edge of the grid |
| North up | `origin="lower"` in matplotlib, unflipped in Plotly |
| Extent | `result.bounds` = (west, south, east, north) of the real grid |

Keep the whole image when you use `result.bounds`. The grid can extend
past the polygon. For a north-up image in Leaflet, Canvas or MapLibre,
reverse the rows once. XYZ tiles already start in the north.

## Masks and zeros

Exclude footprints and missing cells from ground statistics. For a mesh,
project its triangles onto the horizontal plane. Use their union as
the footprint. Supply a Boolean `footprints` array on the same grid.

```python
import numpy as np

grid = result.physical_grid()
valid = np.isfinite(grid) & ~footprints
if not valid.any():
    raise ValueError("No valid ground cells")
share_above = (grid[valid] > threshold).mean()
```

Keep missing ground cells transparent. On a facade, a value of zero
can mean full shade. Check [overlapping solids](../geometry-pitfalls.md)
and use the validity mask to identify missing values.

## Plot bounds: fix them for each analysis

For one map, `min_legend` and `max_legend` give the result range.
For several designs, use one range so the same colour has the same
meaning. Use the same scale for roofs and facades.

```python
from infrared_sdk import registry_fixed_range, shared_legend_range

vmin, vmax = shared_legend_range([baseline, proposed])
wind_limits = registry_fixed_range("wind-speed")
```

In TypeScript, use `sharedLegendRange` or `await registryFixedRange("wind-speed")`.

| Measure | Suggested display scale |
|---|---|
| Wind speed | 0 to 20 m/s. The upper end is open. Use the last colour above 20 and label it `> 20 m/s`. |
| UTCI | Use the shared range for the study in °C. |
| Sky view, daylight availability, comfort statistics | 0 to 100% |
| Direct sun hours | 0 to the number of selected daylight hours |
| Solar radiation | Choose one range for the study period in kWh/m². |

The display scale does not limit the input wind speed. See
[wind inputs](../analyses/01-wind-speed.md#parameters).
For a [difference map](../recipes/compare-and-derive.md), use a separate
scale with zero at the centre.

## Export to GeoTIFF

For an area result, use `result.to_geotiff("result.tif")` or
`await areaResultToGeoTiff(result, { path: "result.tif" })`.
For [saved layers](../saved-city.md#read-and-export), use the project export.

If you need to write a custom raster, flip the rows for north-up output.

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

For a metric raster, reproject the file to the local projected CRS.
Install `rasterio` separately for this example.
