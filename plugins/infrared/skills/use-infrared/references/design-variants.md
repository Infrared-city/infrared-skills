# Design variants

Start with the site inputs from the [Python](python/quickstart.md#site-inputs)
or [TypeScript](typescript/quickstart.md#site-inputs) quick start.
Keep the original buildings for the baseline. Change one item per variant
so you can identify its effect.

![Shade and light through installations](images/installations-section.svg)

## Python

Use the [run polygon](geospatial-crs.md#the-sdk-projection) for every
conversion. Keep meshes in metres. Convert tree and ground positions to
longitude and latitude.

```python
from infrared_sdk import local_to_lon_lat, lon_lat_to_local, polygon_origin

origin = polygon_origin(polygon)

def ll(x: float, y: float) -> list[float]:
    return list(local_to_lon_lat(origin, x, y))

# Add materials to a copy of the quick start mesh.
block = {
    **buildings["tower"],
    "material": {"version": 1, "preset": "brick"},
    "roof-material": {"version": 1, "preset": "green-roof-extensive"},
}
variant_buildings = {"tower": block}

trees = {"tree": {
    "type": "Feature",
    "geometry": {"type": "Point", "coordinates": ll(80, 90)},
    "properties": {"genus": "Platanus", "height": 10, "crownDiameter": 8},
}}

ring = [ll(70, 80), ll(90, 80), ll(90, 100), ll(70, 100), ll(70, 80)]
ground = {"vegetation": {"type": "FeatureCollection", "features": [{
    "type": "Feature", "geometry": {"type": "Polygon", "coordinates": [ring]},
    "properties": {"irrigated": True},
}]}}

# Place a two-sided sail at the south-west corner of the lawn.
x, y = lon_lat_to_local(origin, *ring[0])
installations = {"sail": {
    "coordinates": [x, y, 4, x + 6, y, 4, x + 6, y + 5, 4, x, y + 5, 4],
    "indices": [0, 1, 2, 0, 2, 3, 0, 2, 1, 0, 3, 2],
    "material": {"version": 1, "preset": "shade-sail-light", "transmittance": 0.2},
}}
```

## TypeScript

Use `polygon` from the TypeScript quick start after `await initializeCore()`. To place a tree
and check its position in the model, use both directions of the conversion.

```ts
import { localToLonLat, lonLatToLocal, polygonOrigin } from "@infrared-city/infrared-sdk";

const origin = polygonOrigin(polygon);
const point = localToLonLat(origin, 80, 90);
const trees = { tree: {
  type: "Feature", geometry: { type: "Point", coordinates: point },
  properties: { genus: "Platanus", height: 10, crownDiameter: 8 },
} } as const;
const [x, y] = lonLatToLocal(origin, ...point);
```

## Check each change

- Check [tree sizes](byo-inputs.md#trees) and [ground boundaries](byo-inputs.md#ground-materials).
- For UTCI, `physics="standard"` ignores `roof-material`.
  See [physics levels](analyses-at-a-glance.md#physics-tiers-for-utci-and-tcs).
- For `light-paint`, UTCI includes the cooler wall. It omits sunlight
  that the wall reflects onto people.
- Check [which models use the installation](design-parameters.md#how-installations-affect-each-analysis).
  For panels, see [PV yield](analyses/06-solar-radiation.md#pv-yield-from-panels).
- Follow the [variant workflow](agent-workflow.md). For example, to
  test the sail alone, keep `buildings` in both runs and add
  `installations` only to the second. Preview each set of inputs first.
