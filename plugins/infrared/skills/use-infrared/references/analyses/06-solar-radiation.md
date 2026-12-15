# Solar radiation (`solar-radiation`)

The solar energy that reaches each cell over the time window, in kWh/m2.
It uses direct and diffuse radiation from a weather file.

```python
from infrared_sdk import SolarRadiationModelBaseRequest, SolarRadiationModelRequest
from infrared_sdk.analyses.types import AnalysesName
from infrared_sdk.models import Location, TimePeriod

tp = TimePeriod(start_month=6, start_day=1, start_hour=9,
                end_month=6, end_day=30, end_hour=17)
rows = client.weather.filter_weather_data(identifier=station_uuid, time_period=tp)

request = SolarRadiationModelRequest.from_weatherfile_payload(
    payload=SolarRadiationModelBaseRequest(analysis_type=AnalysesName.solar_radiation),
    location=Location(latitude=48.208, longitude=16.371),
    time_period=tp, weather_data=rows,
)
result = client.run_area_and_wait(request, polygon, buildings=buildings)
energy = result.physical_grid()         # kWh/m2 over the window
```

Weather setup: [../python/weather-and-time.md](../python/weather-and-time.md).

## Pitfalls

- Use the same `TimePeriod` for the weather and the request.
- It is energy (kWh/m2), not power (W/m2) and not hours of sun.
- Check the location, season and length of the window before you infer shade.
- Set `analysis_surfaces` on `SolarRadiationModelBaseRequest` for
  [facades and roofs](../python/surfaces-and-sensors.md).
- Ground reflectance: `solar-radiation` reads `ground_materials` reflectance (default 0.2) and per-feature `albedo`.
- `pv` installations add `result.pv_yield`, by entry ID and side (`front` or `back`). Without the preset it is `None`.
- Check the [reach of distant shade](11-terrain-and-context.md).
- Leaf-off trees: from November to March (north of 23.5 N) the trees let more sun through.

Read the result: [../interpretation/solar-results.md](../interpretation/solar-results.md)

## PV yield from panels

Give each panel or array a separate ID in `installations`. Use the `pv`
material preset. Set `pv-efficiency` from 0 to 0.4 or keep the default
of 0.18. One face is sufficient. Both sides get sensors. Meshes are in metres from the south-west corner of the
bounding box of the polygon.

```python
def panel(x0: float, y0: float, x1: float, y1: float,
          z: float, efficiency: float) -> dict:
    return {"coordinates": [x0, y0, z, x1, y0, z, x1, y1, z, x0, y1, z],
            "indices": [0, 1, 2, 0, 2, 3, 0, 2, 1, 0, 3, 2],
            "material": {"version": 1, "preset": "pv", "pv-efficiency": efficiency}}

installations = {"roof-pv": panel(12, 12, 28, 28, 12.5, 0.20),
                 "canopy-pv": panel(40, 12, 60, 24, 4.0, 0.18)}
plan = client.preview_area(polygon, payload=request, buildings=buildings,
                           installations=installations, exact=True)
# Set budget to the approved number of tokens.
if plan.estimated_cost_tokens is None or plan.estimated_cost_tokens > budget:
    raise ValueError("Check the panel plan and budget")
result = client.run_area_and_wait(request, polygon, buildings=buildings,
                                  installations=installations, max_tokens=budget)
for entry_id, entry in result.pv_yield["entries"].items():
    print(entry_id, entry["yield-kwh"], entry["front"]["mean-irradiation"],
          entry["back"]["mean-irradiation"])
```

- Read `result.pvYield` in TypeScript. Each entry gives `yield-kwh` for
  both sides together. Each side gives `mean-irradiation` (kWh/m²),
  `area-m2` and `yield-kwh`. The front gets more sun. DC yield excludes
  inverter, cable and temperature losses.
- Sensors start at 0.5 m spacing on both sides. Above 1,800 sensors
  in a 512 m tile, the spacing increases for all panels on that tile.
  Check `step-m` and `coarsened`.
- The tile that contains the centroid counts the panel once.
- Both sides receive reflected light. A panel flat on a roof can get very
  little light on the back. A bright roof can increase the back yield of a
  tilted panel. For a one-sided panel, use `front`.
- Panels also shade the ground and facades. Check `lists-omitted` and
  `entries-omitted` before you add up a large result.

See [PV yield from panels](https://infrared.city/docs/sdk/#pv-yield).
