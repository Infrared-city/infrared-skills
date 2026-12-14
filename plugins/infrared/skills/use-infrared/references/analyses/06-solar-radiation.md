# Solar radiation (`solar-radiation`)

The solar energy that reaches each cell over the time window, in kWh/m2.
It uses direct and diffuse radiation from a weather file.

```python
from infrared_sdk import SolarRadiationModelRequest
from infrared_sdk.analyses.types import AnalysesName, BaseAnalysisPayload
from infrared_sdk.models import Location, TimePeriod

tp = TimePeriod(start_month=6, start_day=1, start_hour=9,
                end_month=6, end_day=30, end_hour=17)
rows = client.weather.filter_weather_data(identifier=station_uuid, time_period=tp)

request = SolarRadiationModelRequest.from_weatherfile_payload(
    payload=BaseAnalysisPayload(analysis_type=AnalysesName.solar_radiation),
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
- The season matters: 60 kWh/m2 in January is normal. In July it signals shade.
- Facades and roofs: set `analysis_surfaces`. The class builder has no pass-through for it,
  so build the request directly with `extract_weather_fields(rows, ["diffuseHorizontalRadiation", "directNormalRadiation"])`
  and the facade fields together
  ([../python/surfaces-and-sensors.md](../python/surfaces-and-sensors.md)).
- Shade from objects farther than 128 m past a tile is missing in 1.0. See direct sun hours.
- Leaf-off trees: from November to March (north of 23.5 N) the trees let more sun through.

Read the result: [../interpretation/solar-results.md](../interpretation/solar-results.md)

## PV yield from panels

Send buildings and PV panels, and get the yield of each panel back. Give the
panels as `installations` with the material preset `pv`
(`pv-efficiency` 0 to 0.4 is optional; the preset is 0.18). One face is enough:
both sides get sensors. Meshes are in metres from the south-west corner of the
bounding box of the polygon.

```python
def panel(x0, y0, x1, y1, z, efficiency):
    return {"coordinates": [x0, y0, z, x1, y0, z, x1, y1, z, x0, y1, z],
            "indices": [0, 1, 2, 0, 2, 3, 0, 2, 1, 0, 3, 2],
            "material": {"version": 1, "preset": "pv", "pv-efficiency": efficiency}}

installations = {"roof-pv": panel(12, 12, 28, 28, 12.5, 0.20),
                 "canopy-pv": panel(40, 12, 60, 24, 4.0, 0.18)}
result = client.run_area_and_wait(request, polygon, buildings=buildings,
                                  installations=installations)
for entry_id, entry in result.pv_yield["entries"].items():
    print(entry_id, entry["yield-kwh"], entry["front"]["mean-irradiation"],
          entry["back"]["mean-irradiation"])
```

- Per entry id: `yield-kwh` (kWh, front + back), and per side (`front` = the side
  with more sun) `mean-irradiation` (kWh/m2), `area-m2`, `yield-kwh`.
  TypeScript: `result.pvYield`. No inverter or temperature loss.
- Sensors every 0.5 m on both faces. Above 1,800 PV sensors in a 512 m tile, the grid
  becomes coarser (`step-m`, `coarsened`); the run does not stop.
- A panel belongs to the tile of its centroid; a tiled run counts it one time.
- The back side gets only the light that the ground reflects (reflectance 0.2, or the
  ground material below). A roof directly below does not change it. For a one-sided
  panel, use the `front` value.
- Panels also shade the ground grid and the facades of the same run.

Details: <https://infrared.city/docs/sdk/#pv-yield>.
