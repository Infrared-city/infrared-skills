# Coordinates: frames, CRS and reprojection

## Contents

- [Frames](#the-frames) · [SDK projection](#the-sdk-projection) · [Position errors](#my-geometry-is-in-the-wrong-place) · [SDK checks](#what-the-sdk-checks)
- [Reprojection](#getting-to-wgs84) · [Preflight](#preflight-before-a-run) · [GeoTIFF](interpretation/grid-conventions.md#export-to-geotiff)

The SDK takes **WGS84 longitude/latitude in degrees, `[lon, lat]`** (GeoJSON, RFC 7946).
Convert projected coordinates first. A latitude outside the valid range fails,
but swapped values inside the range can put the site in the wrong country.

Use this page for real GIS or CAD data (Shapefile, GeoPackage, GeoTIFF, Rhino, IFC). Guide chapter "Coordinates": <https://infrared.city/docs/sdk/sdk.md>.

## The frames

| Frame | Units and origin | What is in it |
|---|---|---|
| WGS84 lon/lat | degrees, `[lon, lat]` | the run `polygon`; `vegetation` and `ground_materials` features |
| Run frame | metres; `(0, 0)` = south-west corner of the polygon's bounding box; x east, y north, z up | `buildings`, `context_geometry`, `ground_geometry` |
| Surface UV | per surface `origin`, `u_axis`, `v_axis` | facade and roof results only |

- `run_area*` moves the run-frame geometry into each tile for you. Keep your vertices in the run frame.
- Own sensor points and interior geometry use their own local frame. See
  [python/surfaces-and-sensors.md](python/surfaces-and-sensors.md) and [python/interior.md](python/interior.md).

### The SDK projection

Use the SDK helpers for all site conversions. Use `polygon_origin(polygon)` in Python or
`polygonOrigin(polygon)` in TypeScript. Both return the south-west
corner of the run polygon’s bounding box as `(lon0, lat0)` in degrees.
See the [Python and TypeScript examples](design-variants.md).

| Direction | Python | TypeScript |
|---|---|---|
| Degrees to metres | `lon_lat_to_local(origin, lon, lat)` | `lonLatToLocal(origin, lon, lat)` |
| Metres to degrees | `local_to_lon_lat(origin, x, y)` | `localToLonLat(origin, x, y)` |

For arrays, use `lon_lat_to_local_points` and `local_to_lon_lat_points`
in Python. See the [Dynamo example](platforms/snippets/revit_dynamo.py).

### The frame rule

Results use the same frame as the meshes you submit.

- If you extend the polygon to the south or west, calculate the local
  coordinates again. The origin moves with the bounds.
- The `AreaBuildings` object from `client.buildings.get_area(...)` keeps its own frame.
  Pass the object itself, not `.buildings`: the SDK then places it correctly, also for a
  smaller run polygon.
- **Check before you measure.** Draw the result over your footprints. A constant offset does
  not show in the numbers.

### Negative coordinates are correct

Buildings south or west of the corner have negative x or y. The public fetch reads a
margin around the polygon to include neighbours that can shade the site. The saved
city keeps them. Trim the input if you only need the target area.

### Height and terrain

`z` is metres up and relative. The SDK uses no vertical datum. Only the agreement between
your terrain and your buildings counts. Public buildings carry a height, not a ground elevation.

See [terrain alignment](analyses/11-terrain-and-context.md#terrain_alignment)
for buildings, trees and installations.

### Surface UV frames (results)

Each facade or roof surface has `origin`, `u_axis` and `v_axis` in metres. The outward normal
is `u_axis x v_axis`. With x east and y north, the compass bearing of a facade is
`degrees(atan2(n[0], n[1])) % 360`. Cell centres, textures and render buffers:
[surface-results-integration.md](surface-results-integration.md).

## "My geometry is in the wrong place"

Nothing below raises an error. Work down the table.

| Symptom | Likely cause |
|---|---|
| Result over water, farmland or another country | Polygon not in WGS84, or `[lat, lon]`. Run the preflight below. |
| Everything mirrored about the diagonal | `[lat, lon]` swap, or `pyproj` without `always_xy=True` |
| Trees or ground materials far from the site | Metre values given where lon/lat is expected |
| Grid and surfaces a constant few metres off the buildings | Polygon corner is not your `(0, 0)`. See the frame rule. |
| Site too bright | Check for missing distant buildings and terrain. Keep buildings with negative local coordinates. |
| Buildings float above or sink into terrain | Check the shared height reference and the alignment mode |
| Overlay squashed toward the south-west | Placed with the polygon bounds, not `result.bounds` |
| Exported GeoTIFF upside down | Check [row order](interpretation/grid-conventions.md#export-to-geotiff). |

## What the SDK checks

`validate_polygon` (in `infrared_sdk.tiling.validation`, raises `PolygonValidationError`)
checks only the shape: a GeoJSON `Polygon`, one ring, closed, at least 4 positions,
`-180 <= lon <= 180`, `-90 <= lat <= 90`, no self-intersection. It turns a clockwise ring
counter-clockwise.

It does **not** check:

- **The CRS.** A UTM easting of 400,000 is refused, but small projected values that fall
  inside the degree range are accepted.
- **Plausibility.** `[0, 0]` is a valid position.
- **The antimeridian.** A ring from 179 to -179 gives wrong tiles.
- **Polar sites.** Check the projection before you use it at high latitudes.

## Getting to WGS84

### A: GeoPandas or shapely, any projected CRS

```python
import geopandas as gpd
import shapely
from shapely.geometry import mapping

gdf = gpd.read_file("aoi.gpkg", layer="study_area").to_crs("EPSG:4326")   # the step people forget
geom = shapely.force_2d(gdf.geometry.iloc[0])
if geom.geom_type == "MultiPolygon":                # the SDK takes one Polygon
    geom = max(geom.geoms, key=lambda p: p.area)
polygon = mapping(geom)                             # [lon, lat], closed ring
```

### B: a bounding box, or C: GeoTIFF bounds

```python
from pyproj import Transformer
from shapely.geometry import box, mapping

def bbox_polygon(west: float, south: float, east: float, north: float, crs: str) -> dict:
    to_wgs = Transformer.from_crs(crs, "EPSG:4326", always_xy=True)   # always_xy keeps (lon, lat)
    w, s = to_wgs.transform(west, south)
    e, n = to_wgs.transform(east, north)
    return mapping(box(w, s, e, n))

polygon = bbox_polygon(500_000, 5_400_000, 500_500, 5_400_500, "EPSG:25832")

# GeoTIFF: with rasterio.open("dsm.tif") as src:
#     polygon = bbox_polygon(*src.bounds, src.crs.to_string())
```

### D: a CAD or BIM model in local metres

Rotate the model to true north. Use a survey point with known WGS84
coordinates as the model origin. To draw a rectangle around the model,
give its minimum and maximum east and north offsets in metres.
The same method works for a square around a click in SketchUp.

```python
from infrared_sdk import local_to_lon_lat, local_to_lon_lat_points, lon_lat_to_local_points, polygon_origin

def site_box(anchor: tuple[float, float], west: float, south: float,
             east: float, north: float) -> dict:
    corners = [(west, south), (east, south), (east, north), (west, north), (west, south)]
    ring = [list(local_to_lon_lat(anchor, x, y)) for x, y in corners]
    return {"type": "Polygon", "coordinates": [ring]}
```

For a model that uses the survey point as its origin, convert the
vertices with the same anchor. Reverse both steps to draw results.

```python
origin = polygon_origin(polygon)
vertices = lon_lat_to_local_points(origin, local_to_lon_lat_points(anchor, model_xyz))
model_xyz = lon_lat_to_local_points(anchor, local_to_lon_lat_points(origin, vertices))
```

## Preflight before a run

Validate the polygon. Plot the outline over a known map. Check the
site location, extent and north direction. Overlay the meshes, trees
and ground materials before you request a price.

For metre buffers or snapping, use a local projected CRS. Convert the
result back to WGS84 before you submit it.

## See also

- [byo-inputs.md](byo-inputs.md): your buildings, trees and ground as SDK inputs.
- [interpretation/grid-conventions.md](interpretation/grid-conventions.md): grid layout and export.
- [analyses/09-facade-terrain.md](analyses/09-facade-terrain.md): facade and roof requests.
