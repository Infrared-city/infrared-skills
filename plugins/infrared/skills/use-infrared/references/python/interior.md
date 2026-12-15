# Python: rooms (daylight factor and energy balance)

## Contents

- [Nested entities](#the-one-trap-nested-entities) · [Daylight factor](#daylight-factor-a-room) · [Large floors](#large-floors-run-in-parts)
- [Energy balance](#energy-balance)

Two models for rooms. Both are Beta. One building: `client.analyses.run_and_wait(request)`.
The SDK also runs both on an area with `run_area_and_wait` (see "Energy balance" below).

- **Daylight factor**: the daylight at points in a room, in %, under a CIE overcast sky.
  It needs no weather and no time.
- **Energy balance**: the heating and cooling energy need of each room (hourly model).
  Keep one building whole in one request.

See [Interior](https://infrared.city/docs/sdk/#interior-beta).
Details of the daylight inputs: [../analyses/10-interior-daylight-factor.md](../analyses/10-interior-daylight-factor.md).

## The one trap: nested entities

Interior models take **nested** entities: `{"geometry": {"payload": {"coordinates", "indices"}}}`.
The flat mesh of the outdoor models is not an error here. The server reads it as "no geometry",
skips it, and returns a confident wrong answer. Always wrap meshes with `to_interior_entity`
(one mesh) or `interior_entities` (a dict of meshes).

## Daylight factor: a room

```python
import numpy as np
from infrared_sdk import InfraredClient, interior_entities, to_interior_entity
from infrared_sdk.analyses.types import AnalysesName, DaylightFactorModelRequest

client = InfraredClient()

def quad(p0, p1, p2, p3):
    """One flat rectangle as a mesh. Corners in order around the rectangle."""
    return {"coordinates": [c for p in (p0, p1, p2, p3) for c in p],
            "indices": [0, 1, 2, 0, 2, 3]}

W, D, H = 6.0, 6.0, 3.0       # a 6 m x 6 m room, 3 m high. Metres, nothing converts them.

# Enclose the room. A missing wall is a hole that the sky pours through.
barriers = {
    "floor":   to_interior_entity(quad((0, 0, 0), (W, 0, 0), (W, D, 0), (0, D, 0)), category="floor"),
    "ceiling": to_interior_entity(quad((0, 0, H), (W, 0, H), (W, D, H), (0, D, H)), category="floor"),
    "wall-s":  to_interior_entity(quad((0, 0, 0), (W, 0, 0), (W, 0, H), (0, 0, H)), category="wall"),
    "wall-n":  to_interior_entity(quad((0, D, 0), (W, D, 0), (W, D, H), (0, D, H)), category="wall"),
    "wall-w":  to_interior_entity(quad((0, 0, 0), (0, D, 0), (0, D, H), (0, 0, H)), category="wall"),
    "wall-e":  to_interior_entity(quad((W, 0, 0), (W, D, 0), (W, D, H), (W, 0, H)), category="wall"),
}

# A window is an opening, not a hole. Keep the wall. Put the opening in the wall plane,
# 1 cm inside. glazing_transmittance is the light transmittance, 0 to 1.
windows = {"window-s": to_interior_entity(
    quad((2, 0.01, 0.9), (4, 0.01, 0.9), (4, 0.01, 2.9), (2, 0.01, 2.9)),
    category="window", glazing_transmittance=0.7)}

# Sensors: a regular grid on the work plane (0.8 m), at cell centres.
# Cover the whole floor with one pitch. Keep every point inside the room:
# stray points change the result of ALL points.
pitch = 0.5
sensors = [[x * pitch + pitch / 2, y * pitch + pitch / 2, 0.8]
           for x in range(int(W / pitch)) for y in range(int(D / pitch))]

request = DaylightFactorModelRequest(
    analysis_type=AnalysesName.daylight_factor,
    barriers=barriers, openings=windows, sensor_points=sensors,
    window_area=4.0,          # the real glass area in m2; it feeds the reflected-light term
)

parts = client.analyses.preview_parts(request)       # free: parts, sensors, cost
print(parts.part_count, "part(s)", parts.estimated_cost_tokens, "tokens")

result = client.analyses.run_and_wait(request)       # a DaylightFactorResult
df = np.asarray(result.columns.values)               # one value (%) per sensor
print(df.shape, float(df.min()), float(df.max()))
assert len(set(df.tolist())) > 1, "uniform field: the geometry did not reach the model"
```

Reading the field: below about 1 % is dim, 1.5 to 4 % is normal for a daylit room,
above 4 to 5 % is generous. Values must fall off away from the window.
A uniform non-zero field means something did not reach the model.

Neighbours cast shade through `context_geometry=interior_entities(neighbour_meshes)`.
Without them the room reads too bright.

## Large floors run in parts

Check the number of parts and the cost with `preview_parts`.
If one part fails, `PartsRunError` carries no result. Send only the failed parts again:

```python
from infrared_sdk import PartsRunError

try:
    result = client.analyses.run_and_wait(request)
except PartsRunError as exc:
    result = client.analyses.run_and_wait(request, retry_from=exc.schedule)
```

## Energy balance

Pass `buildings=` to `run_area` or `run_area_and_wait`. The SDK makes rooms
from these meshes. The request field `buildings` is for `execute()`.
Set `RUN_BUDGET` to the approved token cap.

```python
import os
from infrared_sdk import EnergyBalanceModelRequest, HeatWave, InfraredClient
from infrared_sdk.models import TimePeriod

client = InfraredClient()
budget = int(os.getenv("RUN_BUDGET", "0"))
lon, lat = 16.371, 48.208
polygon = {"type": "Polygon", "coordinates": [[
    [lon, lat], [lon + 0.001, lat], [lon + 0.001, lat + 0.001],
    [lon, lat + 0.001], [lon, lat],
]]}
buildings = client.buildings.get_area(polygon)
station = client.weather.get_weather_file_from_location(lat=lat, lon=lon)[0]
print(station["fileName"])
year = TimePeriod(start_month=1, start_day=1, start_hour=0,
                  end_month=12, end_day=31, end_hour=23)
year_rows = client.weather.filter_weather_data(identifier=station["uuid"], time_period=year)
eb = EnergyBalanceModelRequest.from_weather(
    year_rows, latitude=lat, longitude=lon,
    zoning={"mode": "storeys"}, heat_wave=HeatWave(),
)
plan = client.preview_area(polygon, payload=eb, buildings=buildings, exact=True)
print(plan.would_bill_jobs, plan.estimated_cost_tokens)
if plan.estimated_cost_tokens is None or plan.estimated_cost_tokens > budget:
    raise ValueError("Check the energy plan and budget")
result = client.run_area_and_wait(eb, polygon, buildings=buildings, max_tokens=budget)
print(result.warnings)
wave = result.heat_wave
if wave is not None:
    for zone, peak in zip(wave.zone_ids, wave.peak_air_temperature):
        print(zone, peak, "°C")
```

`from_weather` accepts full-year station rows or a `parse_epw` document.
It also accepts `rooms`, `energy_settings` and `energy_operation`.
With `heat_wave`, it fills relative humidity. Check for gaps.
A partial year can pass request construction but fails the area preview.
Import `HeatWaveCooling`, `HeatWaveSolarShading`, `EnergySettings`,
`EnergyUValues` and `EnergyGlazing` from `infrared_sdk`.
For annual energy, omit `heat_wave` and read `result.buildings()`.
See [energy inputs and zone results](../analyses/12-interior-energy-balance.md).
