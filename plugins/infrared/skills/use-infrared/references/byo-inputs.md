# Bring your own buildings, trees and ground

## Contents

- [Coordinates](#match-the-coordinates) · [Extrude footprints](#extrude-a-footprint-in-python) · [CAD and BIM](#buildings-from-cad-or-bim)
- [Trees](#trees) · [Ground materials](#ground-materials) · [Terrain](#terrain-and-installations)
- [Public data](#mix-your-model-with-public-data)

Start with the model you want to test. Use public layers to fill gaps.
For files you upload in the browser, follow the [platform guide](platform-byo-upload.md).

## Match the coordinates

| Input | Shape | Coordinates |
|---|---|---|
| `polygon` | One GeoJSON Polygon with one closed ring | WGS84 `[lon, lat]` |
| `buildings` | One mesh per ID with flat `coordinates` and triangle `indices` | Metres from the south-west corner of the polygon bounds |
| `vegetation` | One GeoJSON Point Feature per ID | WGS84 `[lon, lat]` |
| `ground_materials` | One GeoJSON FeatureCollection per material | WGS84 `[lon, lat]` |

A swapped axis or a model in centimetres can still produce a plausible
map. Draw the layers together. Check x east, y north and z up.
[Reproject GIS data](geospatial-crs.md) before you make the meshes.
Local mesh coordinates need to stay below 100,000 m in magnitude.

## Extrude a footprint in Python

This helper takes one closed polygon without holes and a positive height
in metres. It needs Shapely 2.1 or later. For holes or a collection of
footprints, see the [cookbook helper](https://github.com/Infrared-city/infrared-skills/tree/main/cookbook/apps/python-fastapi/geometry.py).

```python
import math
import shapely
from shapely.geometry import Polygon
from shapely.geometry.polygon import orient

# Use the south-west corner of the run polygon bounds for every footprint.
lon0, lat0 = 16.371, 48.208

def to_metres(lon: float, lat: float) -> tuple[float, float]:
    scale = math.pi * 6_371_000 / 180
    return (lon - lon0) * scale * math.cos(math.radians(lat0)), (lat - lat0) * scale

def extrude(footprint: dict, height: float, base_z: float = 0.0) -> dict:
    """Closed solid from a GeoJSON Polygon (lon/lat) and a height in metres."""
    if footprint["type"] != "Polygon" or len(footprint["coordinates"]) != 1:
        raise ValueError("Use a single polygon without holes")
    points = footprint["coordinates"][0]
    if len(points) < 4 or points[0] != points[-1] or height <= 0:
        raise ValueError("Check the closed ring and height")
    ring = [to_metres(*point[:2]) for point in points[:-1]]
    poly = orient(Polygon(ring), 1.0)                       # counter-clockwise
    if not poly.is_valid or poly.is_empty or len(set(ring)) != len(ring):
        raise ValueError("Check the footprint for crossings and repeated points")
    ring = list(poly.exterior.coords)[:-1]
    slot = {p: i for i, p in enumerate(ring)}               # vertex -> index
    n = len(ring)
    coords = [c for z in (base_z, base_z + height) for x, y in ring for c in (x, y, z)]
    idx = []
    # Roof and floor: triangles that cover the footprint (also if concave).
    for tri in shapely.constrained_delaunay_triangles(poly).geoms:
        a, b, c = [slot[p] for p in list(tri.exterior.coords)[:3]]
        (xa, ya), (xb, yb), (xc, yc) = ring[a], ring[b], ring[c]
        if (xb - xa) * (yc - ya) - (xc - xa) * (yb - ya) < 0:   # make it counter-clockwise
            b, c = c, b
        idx += [n + a, n + b, n + c]                        # roof, faces up
        idx += [a, c, b]                                    # floor, faces down
    # Walls: two triangles per edge, faces out.
    for i in range(n):
        j = (i + 1) % n
        idx += [i, j, n + j, i, n + j, n + i]
    return {"coordinates": coords, "indices": idx}

footprint = {"type": "Polygon", "coordinates": [[
    [16.372, 48.209], [16.373, 48.209], [16.373, 48.210],
    [16.372, 48.210], [16.372, 48.209]]]}
buildings = {"block-a": extrude(footprint, 24.0)}
```

## Buildings from CAD or BIM

Give each building its own closed mesh with a bottom face. The wire key
is `geometries`. An open shell can pass with `BUILDING_SHELL_NOT_CLOSED`. Check that
the coordinates and indices are flat lists. Overlapping copies of the
same building can give [zero values on facades](geometry-pitfalls.md).
For OBJ and glTF, round coordinates before calling `clean_mesh` to
join nearly equal vertices. The example uses centimetre precision. Clean each building separately.

```python
import numpy as np
from infrared_sdk.geometry import clean_mesh

# Round first. clean_mesh joins only vertices at the exact same position,
# so rounding after it would leave near-equal vertices split.
rounded = np.round(np.asarray(mesh["coordinates"], dtype=float), 2)
cleaned = clean_mesh(rounded.ravel().tolist(), mesh["indices"])   # welds, drops bad triangles, orients outward
mesh = {"coordinates": cleaned.coordinates.tolist(),
        "indices": cleaned.indices.tolist()}
print(cleaned.report)
```

- **Facade and roof materials** use `"material"` and `"roof-material"`
  (Python `DotBimMesh.material` / `roof_material`). Always give a `preset`, as in
  `{"version": 1, "preset": "brick"}`. Without it, the SDK uses `default` and reports
  `MATERIAL_PRESET_MISSING`. In both SDKs, use kebab-case for `rho-solar` (0–1), `emissivity` (0–1) and
  `pv-efficiency` (0–0.4). For [panel yield](analyses/06-solar-radiation.md#pv-yield-from-panels), use `pv` installations.
  A field overrides the preset. Solar absorptivity is `1 - rho-solar`.
  The model treats `glass` as an opaque diffuse surface.
  Check `result.warnings` for invalid fields and unknown presets.

## Trees

- `{id: Feature}` with a Point in lon/lat. Properties: `genus`, `height` (m), `crownDiameter` (m).
- `genus` selects a tree model. Give the size separately. A missing
  height or crown diameter silently defaults to 6 m or 4 m respectively.
  A zero, negative, null or NaN size uses the default and gives
  `TREE_SIZE_DEFAULTED`. Trees outside `[-180, 180] x [-90, 90]` are refused before any job.
  Crown keys are the **diameter**, not the radius. A radius makes every tree half as wide.
  Other property names (`crown_radius`, `treeHeight`) are ignored. The SDK warns when a size-like key
  holds a number but is not read.
- Leaf-off: north of 23.5 N, trees are bare from November to March. This changes the three sun
  analyses. SVF always uses leaf-on. Set `"transmissivity-leaf-off"` (0 to 1) in the properties of
  one tree when you supply it. Layer edits cannot change that property.

## Ground materials

- One FeatureCollection in lon/lat for each material: `asphalt`, `concrete`, `soil`, `vegetation`, `water`.
  An unknown name raises. A UUID key is refused.
- UTCI, TCS, solar radiation and experimental wall surface temperature read them. Unspecified
  ground defaults to concrete. Solar radiation uses the ground reflectance
  of each material (0.2 without one).
- **Per-feature overrides:** a feature can carry `albedo` (0–1), `dt-max` (0–50 K),
  `irrigated: true`, or `soil-moisture` in its properties (beating the layer default). `ground_albedo`
  on the request sets one value for the whole run. Invalid values warn (`result.warnings`) without failing.
- Keep ground layers separate. An overlap can have no effect, with no warning.
  Check the boundaries again if you replace a fetched layer.

## Terrain and installations

Use `ground_geometry` for the terrain surface and `context_geometry`
for distant shade. Both use the building frame. Terrain in `buildings`
can break the mesh. See [terrain alignment](analyses/11-terrain-and-context.md).

For [UTCI](analyses/07-thermal-comfort-utci.md) and comfort statistics,
include trees and ground materials. Without them the map can show
little variation. The base request accepts
`ground_geometry` and `terrain_alignment`.

Pass thin, two-sided meshes such as sails and PV panels as
`installations`. Choose one place for them, either the call, the
layers or the request. The SDK refuses duplicates. Installations cast
shade. PV pieces
can add `pv_yield` to solar radiation. Wind drops installations with
a warning and uses flat ground. See [analysis inputs](analyses-at-a-glance.md)
and [design variants](design-variants.md).

## Mix your model with public data

Fetch layers with `infrared-sdk[geodata]`. Record whether heights come from surveys or estimates.
Pass the full building result to `update` or an area run to keep its `.origin`. Combine bare maps only in the same frame.
Use the keys of `.buildings` for IDs. In Python, use `.total_buildings` for the count. `len(area)` fails.

| Python `get_area` result | TypeScript call | Data | Count (Python / TypeScript) |
|---|---|---|---|
| `AreaBuildings` | `buildings.getBuildingsInArea` | `.buildings` (ID to mesh) | `.total_buildings` / `.totalBuildings` |
| `AreaVegetation` | `vegetation.getArea` | `.features` | `.total_trees` / `.totalTrees` |
| `AreaGroundMaterials` | `groundMaterials.getArea` | `.layers` | `.total_features` / `.totalFeatures` |

```python
area = client.buildings.get_area(polygon)
trees = client.vegetation.get_area(polygon).features
layers = client.ground_materials.get_area(polygon).layers
ground = {**layers, "vegetation": my_park}
plan = client.preview_area(polygon, payload=request, buildings=area,
                           vegetation=trees, ground_materials=ground)
```

Check for overlaps and review the price. Use the same inputs for [the run](python/quickstart.md).

On finely triangulated facades, each small facet can need a whole
sensor cell. If the estimate is too low and the run fails with HTTP 422,
lower `max_sensors_per_job` or increase `surface_grid_size`.
