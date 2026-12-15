# Python quick start

Install, set the key, run one analysis on your own building, read the result.
This page shows the shape of the code. For each call, the docs page has the full detail.

- Guide: <https://infrared.city/docs/sdk/> (one file: <https://infrared.city/docs/sdk/sdk.md>)
- Client reference: <https://infrared.city/docs/sdk/python/>

## Contents

- [Install](#install-and-key) · [Site inputs](#site-inputs) · [Preview and run](#preview-and-run)
- [Plot](#look-at-it) · [Checks](#rules-that-save-you-a-run) · [Next](#next)

## Install and key

[Install the SDK](../install.md) and set `INFRARED_API_KEY`.

Load the key from your environment so that you can share the script safely.

## Site inputs

Use this block for the Python examples in this guide. Replace the
polygon and mesh with your site data. This block starts no jobs.

```python
# 1. The area: one GeoJSON polygon in WGS84, ring order [lon, lat].
lon, lat = 16.371, 48.208
polygon = {"type": "Polygon", "coordinates": [[
    [lon, lat], [lon + 0.004, lat], [lon + 0.004, lat + 0.003],
    [lon, lat + 0.003], [lon, lat]]]}

# 2. Your own geometry, in metres. The origin (0, 0) is the south-west
#    corner of the polygon bounding box. x is east, y is north, z is up.
#    This stand-in is one box tower, 20 m wide and 30 m high.
xy = [(100, 100), (120, 100), (120, 120), (100, 120)]
coordinates = [c for z in (0, 30) for x, y in xy for c in (x, y, z)]
indices = [0, 2, 1, 0, 3, 2, 4, 5, 6, 4, 6, 7, 0, 1, 5, 0, 5, 4,
           1, 2, 6, 1, 6, 5, 2, 3, 7, 2, 7, 6, 3, 0, 4, 3, 4, 7]
buildings = {"tower": {"coordinates": coordinates, "indices": indices}}
```

## Preview and run

Set `RUN_BUDGET` to the number of tokens for one run. Leave it unset
to see the estimate only. The limit covers initial submissions, so the
example turns off automatic retries. For another analysis, replace
`request` and pass the same layers to the preview and the run.

```python
import os

import numpy as np
from infrared_sdk import InfraredClient, SvfModelRequest
from infrared_sdk.analyses.types import AnalysesName

# 3. The client reads INFRARED_API_KEY from the environment.
client = InfraredClient()

# 4. The request. Sky view factor needs no weather and no time period.
request = SvfModelRequest(analysis_type=AnalysesName.sky_view_factors)

# 5. Check the planned job count and price. No job starts.
preview = client.preview_area(polygon, payload=request, buildings=buildings, exact=True)
print(preview.would_bill_jobs, preview.estimated_cost_tokens)

# 6. Check the budget and read the warnings before you use the grid.
budget = int(os.environ.get("RUN_BUDGET", "0"))
if budget <= 0:
    print("Preview only. Set RUN_BUDGET to run the simulation.")
    raise SystemExit(0)
if preview.estimated_cost_tokens is None or preview.estimated_cost_tokens > budget:
    raise SystemExit("The estimate exceeds RUN_BUDGET.")
result = client.run_area_and_wait(
    request, polygon, buildings=buildings, max_tokens=budget, retries=0
)
for warning in result.warnings:
    print(warning)

# 7. Read values with the helper. NaN means "no value".
grid = result.physical_grid()          # 2-D array, row 0 = south, 1 m cells
print(grid.shape, float(np.nanmin(grid)), float(np.nanmax(grid)))
print(result.bounds)                   # (west, south, east, north) of the grid
```

## Look at it

```python
import matplotlib
matplotlib.use("Agg")                  # no display needed
import matplotlib.pyplot as plt

fig, ax = plt.subplots(figsize=(5, 5))
# origin="lower" puts row 0 (south) at the bottom, so north is up.
im = ax.imshow(grid, origin="lower", cmap="viridis", vmin=0, vmax=100)
fig.colorbar(im, label="Sky view factor (%)")
fig.savefig("svf.png", dpi=120)
```

Use a fixed colour scale per analysis, so two runs stay comparable. See
[../recipes/rendering-results-well.md](../recipes/rendering-results-well.md).

## Rules that save you a run

- Use `physical_grid()` for values. Raw `merged_grid` can give plausible wrong values.
- Place the image with `result.bounds`. The grid can extend past the polygon.
- Preview the same inputs and check the price as well as the job count.
- If a tile still fails after retries, the call raises `AreaRunError`.
  See [errors-and-retries.md](errors-and-retries.md).
- To run several analyses on one geometry, pass a list as the first argument.
  You get a list of results in the same order.

## Next

| You want | Read |
|---|---|
| Your buildings, trees and ground | [Model inputs and footprint extrusion](../byo-inputs.md#extrude-a-footprint-in-python) |
| Weather, UTCI, solar radiation, a year or winter window | [weather-and-time.md](weather-and-time.md) |
| Values on facades, roofs or your own points | [surfaces-and-sensors.md](surfaces-and-sensors.md) |
| Rooms: daylight factor, energy balance | [interior.md](interior.md) |
| Errors, retries, no credits | [errors-and-retries.md](errors-and-retries.md) |
| Each analysis: parameters and how to read it | [Analysis guide](../analyses-at-a-glance.md) |
