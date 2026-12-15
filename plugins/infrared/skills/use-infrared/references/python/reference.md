# Code reference

## Contents

- [Coordinates and geometry](#coordinates-and-geometry) · [Public layers](#public-layers) · [Design variants](#design-variants)
- [Weather and time](#weather-and-time) · [Wind](#wind) · [Sun and solar](#sun-and-solar)
- [Surfaces terrain and sensors](#surfaces-terrain-and-sensors) · [View out](#view-out) · [Heat](#heat)
- [Interior rooms](#interior-rooms) · [Jobs and recovery](#jobs-and-recovery) · [Webhooks](#webhooks)
- [Results and export](#results-and-export) · [Saved city](#saved-city) · [Protect a variant](#protect-a-variant)
- [Sharing](#sharing) · [Runtime and workers](#runtime-and-workers)

## Coordinates and geometry
```python
# Independent examples. Start with Client and Site inputs from the quick start.
# Supply your own files, layers and app objects where indicated.
import numpy as np
from infrared_sdk.analyses.types import AnalysesName
from infrared_sdk import local_to_lon_lat, local_to_lon_lat_points, lon_lat_to_local_points, polygon_origin
def site_box(anchor: tuple[float, float], west: float, south: float,
             east: float, north: float) -> dict:
    corners = [(west, south), (east, south), (east, north), (west, north), (west, south)]
    ring = [list(local_to_lon_lat(anchor, x, y)) for x, y in corners]
    return {"type": "Polygon", "coordinates": [ring]}
origin = polygon_origin(polygon)
vertices = lon_lat_to_local_points(origin, local_to_lon_lat_points(anchor, model_xyz))
model_xyz = lon_lat_to_local_points(anchor, local_to_lon_lat_points(origin, vertices))
# In cookbook/apps/python-fastapi, use a GeoJSON FeatureCollection:
from geometry import extrude_footprints
buildings = extrude_footprints(features, polygon)
import numpy as np
from infrared_sdk.geometry import clean_mesh
rounded = np.round(np.asarray(mesh["coordinates"], dtype=float), 2)
cleaned = clean_mesh(rounded.ravel().tolist(), mesh["indices"])   # welds, drops bad triangles, orients outward
mesh = {"coordinates": cleaned.coordinates.tolist(),
        "indices": cleaned.indices.tolist()}
print(cleaned.report)
```
## Public layers
```python
area = client.buildings.get_area(polygon)  # Keep the origin
trees = client.vegetation.get_area(polygon).features
ground = client.ground_materials.get_area(polygon).layers
layers = dict(buildings=area, vegetation=trees, ground_materials=ground)
# To replace the entire vegetation ground layer:
# ground = {**ground, "vegetation": my_park}
```
## Design variants
```python
from infrared_sdk import local_to_lon_lat, lon_lat_to_local, polygon_origin
origin = polygon_origin(polygon)
def ll(x: float, y: float) -> list[float]:
    return list(local_to_lon_lat(origin, x, y))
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
x, y = lon_lat_to_local(origin, *ring[0])
installations = {"sail": {
    "coordinates": [x, y, 4, x + 6, y, 4, x + 6, y + 5, 4, x, y + 5, 4],
    "indices": [0, 1, 2, 0, 2, 3, 0, 2, 1, 0, 3, 2],
    "material": {"version": 1, "preset": "shade-sail-light", "transmittance": 0.2},
}}
```
## Weather and time
```python
from infrared_sdk import InfraredClient, parse_epw
from infrared_sdk.models import Location, TimePeriod
summer_day = TimePeriod(start_month=7, start_day=15, start_hour=12,
                        end_month=7, end_day=15, end_hour=16)
summer = TimePeriod(start_month=6, start_day=1, start_hour=8,
                    end_month=8, end_day=31, end_hour=18)
winter = TimePeriod(start_month=12, start_day=1, start_hour=8,
                    end_month=2, end_day=28, end_hour=18)
year = TimePeriod(start_month=1, start_day=1, start_hour=0,
                  end_month=12, end_day=31, end_hour=23)
stations = client.weather.get_weather_file_from_location(lat=lat, lon=lon)
print(stations[0]["fileName"])
rows = client.weather.filter_weather_data(
    identifier=stations[0]["uuid"], time_period=summer_day)
print(len(rows), "hours")      # 5 hours: 12, 13, 14, 15, 16
from datetime import date, timedelta
from statistics import mean
year_rows = client.weather.filter_weather_data(identifier=stations[0]["uuid"], time_period=year)
temps = [row.dryBulbTemperature for row in year_rows]
daily = [mean(temps[i:i + 24]) for i in range(0, len(temps), 24)]
first = date(2024 if len(temps) == 8784 else 2023, 1, 1)
day = first + timedelta(days=daily.index(max(daily)))
hot = TimePeriod(start_month=day.month, start_day=day.day, start_hour=0,
                 end_month=day.month, end_day=day.day, end_hour=23)
hot_rows = client.weather.filter_weather_data(identifier=stations[0]["uuid"], time_period=hot)
place = Location(latitude=lat, longitude=lon)
# Or use weather_data=parse_epw("site.epw")
```
## Wind
```python
from infrared_sdk.analyses.types import PwcCriteria, PwcModelRequest, WindModelRequest
from infrared_sdk.models import extract_weather_fields
wind = WindModelRequest(analysis_type=AnalysesName.wind_speed,
                        wind_speed=4.5, wind_direction=270)      # wind FROM the west
pwc = PwcModelRequest(
    analysis_type=AnalysesName.pedestrian_wind_comfort,
    criteria=PwcCriteria.lawson_lddc,
    **extract_weather_fields(year_rows, ["windSpeed", "windDirection"]))
result = client.run_area_and_wait(pwc, polygon, buildings=area, vegetation=trees)
classes, labels, safety = result.physical_grid(), result.legend, result.safety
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
                        time_period=summer_day, accuracy="standard")
daylight = SolarModelRequest(analysis_type="daylight-availability", latitude=lat,
                             longitude=lon, time_period=summer)
solar = SolarRadiationModelRequest.from_weatherfile_payload(
    payload=SolarRadiationModelBaseRequest(analysis_type="solar-radiation"),
    location=place, time_period=year, weather_data=year_rows)
def panel(x0: float, y0: float, x1: float, y1: float,
          z: float, efficiency: float) -> dict:
    return {"coordinates": [x0, y0, z, x1, y0, z, x1, y1, z, x0, y1, z],
            "indices": [0, 1, 2, 0, 2, 3, 0, 2, 1, 0, 3, 2],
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
request = SvfModelRequest(
    analysis_type=AnalysesName.sky_view_factors,
    analysis_surfaces="all",        # "facades", "roofs" or "all"
    surface_grid_size=3.0)          # metres, minimum 0.25
result = client.run_area_and_wait(request, polygon, buildings=buildings)
cols = result.columns                       # every surface of the run, by row
values = cols.physical_values()             # real values, NaN = no value
print(len(cols.ids), "surfaces,", values.shape[0], "cells")
print("min/max legend:", result.min_legend, result.max_legend)
for building_id, agg in result.aggregates["buildings"].items():
    print(building_id, round(agg.mean, 1), round(agg.peak, 1))
buffers = cols.render_buffers()
print(buffers.values.dtype, buffers.values.shape, buffers.value_min, buffers.value_max)
request = SvfModelRequest(
    analysis_type=AnalysesName.sky_view_factors,
    geometries=buildings,                          # your meshes, in metres
    sensor_points=[[110, 90, 1.5], [110, 130, 15.0]],
    sensor_normals=[[0, -1, 0], [0, 1, 0]],        # optional: one normal per point
)
out = client.analyses.run_and_wait(request)
print(out["output"])                               # one value per point, same order
# Supply the terrain mesh. See cookbook/scripts/README.md for the grid conversion.
request = SvfModelRequest(
    analysis_type=AnalysesName.sky_view_factors,
    ground_geometry={"terrain": terrain},
    terrain_alignment="auto-align",   # seats buildings on the terrain
)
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
import numpy as np
from infrared_sdk.analyses.types import TcsModelBaseRequest, TcsModelRequest, TcsSubtype
from infrared_sdk.analyses.types import UtciModelBaseRequest, UtciModelRequest
place = Location(latitude=lat, longitude=lon)
utci = UtciModelRequest.from_weatherfile_payload(
    payload=UtciModelBaseRequest(analysis_type=AnalysesName.thermal_comfort_index,
                                 physics="advanced"),
    location=place, time_period=summer_day, weather_data=rows)
tcs = TcsModelRequest.from_weatherfile_payload(
    payload=TcsModelBaseRequest(
        analysis_type=AnalysesName.thermal_comfort_statistics,
        subtype=TcsSubtype.heat_stress,              # or thermal_comfort, cold_stress
        physics="advanced"),
    location=place, time_period=summer_day, weather_data=rows)
result = client.run_area_and_wait(utci, polygon, **layers)
from infrared_sdk import WallSurfaceTemperatureBaseRequest, WallSurfaceTemperatureRequest
wall = WallSurfaceTemperatureRequest.from_weatherfile_payload(
    WallSurfaceTemperatureBaseRequest(analysis_type="wall-surface-temperature"), place, summer_day, rows)
result = client.run_area_and_wait(wall, polygon, buildings=buildings, vegetation=trees,
                                  ground_materials=ground, installations=installations)
walls = result.wall_surface_temperature
hottest = walls.top_buildings("max-c", 10)
# Use the same building IDs and geometry in both runs.
if view_result.columns is None:
    raise ValueError("Use the facade columns from the view-out area run")
temperatures = walls.on_facade(view_result.columns, metric="max-c")
```
## Interior rooms
```python
from infrared_sdk import to_interior_entity, PartsRunError
from infrared_sdk.analyses.types import DaylightFactorModelRequest
def quad(p0, p1, p2, p3):
    """One flat rectangle as a mesh. Corners in order around the rectangle."""
    return {"coordinates": [c for p in (p0, p1, p2, p3) for c in p],
            "indices": [0, 1, 2, 0, 2, 3]}
W, D, H = 6.0, 6.0, 3.0       # a 6 m x 6 m room, 3 m high. Metres, nothing converts them.
barriers = {
    "floor":   to_interior_entity(quad((0, 0, 0), (W, 0, 0), (W, D, 0), (0, D, 0)), category="floor"),
    "ceiling": to_interior_entity(quad((0, 0, H), (W, 0, H), (W, D, H), (0, D, H)), category="floor"),
    "wall-s":  to_interior_entity(quad((0, 0, 0), (W, 0, 0), (W, 0, H), (0, 0, H)), category="wall"),
    "wall-n":  to_interior_entity(quad((0, D, 0), (W, D, 0), (W, D, H), (0, D, H)), category="wall"),
    "wall-w":  to_interior_entity(quad((0, 0, 0), (0, D, 0), (0, D, H), (0, 0, H)), category="wall"),
    "wall-e":  to_interior_entity(quad((W, 0, 0), (W, D, 0), (W, D, H), (W, 0, H)), category="wall"),
}
windows = {"window-s": to_interior_entity(
    quad((2, 0.01, 0.9), (4, 0.01, 0.9), (4, 0.01, 2.9), (2, 0.01, 2.9)),
    category="window", glazing_transmittance=0.7)}
pitch = 0.5
sensors = [[x * pitch + pitch / 2, y * pitch + pitch / 2, 0.8]
           for x in range(int(W / pitch)) for y in range(int(D / pitch))]
request = DaylightFactorModelRequest(
    analysis_type=AnalysesName.daylight_factor,
    barriers=barriers, openings=windows, sensor_points=sensors,
    window_area=4.0,          # the real glass area in m2; it feeds the reflected-light term
)
try:
    result = client.analyses.run_and_wait(request)
except PartsRunError as exc:
    result = client.analyses.run_and_wait(request, retry_from=exc.schedule)
print(result.positions(), result.columns.values, result.columns.room)
# Optional plan: client.analyses.preview_parts(request)
from infrared_sdk import HeatWaveCooling, HeatWaveSolarShading, EnergyGlazing, EnergyUValues
from infrared_sdk import EnergyBalanceModelRequest, HeatWave, EnergySettings, read_gbxml
# For matching rooms: analytical_model=read_gbxml("office.xml", building="office")
eb = EnergyBalanceModelRequest.from_weather(year_rows, latitude=lat, longitude=lon,
    zoning={"mode": "storeys"}, heat_wave=HeatWave())
result = client.run_area_and_wait(eb, polygon, buildings=buildings)
print(result.warnings)
wave = result.heat_wave
if wave is not None:
    for zone, peak in zip(wave.zone_ids, wave.peak_air_temperature):
        print(zone, peak, "°C")
```
## Jobs and recovery
```python
import json
from infrared_sdk import AreaSchedule
schedule = client.run_area(request, polygon, buildings=buildings,
                           on_accepted=lambda job_id, tile: db.add_job(run_key, job_id, tile))
db.save_schedule(run_key, json.dumps(schedule.to_dict()))   # plain JSON
schedule = AreaSchedule.from_dict(json.loads(db.load_schedule(run_key)))
known: dict = {}
state = client.check_area_state(schedule, known=known)
print(state.status, state.succeeded, state.failed, state.total)
if state.is_complete and state.failed == 0:
    result = client.merge_area_jobs(schedule)
elif state.is_complete:
    schedule = client.run_area(request, polygon, buildings=buildings,
                               retry_from=schedule, known=known)
# Alternative waiting call. Supply a new request for a separate run.
from infrared_sdk import AreaRunError, AreaTimeoutError, JobFailedError
try:
    result = client.run_area_and_wait(
        request, polygon, buildings=buildings,
        retries=0,
        area_timeout=900, on_progress=lambda s: print(s.succeeded, s.total),          # seconds for the whole area
    )
    print("ok", result.succeeded_jobs, "of", result.total_jobs, "tiles")
except AreaRunError as exc:
    # The tiles that failed and why. Nothing is merged. Fix the cause, then run again.
    for tile in exc.failed_tiles:
        print("tile failed:", tile)
    raise
except AreaTimeoutError as exc:
    print("still running:", exc.area_state)    # log it before you give up
    raise
except JobFailedError as exc:
    print("simulation failed:", exc.job_id, exc.error_message)
    raise
```
## Webhooks
```python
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
from infrared_sdk import registry_fixed_range, shared_legend_range
wind_limits = registry_fixed_range("wind-speed")
limits = shared_legend_range([baseline, variant])
result.to_geotiff("result.tif")
from pathlib import Path
rows = result.to_list()[::-1]
png = client.weather.gen_grid_image(grid=rows, analysis_type=result.analysis_type)
Path("result.png").write_bytes(png)
import numpy as np
a = baseline.physical_grid()
b = variant.physical_grid()
if a.shape != b.shape or not np.array_equal(baseline.bounds, variant.bounds):
    raise ValueError("Check grid alignment")
if inside.shape != a.shape or inside.dtype != bool:
    raise ValueError("Check the study mask")
valid = inside & ~footprints_a & ~footprints_b & np.isfinite(a) & np.isfinite(b)
if not valid.any():
    raise ValueError("No common ground cells")
# First overlay both maps with their footprints and check the alignment.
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
from infrared_sdk import local_to_lon_lat, polygon_origin
project = client.project(site="city", project="block")
build = dict(city=polygon, buildings=buildings, trees=trees, ground=ground,
             height={"h0_orthometric_m": h}, payloads=[utci, sun])
saved = project.update(**build)
print(saved.variant, saved.gaps, saved.warnings)
project.add_area("block", polygon)
point = local_to_lon_lat(polygon_origin(polygon), 80, 90)
park = [{"op": "add", "layer": "trees", "points": [list(point)],
         "height_m": 10, "crown_m": 6}]
change = dict(variant="park", base="live", area="block", edits=park)
update = project.update(**change)
print(update.added, update.gaps, update.warnings)
if not update.gaps:
    table = project.compare("block", ["thermal-comfort-index", "direct-sun-hours"])
    for row in table["rows"]:
        print(row["variant"], row["same_basis"], row["reasons"])
# Optional estimate: project.price(**change, exact=True)
# Alternative import from a completed ground run with the original inputs:
results = [{"payload": request, "result": merged, "schedule": schedule}]
project.take_over(results=results, city=polygon, buildings=buildings, trees=trees,
                  ground=ground, installations=installations, variant=name, base="live")
```
## Protect a variant
```python
project.protect("park")
```
## Sharing
```python
report = client.storage.report_from_template(
    "city-block", "twin-viewer", projects=["city/block"],
    page={"title": "City block", "subtitle": "Solar radiation"},
    access="private", password=report_password)
link = client.storage.share("city", "block", kind="long",
                            ttl_seconds=7 * 86400, label="review")
url = link["url"]
```
## Runtime and workers
```python
import hashlib
import json
def input_hash(inputs: dict) -> str:
    data = json.dumps(inputs, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(data.encode("utf-8")).hexdigest()
client.close()
```
