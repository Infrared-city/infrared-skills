# Design variants: buildings, trees, ground, installations

## Contents

- [Site setup](#0-the-site-shared-setup) · [Buildings](#1-buildings-with-facade-and-roof-material) · [Trees](#2-trees)
- [Ground](#3-ground-materials-with-irrigated-grass) · [Installations](#4-installations-sail-pv-canopy-green-layer-louvres) · [PV yield](#5-pv-yield-of-a-canopy-solar-radiation)
- [TypeScript](#6-the-same-in-typescript) · [Checks](#settings-with-no-effect-check-before-you-report)

Complete, copy-paste examples. Each block runs after the one before it (one site, one
courtyard). Read [run-model](run-model.md) first: base URL, request fields and call arguments.

![Installations in a street section and which models see them](images/installations-section.svg)

## 0. The site (shared setup)

A 140 x 120 m site in Vienna, UTCI on 15 July, 12 to 16 h. `utci_request(**fields)` puts each
field **on the payload**.

```python
import math
import os
from infrared_sdk import InfraredClient, UtciModelRequest
from infrared_sdk.analyses.types import AnalysesName, UtciModelBaseRequest
from infrared_sdk.models import Location, TimePeriod

budget = int(os.getenv("RUN_BUDGET", "0"))
client = InfraredClient()                            # production unless INFRARED_BASE_URL is set
lon0, lat0 = 16.3700, 48.2100                       # south-west corner of the site
M_LON, M_LAT = 111320 * math.cos(math.radians(lat0)), 111320


def ll(x, y):                                       # metres from the SW corner -> [lon, lat]
    return [lon0 + x / M_LON, lat0 + y / M_LAT]


def rect_ll(x0, y0, x1, y1):                        # GeoJSON polygon in lon/lat
    return {"type": "Polygon", "coordinates": [[ll(x0, y0), ll(x1, y0), ll(x1, y1), ll(x0, y1), ll(x0, y0)]]}


def box(x0, y0, x1, y1, h):                         # closed box mesh, metres
    xy = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    return {"coordinates": [v for z in (0, h) for x, y in xy for v in (x, y, z)],
            "indices": [0, 2, 1, 0, 3, 2, 4, 5, 6, 4, 6, 7, 0, 1, 5, 0, 5, 4,
                        1, 2, 6, 1, 6, 5, 2, 3, 7, 2, 7, 6, 3, 0, 4, 3, 4, 7]}


polygon = rect_ll(0, 0, 140, 120)
tp = TimePeriod(start_month=7, start_day=15, start_hour=12, end_month=7, end_day=15, end_hour=16)
station = client.weather.get_weather_file_from_location(lat=lat0, lon=lon0)[0]
rows = client.weather.filter_weather_data(identifier=station["uuid"], time_period=tp)


def utci_request(**fields):                         # fields go ON THE PAYLOAD (installations, physics, ...)
    return UtciModelRequest.from_weatherfile_payload(
        payload=UtciModelBaseRequest(analysis_type=AnalysesName.thermal_comfort_index, **fields),
        location=Location(latitude=lat0, longitude=lon0), time_period=tp, weather_data=rows)
```

## 1. Buildings with facade and roof material

```python
# Four blocks around a 60 x 50 m courtyard (x 40-100, y 35-85).
buildings = {
    "south": box(10, 5, 130, 35, 18),
    "north": box(10, 85, 130, 115, 18),
    "west": box(10, 35, 40, 85, 16),
    "east": box(100, 35, 130, 85, 16),
}
# Always give a preset, even when you override a field.
buildings["south"]["material"] = {"version": 1, "preset": "brick"}
buildings["east"]["material"] = {"version": 1, "preset": "light-paint", "rho-solar": 0.8}
# Roof material: "roof-material" (else the roof takes "material").
buildings["north"]["roof-material"] = {"version": 1, "preset": "green-roof-extensive"}
```

- Facade presets: `default`, `masonry`, `brick`, `concrete`, `light-paint`, `dark-paint`,
  `metal`, `wood`, `glass`, `glass-reflective`, `green-climbing`, `green-modular`, `green-living-wall`, `pv`,
  `shade-sail-light`, `shade-sail-dark`, `shade-mesh`. Roof-only presets: `light-roof`,
  `green-roof-extensive`, `green-roof-intensive`.
- Use kebab-case in Python and TypeScript for `rho-solar`, `emissivity`,
  `transmittance` (installations only) and `pv-efficiency` (0 to 0.4).
- A missing or unknown `preset` becomes `default`. Check `result.warnings` for
  `MATERIAL_PRESET_MISSING` or `MATERIAL_PRESET_UNKNOWN`. The SDK removes invalid fields (`MATERIAL_FIELD_INVALID`).
- UTCI reads the facade `material`. It reads `roof-material` only with `physics="advanced"`;
  with `standard` you get `ROOF_MATERIAL_ADVANCED_ONLY`. A roof has no effect at street level.
- A light facade makes the street **warmer** in the afternoon in reality (reflected sun on
  people). The model does not yet add that reflected sun, so it shows only the cooler wall,
  and today there is **no warning**. Explain that limitation before recommending a finish.

## 2. Trees

```python
# Trees: {id: GeoJSON Feature with a Point in [lon, lat]}. Height and crown in metres.
spots = [(50, 45), (50, 75), (90, 45), (90, 75)]
trees = {
    f"tree{i}": {"type": "Feature",
                 "geometry": {"type": "Point", "coordinates": ll(x, y)},
                 "properties": {"genus": "Platanus", "height": 10, "crownDiameter": 8}}
    for i, (x, y) in enumerate(spots)
}
```

- `genus` selects the tree model. Give `height` and `crownDiameter`
  separately. Missing sizes default silently to 6 m and 4 m respectively.
- A tree is a Point in `[lon, lat]`, not metres.

## 3. Ground materials, with irrigated grass

```python
# Ground: one FeatureCollection per layer, lon/lat. Give each location one material.
# cut the asphalt around the lawn, else the result can ignore the lawn with no warning.
def layer(*features):
    return {"type": "FeatureCollection", "features": list(features)}


def feature(geometry, **props):
    return {"type": "Feature", "geometry": geometry, "properties": props}


ground = {
    "asphalt": layer(feature(rect_ll(0, 0, 140, 35)), feature(rect_ll(0, 85, 140, 120)),
                     feature(rect_ll(0, 35, 40, 85)), feature(rect_ll(100, 35, 140, 85))),
    "concrete": layer(feature(rect_ll(40, 35, 100, 55))),                      # paved half
    "vegetation": layer(feature(rect_ll(40, 55, 100, 85), irrigated=True)),    # watered lawn
}
```

- Layers: `asphalt`, `concrete`, `soil`, `vegetation`, `water`. An unknown layer name is an
  error. Ground with no polygon is `concrete`.
- Properties: `albedo` (0 to 1), `dt-max` (0 to 50 K, UTCI/TCS), `irrigated: true` (soil stays
  at field capacity) or `soil-moisture` (0 to 1). UTCI and TCS use the thermal properties. Solar radiation uses reflectance.
- An irrigated lawn over a full asphalt layer gave the same result as asphalt alone.
  Cut the lawn shape out of the asphalt first.

## 4. Installations: sail, PV canopy, green layer, louvres

Installations are thin, two-sided pieces: `{id: {coordinates, indices, material}}` in metres,
the frame of the buildings. They give shade. PV installations receive sensors on
both sides. The example gives both faces. With terrain and `terrain_alignment` unset, roof pieces move
with their building and ground pieces seat on the terrain.

```python
def quad(corners, material):                         # one flat piece, BOTH faces
    return {"coordinates": [v for p in corners for v in p],
            "indices": [0, 1, 2, 0, 2, 3, 0, 2, 1, 0, 3, 2], "material": material}


def flat(x0, y0, x1, y1, z, material):              # horizontal piece at height z
    return quad([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], material)


def wall(x0, y0, x1, y1, z0, z1, material):         # vertical piece from (x0,y0) to (x1,y1)
    return quad([(x0, y0, z0), (x1, y1, z0), (x1, y1, z1), (x0, y0, z1)], material)


installations = {
    # Shade sail: lets 20 % of the light through.
    "sail": flat(45, 40, 65, 55, 5, {"version": 1, "preset": "shade-sail-light", "transmittance": 0.2}),
    # PV canopy: opaque, 20 % module efficiency.
    "pv-canopy": flat(70, 40, 95, 55, 4.5, {"version": 1, "preset": "pv", "pv-efficiency": 0.20}),
    # Green climbing layer 1 m in front of the west wall of the "east" block (x = 100).
    "green-screen": wall(99, 40, 99, 80, 0, 8, {"version": 1, "preset": "green-climbing"}),
}
# Louvres: 6 opaque vertical fins, 0.6 m deep, every 1.5 m, in front of the "north" block.
for i in range(6):
    x = 50 + 1.5 * i
    installations[f"fin{i}"] = wall(x, 84, x, 83.4, 0, 10, {"version": 1, "preset": "metal"})

request = utci_request()
result = client.run_area_and_wait(request, polygon, buildings=buildings,
                                  vegetation=trees, ground_materials=ground,
                                  installations=installations)  # call arg (or on payload, not both)
print(result.warnings)                                          # e.g. INSTALLATIONS_WIND_NOT_MODELLED
```

| Piece | Preset and fields | Effect (UTCI) |
|---|---|---|
| Shade sail | `shade-sail-light` or `shade-sail-dark`, `transmittance` 0 to 1 | Shade; light passes by `transmittance` |
| Shade mesh | `shade-mesh`, `transmittance` | As a sail |
| PV canopy | `pv`, `pv-efficiency` 0 to 0.4 | Opaque shade; `pv_yield` in solar radiation |
| Green layer in front of a facade | `green-climbing`, `green-modular`, `green-living-wall` | Shade on the wall and the street |
| Louvres, fins | `metal`, `wood`, `concrete` (opaque) | Shade |
| Glass canopy | `glass` or `glass-reflective` | Clear glass lets 60% of light through. Reflective glass lets 20% through. |

The warning `INSTALLATIONS_WIND_NOT_MODELLED` means that the pieces
change the shade and heat but do not change the wind.

### Glass canopy

The default `transmittance` is 0.60 for `glass` and 0.20 for
`glass-reflective`. Direct sun hours, sky view factor, daylight factor
and energy balance treat both as opaque. See [how installations affect
each analysis](design-parameters.md#how-installations-affect-each-analysis).

```python
glass = {"glass-canopy": flat(45, 60, 65, 75, 4, {"version": 1, "preset": "glass"})}
request = utci_request(installations={**installations, **glass})
```

## 5. PV yield of a canopy (solar radiation)

Use `SolarRadiationModelBaseRequest` — it accepts `analysis_surfaces`,
`surface_grid_size`, `ground_geometry`, and `installations` directly.
Set `budget` to the approved number of tokens.

```python
from infrared_sdk.analyses.types import SolarRadiationModelBaseRequest, SolarRadiationModelRequest

year = TimePeriod(start_month=1, start_day=1, start_hour=0, end_month=12, end_day=31, end_hour=23)
year_rows = client.weather.filter_weather_data(identifier=station["uuid"], time_period=year)
solar = SolarRadiationModelRequest.from_weatherfile_payload(
    payload=SolarRadiationModelBaseRequest(
        analysis_type=AnalysesName.solar_radiation,
        analysis_surfaces="all",
        surface_grid_size=2.0,
    ),
    location=Location(latitude=lat0, longitude=lon0), time_period=year, weather_data=year_rows)
layers = dict(buildings=buildings, installations={"pv-canopy": installations["pv-canopy"]})
plan = client.preview_area(polygon, payload=solar, exact=True, **layers)
print(plan.would_bill_jobs, plan.estimated_cost_tokens)
if plan.estimated_cost_tokens is None or plan.estimated_cost_tokens > budget:
    raise ValueError("Check the canopy plan and budget")
solar_result = client.run_area_and_wait(solar, polygon, max_tokens=budget, **layers)
print(solar_result.warnings)
pv = solar_result.pv_yield
if pv is None or pv.get("entries-omitted") or "pv-canopy" not in pv["entries"]:
    raise ValueError("Incomplete panel yield")
entry = pv["entries"]["pv-canopy"]
print(entry["front"]["yield-kwh"], "kWh DC for a one-sided canopy")
```

For bifacial modules, `yield-kwh` adds front and back. Apply inverter,
cable and temperature losses to the simulated DC yield to estimate net
energy. The [roof recipe](recipes/compare-and-derive.md) estimates roof
potential from irradiation. Do not apply panel efficiency twice.

## 6. The same in TypeScript

```ts
import { InfraredClient, initializeCore, areaGridValuesF32, type AreaResult } from "@infrared-city/infrared-sdk";

await initializeCore();
const client = new InfraredClient({
  apiKey: process.env.INFRARED_API_KEY,
});
const [lon0, lat0] = [16.37, 48.21];
const ll = (x: number, y: number) => [lon0 + x / (111320 * Math.cos(lat0 * Math.PI / 180)), lat0 + y / 111320];
const polygon = { type: "Polygon", coordinates: [[ll(0, 0), ll(140, 0), ll(140, 120), ll(0, 120), ll(0, 0)]] };
const box = (x0: number, y0: number, x1: number, y1: number, h: number) => ({
  coordinates: [0, h].flatMap((z) => [[x0, y0], [x1, y0], [x1, y1], [x0, y1]].flatMap(([x, y]) => [x, y, z])),
  indices: [0,2,1,0,3,2,4,5,6,4,6,7,0,1,5,0,5,4,1,2,6,1,6,5,2,3,7,2,7,6,3,0,4,3,4,7],
});
const flat = (x0: number, y0: number, x1: number, y1: number, z: number, material: object) => ({
  coordinates: [x0, y0, z, x1, y0, z, x1, y1, z, x0, y1, z],
  indices: [0, 1, 2, 0, 2, 3, 0, 2, 1, 0, 3, 2], material,          // both faces
});
const buildings = { south: { ...box(10, 5, 130, 35, 18), material: { version: 1, preset: "brick" } },
                    north: box(10, 85, 130, 115, 18) };
const installations = {                                              // kebab-case keys in material
  sail: flat(45, 40, 65, 55, 5, { version: 1, preset: "shade-sail-light", transmittance: 0.2 }),
  pv: flat(70, 40, 95, 55, 4.5, { version: 1, preset: "pv", "pv-efficiency": 0.2 }),
};
const [station] = await client.weather.getWeatherFileFromLocation(lat0, lon0, 100);
const period = { start: { month: 7, day: 15, hour: 12 }, end: { month: 7, day: 15, hour: 16 } };
const weatherData = await client.weather.filterWeatherData(station.uuid, { period });
const request = { analysisType: "thermal-comfort-index", latitude: lat0, longitude: lon0,
                  dateFilters: { period }, weatherData };
const result = await client.runAreaAndWait(request as any, polygon, { buildings, installations }); // or on request (not both)
const grid = areaGridValuesF32(result as AreaResult);
console.log(grid.length, (result as any).warnings);
```

`installations` can go in the options `{ buildings, installations }` or on the request
(not both). Material keys are kebab-case (`pv-efficiency`): camelCase `pvEfficiency` is removed with `MATERIAL_FIELD_INVALID`.

## Settings with no effect (check before you report)

| You set | What happens |
|---|---|
| `transmittance` for sun hours or SVF | Both treat the installation as opaque. |
| `roof-material` with `physics=None` (`standard`) | Ignored, `ROOF_MATERIAL_ADVANCED_ONLY` |
| `physics="advanced"` in a daytime window | Almost no change at street level (most useful after sunset) |
| A tree with no `height` / `crownDiameter` | Silent defaults of 6 m / 4 m. An invalid size gives `TREE_SIZE_DEFAULTED` |
| Lawn on top of an asphalt layer | Can be ignored, no warning |
| `light-paint` facade | Cooler wall only; no reflected-sun penalty, no warning |
| Any `installations` for wind or PWC | Dropped with warning (`INSTALLATIONS_NOT_SUPPORTED`) |
| Same request sent again | Check [repeat billing](saved-city.md#price-cache-and-repeats) before submitting. |
