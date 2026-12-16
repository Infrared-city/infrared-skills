# Quick start

## Client

```python
# Install from SKILL.md. Set INFRARED_API_KEY in this process.
# Run these blocks in order. The Run block spends tokens.
import numpy as np
from infrared_sdk import InfraredClient, SvfModelRequest
from infrared_sdk.analyses.types import AnalysesName

client = InfraredClient()
```

## Site inputs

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

## Sky view

```python
request = SvfModelRequest(analysis_type=AnalysesName.sky_view_factors)
```

## Optional estimate and limit

```python
# Uncomment for a full estimate. Omit exact for a quick estimate.
# plan = client.preview_area(polygon, payload=request, buildings=buildings, exact=True)
# print(plan.estimated_cost_tokens)
options = {"buildings": buildings}
# Optional cap on initial submissions. Disable retry rounds for this example.
# options.update(max_tokens=limit, retries=0)
```

## Run

```python
result = client.run_area_and_wait(request, polygon, **options)
for warning in result.warnings:
    print(warning)
```

## Read grid

```python
grid = result.physical_grid()  # NaN means no value. Row 0 is south.
print(grid.shape, result.bounds, result.min_legend, result.max_legend)
```

## Draw map

```python
import matplotlib
matplotlib.use("Agg")                  # no display needed
import matplotlib.pyplot as plt

fig, ax = plt.subplots(figsize=(5, 5))
# origin="lower" puts row 0 (south) at the bottom, so north is up.
im = ax.imshow(grid, origin="lower", cmap="viridis", vmin=0, vmax=100)
fig.colorbar(im, label="Sky view factor (%)")
fig.savefig("svf.png", dpi=120)
client.close()  # After the last call
```
