# Infrared area API (FastAPI)

A small HTTP API on the Infrared SDK. Send a site polygon and your own
buildings. Start a run, then read the map as JSON or PNG.
See [app architecture](../../../plugins/infrared/skills/use-infrared/references/architecture-patterns.md).

## Contents

- [Run it](#run-it) · [Request body](#request-body) · [Deploy](#deploy)
- [Read the status](#read-the-status) · [Diagnose a problem](#diagnose-a-problem) · [Adapt the app](#adapt-the-app)
- [Convert GIS data and extrude a footprint](#convert-gis-data-and-extrude-a-footprint)

## Run it

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
export INFRARED_API_KEY=...        # from https://infrared.city; keep it on the server
uvicorn main:app --port 8000
```

Then, in a second shell:

```bash
# Optional estimate. This starts no simulation.
curl -s -X POST localhost:8000/preview -H 'content-type: application/json' -d @sample-site.json

# 2. Start the run. You get the run id at once.
curl -s -X POST localhost:8000/runs -H 'content-type: application/json' -d @sample-site.json
# {"run_id":"9c83e327fd37","status":"running","cached":false}

# 3. Ask for the status until it is "done".
curl -s localhost:8000/runs/9c83e327fd37

# 4. Get the map.
curl -s localhost:8000/runs/9c83e327fd37/result.png -o svf.png
curl -s "localhost:8000/runs/9c83e327fd37/result.json?step=4" -o svf.json   # every 4th cell
```

While the run is in memory, the same inputs return its ID (`"cached": true`).

## Request body

```json
{
  "polygon": {"type": "Polygon", "coordinates": [[[lon, lat], ...]]},
  "analysis": "sky-view-factors",
  "params": {},
  "buildings": {"type": "FeatureCollection", "features": [
    {"type": "Feature", "id": "a", "properties": {"height": 18},
     "geometry": {"type": "Polygon", "coordinates": [[[lon, lat], ...]]}}
  ]},
  "public_buildings": false,
  "allow_large": false
}
```

- `analysis`: `sky-view-factors`, `wind-speed` (`params`: `wind_speed`,
  `wind_direction`) or `direct-sun-hours` (`params`: `month`).
- `buildings`: your footprints in lon/lat, with `height` in metres.
- `public_buildings`: set it to `true` only when you have no model. Install
  the `geodata` extra in [requirements.txt](requirements.txt) for it.
- `allow_large`: this app refuses more than 100 tiles (HTTP 422). Set it to
  `true` to run up to 400 tiles.
- A bad polygon (not one closed ring of `[lon, lat]` points) gets 422.

## Deploy

Any container host works (Railway, Render, Fly.io, Cloud Run, your own VM).

1. Set `INFRARED_API_KEY` as a secret on the host. Never put it in the image or
   in the frontend.
2. Build from the `Dockerfile`. The host sets `PORT`.
3. Use one instance with one worker. Runs and the result cache are in memory.
   For more instances, keep runs and results in a database and object storage.

Railway (it finds the `Dockerfile` itself):

```bash
railway init
railway variable set INFRARED_API_KEY --stdin   # paste the key; it stays out of the shell history
railway up
railway domain
```

Before a public launch, add your own user check and a run limit per user in
front of `POST /runs`, and allow only your frontend origin (CORS).

## Read the status

Use the [sample request and commands](#run-it).

A response with
`cached: true` can refer to a run still in progress. Show `jobs_done`
and `jobs_total` until the status is `done` or `failed`.

Check [grid orientation](../../../plugins/infrared/skills/use-infrared/references/results.md#ground-grids)
when you draw the PNG over the plan. Use `result.json` for values and bounds.

For your own site, send GeoJSON footprints with `properties.height` in
metres. The [geometry helper](https://github.com/Infrared-city/infrared-skills/tree/main/cookbook/apps/python-fastapi/geometry.py)
makes the meshes. If you have no model, the optional public data path
needs the geodata extra. It fetches buildings at run time.

## Diagnose a problem

| Symptom | Likely cause | What helps |
|---|---|---|
| HTTP 422 | Invalid polygon, missing dependency | Read the detail. Check the closed ring and longitude first. |
| HTTP 409 on a result | The run is incomplete | Read the run status and error before requesting the map. |
| HTTP 404 after a restart | Run state was in process memory | Use persistent storage for results that users need later. |
| The first map loads slowly | Full JSON can contain millions of values | Show the PNG first. Use `result.json?step=4` for a sample. |
| A grid average looks low | Missing values entered the calculation | Exclude `null` and mask building footprints. |
| A second submission starts more work | Another retry loop submitted a new run | Let the SDK retry a lost submission. Check [recovery](../../../plugins/infrared/skills/use-infrared/references/sdk-overview.md#save-and-resume) after a crash. |

## Adapt the app

[main.py](https://github.com/Infrared-city/infrared-skills/tree/main/cookbook/apps/python-fastapi/main.py) shares a
client and limits concurrent runs. [store.py](https://github.com/Infrared-city/infrared-skills/tree/main/cookbook/apps/python-fastapi/store.py)
checks and reserves the input hash under one lock. Two clicks can share
one run in the same process. The cache lasts until the run expires or the process stops.

Add request builders in [analyses.py](https://github.com/Infrared-city/infrared-skills/tree/main/cookbook/apps/python-fastapi/analyses.py).
Use the same inputs for any estimate, the run and the cache key.
See [limits](../../../plugins/infrared/skills/use-infrared/references/sdk-overview.md#estimates-and-limits)
before you change its tile cap.

Before you serve several users, add sign-in, a quota and access checks
on each run. For more than one process, share the queue and store.
See [persistence and users](../../../plugins/infrared/skills/use-infrared/references/architecture-patterns.md#users-and-storage) and the cookbook
[deployment steps](https://github.com/Infrared-city/infrared-skills/tree/main/cookbook/apps/python-fastapi/README.md#deploy).

## Convert GIS data and extrude a footprint

Use these examples for files with a known CRS. Check all parts of a multipart site.
The first example selects the largest part by area in degrees. Use a projected CRS to compare physical areas.
Use `geometry.py` for holes or multiple footprints. For the last example, supply one footprint in WGS84.

```python
# Optional GIS sources. Install geopandas, shapely and pyproj.
import geopandas as gpd
import shapely
from shapely.geometry import mapping
gdf = gpd.read_file("aoi.gpkg", layer="study_area").to_crs("EPSG:4326")   # the step people forget
geom = shapely.force_2d(gdf.geometry.iloc[0])
if geom.geom_type == "MultiPolygon":                # the SDK takes one Polygon
    geom = max(geom.geoms, key=lambda p: p.area)
polygon = mapping(geom)                             # [lon, lat], closed ring
from pyproj import Transformer
from shapely.geometry import box, mapping
def bbox_polygon(west: float, south: float, east: float, north: float, crs: str) -> dict:
    to_wgs = Transformer.from_crs(crs, "EPSG:4326", always_xy=True)   # always_xy keeps (lon, lat)
    w, s = to_wgs.transform(west, south)
    e, n = to_wgs.transform(east, north)
    return mapping(box(w, s, e, n))
polygon = bbox_polygon(500_000, 5_400_000, 500_500, 5_400_500, "EPSG:25832")
# Extrude one closed ring. Use Shapely 2.1 or later.
from infrared_sdk import lon_lat_to_local, polygon_origin
import shapely
from shapely.geometry import Polygon
from shapely.geometry.polygon import orient
origin = polygon_origin(polygon)
def extrude(footprint: dict, height: float, base_z: float = 0.0) -> dict:
    """Closed solid from a GeoJSON Polygon (lon/lat) and a height in metres."""
    if footprint["type"] != "Polygon" or len(footprint["coordinates"]) != 1:
        raise ValueError("Use a single polygon without holes")
    points = footprint["coordinates"][0]
    if len(points) < 4 or points[0] != points[-1] or height <= 0:
        raise ValueError("Check the closed ring and height")
    ring = [lon_lat_to_local(origin, *point[:2]) for point in points[:-1]]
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
buildings = {"block-a": extrude(footprint, 24.0)}
```
