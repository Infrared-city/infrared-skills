# Python: rooms (daylight factor and energy balance)

Needs SDK 1.3 or later. Facts, limits and result fields:
[daylight factor](../analyses/10-interior-daylight-factor.md) (Beta),
[energy balance](../analyses/12-interior-energy-balance.md) (validated against EnergyPlus).

- **Daylight factor**: a single job on one building (`client.analyses.run_and_wait`), or an area run.
- **Energy balance**: an area run (`client.run_area_and_wait`). Keep each building whole.

Docs: guide chapter "Interior" in <https://infrared.city/docs/sdk/sdk.md>,
[Interior helpers](https://infrared.city/docs/sdk/python/interior/index.md).

## The one trap: nested entities

Interior fields take **nested** entities: `{"geometry": {"payload": {"coordinates", "indices"}}}`.
A flat mesh is not an error here. The server skips it and returns a confident wrong answer.
Always wrap meshes with `to_interior_entity` (one mesh) or `interior_entities` (a dict).

## Daylight factor: a room

```python
import numpy as np
from infrared_sdk import (DaylightFactorModelRequest, InfraredClient, PartsRunError,
                          to_interior_entity)

client = InfraredClient()

def quad(p0, p1, p2, p3):
    """One flat rectangle as a mesh. Corners in order around the rectangle."""
    return {"coordinates": [c for p in (p0, p1, p2, p3) for c in p], "indices": [0, 1, 2, 0, 2, 3]}

W, D, H = 6.0, 6.0, 3.0       # a 6 m x 6 m room, 3 m high, in metres
barriers = {
    "floor":   to_interior_entity(quad((0, 0, 0), (W, 0, 0), (W, D, 0), (0, D, 0)), category="floor"),
    "ceiling": to_interior_entity(quad((0, 0, H), (W, 0, H), (W, D, H), (0, D, H)), category="floor"),
    "wall-s":  to_interior_entity(quad((0, 0, 0), (W, 0, 0), (W, 0, H), (0, 0, H)), category="wall"),
    "wall-n":  to_interior_entity(quad((0, D, 0), (W, D, 0), (W, D, H), (0, D, H)), category="wall"),
    "wall-w":  to_interior_entity(quad((0, 0, 0), (0, D, 0), (0, D, H), (0, 0, H)), category="wall"),
    "wall-e":  to_interior_entity(quad((W, 0, 0), (W, D, 0), (W, D, H), (W, 0, H)), category="wall"),
}
# A window is an opening in the wall plane, 1 cm inside. Keep the wall.
windows = {"window-s": to_interior_entity(
    quad((2, 0.01, 0.9), (4, 0.01, 0.9), (4, 0.01, 2.9), (2, 0.01, 2.9)),
    category="window", glazing_transmittance=0.7)}

# Sensors at cell centres on the work plane (0.8 m), all inside the room.
pitch = 0.5
sensors = [[x * pitch + pitch / 2, y * pitch + pitch / 2, 0.8]
           for x in range(int(W / pitch)) for y in range(int(D / pitch))]

request = DaylightFactorModelRequest(analysis_type="daylight-factor", barriers=barriers,
                                     openings=windows, sensor_points=sensors)
parts = client.analyses.preview_parts(request)        # parts and price first
print(parts.part_count, "part(s)", parts.estimated_cost_tokens, "tokens")

try:
    result = client.analyses.run_and_wait(request)    # a DaylightFactorResult
except PartsRunError as exc:                           # sends only the failed parts again
    result = client.analyses.run_and_wait(request, retry_from=exc.schedule)

df = np.asarray(result.columns.values)                 # one value (%) per sensor
assert len(set(df.tolist())) > 1, "uniform field: the geometry did not reach the model"
```

A building with storeys: give `floors=[0, 1]` in place of `sensor_points`. The SDK makes a grid
on each floor (`grid_size` 0.5 m, height 0.8 m). Neighbours cast shade through
`context_geometry=interior_entities(neighbour_meshes)`. Without them the room reads too bright.

## Energy balance: buildings on an area

```python
from infrared_sdk import EnergyBalanceModelRequest, EnergySettings, parse_epw

weather = parse_epw("vienna.epw")                     # one full hourly year
eb = EnergyBalanceModelRequest.from_weather(
    weather, zoning={"mode": "storeys"},
    energy_settings=EnergySettings(construction_preset="at/pre-1919@1", use_preset="dwelling@2"))
print(client.preview_area(polygon, payload=eb, buildings=buildings, exact=True).would_bill_jobs)
energy = client.run_area_and_wait(eb, polygon, buildings=buildings, vegetation=trees)
table = energy.buildings()       # building_id, heating_kwh, cooling_kwh, ...
```

The result is the energy **need**, not delivered energy.

## Heat wave: which rooms get too hot

```python
eb = EnergyBalanceModelRequest.from_weather(
    weather, zoning={"mode": "storeys"},
    heat_wave={"night_ventilation": {"mode": "cross"},          # no start/end: the hottest 7 days
               "solar_shading": {"type": "external-shutter"}})
hw = client.run_area_and_wait(eb, polygon, buildings=buildings).heat_wave
hw.peak_operative_temperature              # C, one value per room (zone_ids)
hw.hourly["operative_temperature"]          # rooms x hours
```

For a single job (`execute()`), read the same with `heat_wave_result(result)`.

## Own wall layers and design loads

```python
from infrared_sdk import EnergyAnnualModel, EnergySizing, HeatWaveLayer, HeatWaveLayers

eb = EnergyBalanceModelRequest.from_weather(
    weather, zoning={"mode": "storeys"},
    annual_model=EnergyAnnualModel(layers=HeatWaveLayers(wall=[
        HeatWaveLayer(thickness=0.18, conductivity=0.51, density=1400, specific_heat=1000)])),
    sizing=EnergySizing(averaging_steps=4))   # optional: ddy=open("site.ddy").read()
result = client.run_area_and_wait(eb, polygon, buildings=buildings)
result.sizing["heating.load-w"]             # W, one value per zone (zone_ids)
```

`sizing` needs `annual_model.layers`. Do not give `annual_model` with `heat_wave` (HTTP 422).
