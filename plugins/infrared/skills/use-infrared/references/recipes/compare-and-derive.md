# Compare results

Use completed results from the [variant workflow](../agent-workflow.md).
Check the units, period and sensor positions. Draw both maps on the
[same scale](../interpretation/grid-conventions.md#plot-bounds-fix-them-for-each-analysis).
Overlay the footprints. Stop if the maps do not line up.

## Ground difference

![Subtract baseline A from variant B](../images/ab-compare.svg)

Use two UTCI grids. Supply a Boolean mask `inside` for the study area.
Exclude building footprints from both designs. A negative change means
that the variant is cooler.

```python
import numpy as np

a = baseline.physical_grid()
b = variant.physical_grid()
if a.shape != b.shape or not np.array_equal(baseline.bounds, variant.bounds):
    raise ValueError("Check grid alignment")
if inside.shape != a.shape or inside.dtype != bool:
    raise ValueError("Check the study mask")
valid = inside & np.isfinite(a) & np.isfinite(b)
if not valid.any():
    raise ValueError("No common ground cells")
delta = np.where(valid, b - a, np.nan)
mean_change_k = delta[valid].mean()
```

Draw the change with zero at the centre of the colour scale.
Report the area that the mask covers. For wind comfort, compare
[class shares](../interpretation/wind-results.md) instead of subtracting codes.

## Area-weighted solar radiation

For a [roof run](../python/surfaces-and-sensors.md#facades-and-roofs),
use the mean irradiation and area of each roof surface. Inspect any
missing values before you report the mean for the selected surfaces.

```python
import numpy as np

cols = solar_result.columns
use = np.isfinite(cols.mean) & np.isfinite(cols.area) & (cols.area > 0)
if not use.any():
    raise ValueError("No valid roof area")
mean_kwh_m2 = np.average(cols.mean[use], weights=cols.area[use])
```

For facades, group surfaces by [direction](../geospatial-crs.md#surface-uv-frames-results)
before you calculate the mean. For panel energy in kWh, use
[PV yield](../analyses/06-solar-radiation.md#pv-yield-from-panels).
