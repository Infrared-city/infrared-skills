# Code reference

## Contents

- [Coordinates and geometry](#coordinates-and-geometry) · [Public layers](#public-layers) · [Design variants](#design-variants)
- [Weather and time](#weather-and-time) · [Wind](#wind) · [Sun and solar](#sun-and-solar)
- [Surfaces terrain and sensors](#surfaces-terrain-and-sensors) · [View out](#view-out) · [Heat](#heat)
- [Interior rooms](#interior-rooms) · [Jobs and recovery](#jobs-and-recovery) · [Webhooks](#webhooks)
- [Results and export](#results-and-export) · [Saved city](#saved-city)
- [Sharing](#sharing) · [Runtime and workers](#runtime-and-workers)

## Coordinates and geometry
```python
# Start with Client and Site inputs from the quick start and the imports and origin below.
# Use Public layers for area, trees, ground and layers. Design variants gives alternatives.
# Use Weather and time for rows, year_rows, place and periods. A run spends tokens.
# Supply anchor (lon, lat), model_xyz (metres), mesh and footprint from your model.
# For GeoJSON features, supply a FeatureCollection to the cookbook helper below.
import numpy as np
from infrared_sdk import local_to_lon_lat, local_to_lon_lat_points, polygon_origin
from infrared_sdk import lon_lat_to_local, lon_lat_to_local_points
from pyproj import Transformer
from shapely import Polygon, box, constrained_delaunay_triangles  # Shapely >= 2.1
from shapely.geometry import mapping
from shapely.geometry.polygon import orient
def bbox_polygon(west, south, east, north, crs):
    to_wgs = Transformer.from_crs(crs, "EPSG:4326", always_xy=True)
    return mapping(box(*to_wgs.transform_bounds(west, south, east, north)))
def site_box(anchor, west, south, east, north):
    corners = [(west, south), (east, south), (east, north), (west, north), (west, south)]
    return {"type": "Polygon", "coordinates": [[list(local_to_lon_lat(anchor, *p)) for p in corners]]}
origin = polygon_origin(polygon)
vertices = lon_lat_to_local_points(origin, local_to_lon_lat_points(anchor, model_xyz))  # model -> site
model_xyz = lon_lat_to_local_points(anchor, local_to_lon_lat_points(origin, vertices))  # site -> model
def extrude(footprint, height, base_z=0.0):
    """One closed GeoJSON Polygon without holes. Heights in metres."""
    if footprint["type"] != "Polygon" or len(footprint["coordinates"]) != 1:
        raise ValueError("Supply one polygon without holes")
    points = footprint["coordinates"][0]
    if len(points) < 4 or points[0] != points[-1] or height <= 0:
        raise ValueError("Check ring closure and height")
    poly = orient(Polygon([lon_lat_to_local(origin, *p[:2]) for p in points[:-1]]))
    ring = list(poly.exterior.coords)[:-1]
    n = len(ring)
    slot = {p: i for i, p in enumerate(ring)}
    if not poly.is_valid or len(slot) != n:
        raise ValueError("Check crossings and repeated points")
    coords = [c for z in (base_z, base_z + height) for x, y in ring for c in (x, y, z)]
    idx = []
    for tri in constrained_delaunay_triangles(poly).geoms:  # Keep concave edges
        a, b, c = [slot[p] for p in list(orient(tri).exterior.coords)[:3]]
        idx += [a, c, b, n + a, n + b, n + c]
    for i in range(n):
        j = (i + 1) % n
        idx += [i, j, n + j, i, n + j, n + i]
    return {"coordinates": coords, "indices": idx}
# mesh = extrude(footprint, 24)
# For a FeatureCollection use extrude_footprints(features, polygon) in cookbook/apps/python-fastapi/geometry.py.
from infrared_sdk.geometry import clean_mesh
cleaned = clean_mesh(np.round(mesh["coordinates"], 2).ravel().tolist(), mesh["indices"])
mesh = {"coordinates": cleaned.coordinates.tolist(), "indices": cleaned.indices.tolist()}
print(cleaned.report)
```
## Public layers
```python
area = client.buildings.get_area(polygon)  # Keep the origin
trees = client.vegetation.get_area(polygon).features
ground = client.ground_materials.get_area(polygon).layers
layers = dict(buildings=area, vegetation=trees, ground_materials=ground)
# ground = {**ground, "vegetation": my_park}  # Replace the whole vegetation layer.
```
## Design variants
```python
def ll(x: float, y: float) -> list[float]:
    return list(local_to_lon_lat(origin, x, y))
block = {**buildings["tower"], "material": {"version": 1, "preset": "brick"},
         "roof-material": {"version": 1, "preset": "green-roof-extensive"}}
variant_buildings = {"tower": block}
trees = {"tree": {"type": "Feature", "geometry": {"type": "Point", "coordinates": ll(80, 90)},
                  "properties": {"genus": "Platanus", "height": 10, "crownDiameter": 8}}}
ring = [ll(70, 80), ll(90, 80), ll(90, 100), ll(70, 100), ll(70, 80)]
ground = {"vegetation": {"type": "FeatureCollection", "features": [{
    "type": "Feature", "geometry": {"type": "Polygon", "coordinates": [ring]},
    "properties": {"irrigated": True}}]}}
x, y = lon_lat_to_local(origin, *ring[0])
installations = {"sail": {
    "coordinates": [x, y, 4, x + 6, y, 4, x + 6, y + 5, 4, x, y + 5, 4],
    "indices": [0, 1, 2, 0, 2, 3, 0, 2, 1, 0, 3, 2],
    "material": {"version": 1, "preset": "shade-sail-light", "transmittance": 0.2}}}
```
## Weather and time
```python
from infrared_sdk import parse_epw
from infrared_sdk.models import Location, TimePeriod
def period(m, d, h, end_m, end_d, end_h):
    return TimePeriod(start_month=m, start_day=d, start_hour=h, end_month=end_m, end_day=end_d, end_hour=end_h)
summer_day = period(7, 15, 12, 7, 15, 16)
summer = period(6, 1, 8, 8, 31, 18)
winter = period(12, 1, 8, 2, 28, 18)
year = period(1, 1, 0, 12, 31, 23)
stations = client.weather.get_weather_file_from_location(lat=lat, lon=lon)
print(stations[0]["fileName"])
rows = client.weather.filter_weather_data(identifier=stations[0]["uuid"], time_period=summer_day)
print(len(rows), "hours")      # 5 hours: 12, 13, 14, 15, 16
from datetime import date, timedelta
year_rows = client.weather.filter_weather_data(identifier=stations[0]["uuid"], time_period=year)
temps = [row.dryBulbTemperature for row in year_rows]
daily = np.reshape(temps, (-1, 24)).mean(axis=1)
first = date(2024 if len(temps) == 8784 else 2023, 1, 1)
day = first + timedelta(days=int(daily.argmax()))
hot = period(day.month, day.day, 0, day.month, day.day, 23)
hot_rows = client.weather.filter_weather_data(identifier=stations[0]["uuid"], time_period=hot)
place = Location(latitude=lat, longitude=lon)
# Or use weather_data=parse_epw("site.epw")
```
## Wind
```python
from infrared_sdk.analyses.types import PwcCriteria, PwcModelRequest, WindModelRequest
from infrared_sdk.models import extract_weather_fields
wind = WindModelRequest(analysis_type="wind-speed", wind_speed=4.5, wind_direction=270)  # From the west
pwc = PwcModelRequest(analysis_type="pedestrian-wind-comfort", criteria=PwcCriteria.lawson_lddc,
                      **extract_weather_fields(year_rows, ["windSpeed", "windDirection"]))
result = client.run_area_and_wait(pwc, polygon, buildings=area, vegetation=trees)
classes, labels, safety = result.physical_grid(), result.legend, result.safety
import matplotlib.pyplot as plt
from matplotlib.colors import BoundaryNorm
if labels:
    cmap = plt.get_cmap("viridis", len(labels))
    norm = BoundaryNorm(np.arange(len(labels) + 1) - 0.5, cmap.N)
    plt.imshow(classes, origin="lower", interpolation="nearest", cmap=cmap, norm=norm)
    plt.colorbar(ticks=range(len(labels))).ax.set_yticklabels(labels)
if safety is not None:
    ratio = safety.ratio                 # exceedance / limit; 1 = at the limit; NaN = no value
    codes = safety.class_codes           # index into safety.classes; 0 = pass; 255 = no value
    failing = (codes > 0) & (codes < 255)
    pct = safety.exceedance              # [speeds, rows, cols], % of hours per year
    names = safety.labels                # object array of class names, None = no value
    safety.to_geotiff("pwc_safety.tif")
```
## Sun and solar
```python
from infrared_sdk import SolarModelRequest, SolarRadiationModelBaseRequest, SolarRadiationModelRequest
sun = SolarModelRequest(analysis_type="direct-sun-hours", latitude=lat, longitude=lon,
                        time_period=summer_day)
daylight = SolarModelRequest(analysis_type="daylight-availability", latitude=lat, longitude=lon, time_period=summer, accuracy="standard")
solar = SolarRadiationModelRequest.from_weatherfile_payload(
    payload=SolarRadiationModelBaseRequest(analysis_type="solar-radiation"),
    location=place, time_period=year, weather_data=year_rows)
def panel(x0, y0, x1, y1, z, efficiency):
    return {"coordinates": [x0, y0, z, x1, y0, z, x1, y1, z, x0, y1, z],
            "indices": [0, 1, 2, 0, 2, 3],  # One PV face. The model samples both sides.
            "material": {"version": 1, "preset": "pv", "pv-efficiency": efficiency}}
installations = {"roof-pv": panel(102, 102, 118, 118, 30.5, 0.20),
                 "canopy-pv": panel(40, 12, 60, 24, 4.0, 0.18)}
result = client.run_area_and_wait(solar, polygon, buildings=buildings, installations=installations)
print(result.warnings)
energy = result.physical_grid()  # kWh/m² over the year
pv = result.pv_yield
if pv is None or pv.get("entries-omitted") or set(pv["entries"]) != set(installations):
    raise ValueError("Incomplete panel yield")
for entry_id, entry in pv["entries"].items():
    print(entry_id, entry["front"]["yield-kwh"], "kWh DC for a one-sided panel")
```
## Surfaces terrain and sensors
```python
from infrared_sdk import SvfModelRequest
request = SvfModelRequest(analysis_type="sky-view-factors", analysis_surfaces="all",  # or "facades", "roofs"
                          surface_grid_size=3.0)  # metres, minimum 0.25
result = client.run_area_and_wait(request, polygon, buildings=buildings)
cols = result.columns                       # every surface of the run, by row
values = cols.physical_values()             # real values, NaN = no value
print(len(cols.ids), "surfaces,", values.shape[0], "cells")
print("min/max legend:", result.min_legend, result.max_legend)
for building_id, agg in result.aggregates["buildings"].items():
    print(building_id, round(agg.mean, 1), round(agg.peak, 1))
buffers = cols.render_buffers()
print(buffers.values.dtype, buffers.values.shape, buffers.value_min, buffers.value_max)
request = SvfModelRequest(analysis_type="sky-view-factors", geometries=buildings,
    sensor_points=[[110, 90, 1.5], [110, 130, 15.0]],
    sensor_normals=[[0, -1, 0], [0, 1, 0]])  # Optional. Give one normal per point.
out = client.analyses.run_and_wait(request)
print(out["output"])                               # one value per point, same order
from matplotlib.tri import LinearTriInterpolator, Triangulation
def terrain_mesh_from_grid(elevation, step=10.0):
    """Heights in metres. Row 0 is south. Column 0 is west."""
    z = np.asarray(elevation, dtype=float)
    nx = z.shape[1]
    y, x = np.indices(z.shape) * step
    a = np.arange(z.size).reshape(z.shape)[:-1, :-1].ravel()
    tris = np.column_stack((a, a + 1, a + nx + 1, a, a + nx + 1, a + nx))
    return {"coordinates": np.stack((x, y, z), axis=-1).ravel().tolist(), "indices": tris.ravel().tolist()}
def drape_z(terrain, grid_shape, first_xy, pitch=1.0):
    """Supply the centre of cell (0, 0) in site metres."""
    x, y, z = np.asarray(terrain["coordinates"]).reshape(-1, 3).T
    triangles = np.asarray(terrain["indices"]).reshape(-1, 3)
    gy, gx = np.indices(grid_shape) * pitch
    sample = LinearTriInterpolator(Triangulation(x, y, triangles), z)
    return sample(gx + first_xy[0], gy + first_xy[1]).filled(np.nan)
terrain = terrain_mesh_from_grid(np.tile(np.arange(41) * 0.5, (41, 1)))
request = SvfModelRequest(analysis_type="sky-view-factors", ground_geometry={"terrain": terrain},
                          terrain_alignment="auto-align")
grid = client.run_area_and_wait(request, polygon, buildings=buildings).physical_grid()
```
## View out
```python
from infrared_sdk import ViewOutModelRequest
# Supply park as a GeoJSON Polygon Feature.
inputs = dict(buildings=buildings, vegetation=trees,
              layers={"areas": {"type": "FeatureCollection", "features": [park]}})
view = ViewOutModelRequest(analysis_type="view-out", outputs=["composition", "areas"])
view_result = client.run_area_and_wait(view, polygon, **inputs)
print(view_result.warnings, list(view_result.named_columns))
```
## Heat
```python
from infrared_sdk.analyses.types import TcsModelBaseRequest, TcsModelRequest, TcsSubtype
from infrared_sdk.analyses.types import UtciModelBaseRequest, UtciModelRequest
weather = dict(location=place, time_period=summer_day, weather_data=rows)
utci = UtciModelRequest.from_weatherfile_payload(
    payload=UtciModelBaseRequest(analysis_type="thermal-comfort-index", physics="advanced"), **weather)
tcs = TcsModelRequest.from_weatherfile_payload(
    payload=TcsModelBaseRequest(analysis_type="thermal-comfort-statistics", physics="advanced",
                                subtype=TcsSubtype.heat_stress), **weather)  # or thermal_comfort, cold_stress
result = client.run_area_and_wait(utci, polygon, **layers)
# Use installations from Design variants or Sun and solar.
from infrared_sdk import WallSurfaceTemperatureBaseRequest, WallSurfaceTemperatureRequest
wall = WallSurfaceTemperatureRequest.from_weatherfile_payload(
    WallSurfaceTemperatureBaseRequest(analysis_type="wall-surface-temperature"), place, summer_day, rows)
result = client.run_area_and_wait(wall, polygon, buildings=buildings, vegetation=trees,
                                  ground_materials=ground, installations=installations)
walls = result.wall_surface_temperature
hottest = walls.top_buildings("max-c", 10)
# Use view_result from View out. Use the same building IDs and geometry in both runs.
if view_result.columns is None:
    raise ValueError("Use the facade columns from the view-out area run")
temperatures = walls.on_facade(view_result.columns, metric="max-c")
```
## Interior rooms
```python
from infrared_sdk import interior_entities, to_interior_entity, PartsRunError
from infrared_sdk.analyses.types import DaylightFactorModelRequest
def quad(*points):
    return {"coordinates": [c for p in points for c in p], "indices": [0, 1, 2, 0, 2, 3]}
W, D, H = 6.0, 6.0, 3.0  # metres
base = [(0, 0, 0), (W, 0, 0), (W, D, 0), (0, D, 0)]
top = [(x, y, H) for x, y, _ in base]
barriers = interior_entities({"floor": quad(*base), "ceiling": quad(*top)}, category="floor")
for i in range(4):
    j = (i + 1) % 4
    barriers[f"wall-{i}"] = to_interior_entity(quad(base[i], base[j], top[j], top[i]), category="wall")
windows = {"window-s": to_interior_entity(
    quad((2, 0.01, 0.9), (4, 0.01, 0.9), (4, 0.01, 2.9), (2, 0.01, 2.9)),
    category="window", glazing_transmittance=0.7)}
sensors = [[x, y, 0.8] for x in np.arange(0.25, W, 0.5) for y in np.arange(0.25, D, 0.5)]
neighbour_meshes = {}  # Add nearby meshes by ID in the room frame for shade.
request = DaylightFactorModelRequest(analysis_type="daylight-factor", barriers=barriers, openings=windows,
    context_geometry=interior_entities(neighbour_meshes), sensor_points=sensors, window_area=4.0)  # glass m²
try:
    result = client.analyses.run_and_wait(request)
except PartsRunError as exc:
    result = client.analyses.run_and_wait(request, retry_from=exc.schedule)
print(result.positions(), result.columns.values, result.columns.room)
# Optional plan: client.analyses.preview_parts(request)
from infrared_sdk import EnergyBalanceModelRequest, HeatWave, read_gbxml
# For matching rooms: analytical_model=read_gbxml("office.xml", building="office")
eb = EnergyBalanceModelRequest.from_weather(year_rows, latitude=lat, longitude=lon,
    zoning={"mode": "storeys"}, heat_wave=HeatWave())
result = client.run_area_and_wait(eb, polygon, buildings=buildings)
wave = result.heat_wave
if wave is not None:
    for zone, peak in zip(wave.zone_ids, wave.peak_air_temperature):
        print(zone, peak, "°C")
```
## Jobs and recovery
```python
# Supply db, run_key and a ground request, for example Sky view from the quick start.
import json
import time
from infrared_sdk import AreaSchedule
schedule = client.run_area(request, polygon, buildings=buildings,
                           on_accepted=lambda job_id, tile: db.add_job(run_key, job_id, tile))
db.save_schedule(run_key, json.dumps(schedule.to_dict()))   # plain JSON
schedule = AreaSchedule.from_dict(json.loads(db.load_schedule(run_key)))
known: dict = {}
state = client.check_area_state(schedule, known=known)
while not state.is_complete:
    time.sleep(5)
    state = client.check_area_state(schedule, known=known)
if schedule.uncertain_submissions:
    raise RuntimeError("Check job history before retry")
if state.failed or schedule.failed_submissions:
    schedule = client.run_area(request, polygon, buildings=buildings, retry_from=schedule, known=known)
    db.save_schedule(run_key, json.dumps(schedule.to_dict()))  # Poll the new schedule again.
else:
    merged = client.merge_area_jobs(schedule)
# Alternative for a separate run. Read exc.failed_tiles for AreaRunError,
# exc.area_state for AreaTimeoutError and exc.job_id and exc.error_message for JobFailedError.
# result = client.run_area_and_wait(request, polygon, buildings=buildings, retries=0, area_timeout=900,
#                                   on_progress=lambda s: print(s.succeeded, s.total))
```
## Webhooks
```python
# Supply the FastAPI app, events queue, signing secret, receiver URL and area request.
import json
from infrared_sdk import WEBHOOK_EVENT_SUCCEEDED, WEBHOOK_EVENT_FAILED
HOOK = "https://your-app.example/hooks/infrared"
client.webhooks.register(HOOK, "production")                # one time; "development" for tests
schedule = client.run_area(request, polygon, buildings=buildings, webhook_url=HOOK,
                           webhook_events=[WEBHOOK_EVENT_SUCCEEDED, WEBHOOK_EVENT_FAILED])
from fastapi import Request, HTTPException
@app.post("/hooks/infrared")
async def infrared_hook(request: Request) -> dict:
    body = await request.body()                             # raw bytes, before any JSON parse
    # Standard Webhooks v1. WEBHOOK_SECRET is the "whsec_..." signing secret; keep it on the server.
    if not client.webhooks.verify_signature(body, dict(request.headers), WEBHOOK_SECRET):
        raise HTTPException(400, "bad signature")
    events.put(json.loads(body))                            # answer fast; work in the background
    return {"ok": True}
```
## Results and export
```python
# Supply ground results result, baseline and variant, masks inside, footprints_a and footprints_b,
# and a roof solar_result. Overlay the maps and footprints first. Check alignment.
from infrared_sdk import registry_fixed_range, shared_legend_range
wind_limits = registry_fixed_range("wind-speed")
limits = shared_legend_range([baseline, variant])
result.to_geotiff("result.tif")
from pathlib import Path
png = client.weather.gen_grid_image(grid=result.to_list()[::-1], analysis_type=result.analysis_type)
Path("result.png").write_bytes(png)
# For a custom north-up raster, install rasterio and reverse rows once.
import rasterio
from rasterio.transform import from_bounds
grid = result.physical_grid(dtype=np.float32)
height, width = grid.shape
with rasterio.open("custom.tif", "w", driver="GTiff", height=height, width=width, count=1,
                   dtype="float32", crs="EPSG:4326", nodata=np.nan,
                   transform=from_bounds(*result.bounds, width, height)) as dst:
    dst.write(np.flipud(grid), 1)
a, b = baseline.physical_grid(), variant.physical_grid()
if a.shape != b.shape or not np.array_equal(baseline.bounds, variant.bounds):
    raise ValueError("Check grid alignment")
if any(mask.shape != a.shape or mask.dtype != bool for mask in (inside, footprints_a, footprints_b)):
    raise ValueError("Check the study and footprint masks")
valid = inside & ~footprints_a & ~footprints_b & np.isfinite(a) & np.isfinite(b)
if not valid.any():
    raise ValueError("No common ground cells")
delta = np.where(valid, b - a, np.nan)
mean_change_k = delta[valid].mean()
cols = solar_result.columns
use = np.isfinite(cols.mean) & np.isfinite(cols.area) & (cols.area > 0)
if not use.any():
    raise ValueError("No valid roof area")
mean_kwh_m2 = np.average(cols.mean[use], weights=cols.area[use])
```
## Saved city
```python
# Use utci from Heat and sun from Sun and solar. Supply h, the height of model z = 0 above sea level in metres.
project = client.project(site="city", project="block")
build = dict(city=polygon, buildings=buildings, trees=trees, ground=ground,
             height={"h0_orthometric_m": h}, payloads=[utci, sun])
saved = project.update(**build)
print(saved.variant, saved.gaps, saved.warnings)
project.add_area("block", polygon)
point = local_to_lon_lat(polygon_origin(polygon), 80, 90)
park = [{"op": "add", "layer": "trees", "points": [list(point)], "height_m": 10, "crown_m": 6}]
change = dict(variant="park", base="live", area="block", edits=park)
update = project.update(**change)
print(update.added, update.gaps, update.warnings)
if not update.gaps:
    table = project.compare("block", ["thermal-comfort-index", "direct-sun-hours"])
    for row in table["rows"]:
        print(row["variant"], row["same_basis"], row["reasons"])
# Optional estimate: project.price(**change, exact=True)
# project.protect("park")  # Optional
# Alternative import from Jobs and recovery with a new variant name and the original inputs:
# results = [{"payload": request, "result": merged, "schedule": schedule}]
# project.take_over(results=results, city=polygon, buildings=buildings, variant=name, base="live")
```
## Sharing
```python
# Supply report_password from server storage.
report = client.storage.report_from_template(
    "city-block", "twin-viewer", projects=["city/block"],
    page={"title": "City block", "subtitle": "Solar radiation"},
    access="private", password=report_password)
link = client.storage.share("city", "block", kind="long", ttl_seconds=7 * 86400, label="review")
url = link["url"]
```
## Runtime and workers
```python
# Reuse a client in each worker. Close it when the worker stops.
import hashlib
import json
def input_hash(inputs: dict) -> str:
    data = json.dumps(inputs, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(data.encode("utf-8")).hexdigest()
client.close()
```
