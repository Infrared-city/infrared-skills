# Solar radiation (`solar-radiation`)

The solar energy that reaches each cell over the time window, in kWh/m2.
It uses direct and diffuse radiation from a weather file. For annual PV
yield, use a full year. Set `RUN_BUDGET` to the approved token cap.

```python
import os
from infrared_sdk import InfraredClient, SolarRadiationModelBaseRequest, SolarRadiationModelRequest
from infrared_sdk.analyses.types import AnalysesName
from infrared_sdk.models import Location, TimePeriod

client = InfraredClient()
budget = int(os.getenv("RUN_BUDGET", "0"))
lon, lat = 16.371, 48.208
polygon = {"type": "Polygon", "coordinates": [[
    [lon, lat], [lon + 0.001, lat], [lon + 0.001, lat + 0.0005],
    [lon, lat + 0.0005], [lon, lat],
]]}
stations = client.weather.get_weather_file_from_location(lat=lat, lon=lon)
station_uuid = stations[0]["uuid"]
print(station_uuid)
tp = TimePeriod(start_month=1, start_day=1, start_hour=0,
                end_month=12, end_day=31, end_hour=23)
rows = client.weather.filter_weather_data(identifier=station_uuid, time_period=tp)

request = SolarRadiationModelRequest.from_weatherfile_payload(
    payload=SolarRadiationModelBaseRequest(analysis_type=AnalysesName.solar_radiation),
    location=Location(latitude=lat, longitude=lon),
    time_period=tp, weather_data=rows,
)

# The roof is 12 m high. The panel sits 0.5 m above it.
corners = [(10, 10), (30, 10), (30, 30), (10, 30)]
buildings = {"office": {
    "coordinates": [v for z in (0, 12) for x, y in corners for v in (x, y, z)],
    "indices": [0, 2, 1, 0, 3, 2, 4, 5, 6, 4, 6, 7, 0, 1, 5, 0, 5, 4,
                1, 2, 6, 1, 6, 5, 2, 3, 7, 2, 7, 6, 3, 0, 4, 3, 4, 7],
}}


def panel(x0: float, y0: float, x1: float, y1: float,
          z: float, efficiency: float) -> dict:
    return {"coordinates": [x0, y0, z, x1, y0, z, x1, y1, z, x0, y1, z],
            "indices": [0, 1, 2, 0, 2, 3, 0, 2, 1, 0, 3, 2],
            "material": {"version": 1, "preset": "pv", "pv-efficiency": efficiency}}

installations = {"roof-pv": panel(12, 12, 28, 28, 12.5, 0.20),
                 "canopy-pv": panel(40, 12, 60, 24, 4.0, 0.18)}
plan = client.preview_area(polygon, payload=request, buildings=buildings,
                           installations=installations, exact=True)
print(plan.would_bill_jobs, plan.estimated_cost_tokens)
if plan.estimated_cost_tokens is None or plan.estimated_cost_tokens > budget:
    raise ValueError("Check the panel plan and budget")
result = client.run_area_and_wait(request, polygon, buildings=buildings,
                                  installations=installations, max_tokens=budget)
print(result.warnings)
energy = result.physical_grid()  # kWh/m² over the year
pv = result.pv_yield
if pv is None or pv.get("entries-omitted") or set(pv["entries"]) != set(installations):
    raise ValueError("Incomplete panel yield")
for entry_id, entry in pv["entries"].items():
    print(entry_id, entry["front"]["yield-kwh"], "kWh DC for a one-sided panel")
```

## PV yield from panels

Give each panel or array a separate ID in `installations`. Use the `pv`
material preset. Set `pv-efficiency` from 0 to 0.4 or keep the default
of 0.18. One face is sufficient. Both sides get sensors. Meshes are in metres from the south-west corner of the
bounding box of the polygon.

- Read `result.pvYield` in TypeScript. Each entry gives `yield-kwh` for
  both sides together. Each side gives `mean-irradiation` (kWh/m²),
  `area-m2` and `yield-kwh`. The front gets more sun. DC yield excludes
  inverter, cable and temperature losses.
- Dense layouts can give a coarser sensor grid on all panels of the
  same tile. Check `step-m` and `coarsened`.
- Both sides receive reflected light. A panel flat on a roof can get very
  little light on the back. A bright roof can increase the back yield of a
  tilted panel. For a one-sided panel, use `front`.
- Panels also shade the ground and facades. `lists-omitted` means the
  sensor lists are missing. `entries-omitted` means some panels are missing
  from the total. Check `PV_YIELD_ENTRIES_OMITTED` before you sum yields.

See [PV yield from panels](https://infrared.city/docs/sdk/#pv-yield).

Weather setup: [../python/weather-and-time.md](../python/weather-and-time.md).

## Pitfalls

- Use the same `TimePeriod` for the weather and the request.
- It is energy (kWh/m2), not power (W/m2) and not hours of sun.
- Check the location, season and length of the window before you infer shade.
- Set `analysis_surfaces` on `SolarRadiationModelBaseRequest` for
  [facades and roofs](../python/surfaces-and-sensors.md).
- `solar-radiation` reads `ground_materials` for reflectance under each sensor.
  A feature `albedo` from 0 to 1 overrides it. With no ground material it uses 0.2.
- Draw the panels and buildings together. Check the positions and the height above the roof.
- Check the [reach of distant shade](11-terrain-and-context.md).
- Leaf-off trees: from November to March (north of 23.5 N) the trees let more sun through.

Read the result: [../interpretation/solar-results.md](../interpretation/solar-results.md)
