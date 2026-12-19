---
name: use-infrared
description: Run Infrared urban microclimate simulations (wind, pedestrian wind comfort, solar radiation, sun hours, daylight, sky view factor, UTCI thermal comfort, comfort statistics, view-out) and building models (interior daylight factor, energy balance, heat wave, design loads) from Python (`pip install infrared-sdk`) or TypeScript (`npm install @infrared-city/infrared-sdk`), in scripts, web apps, Grasshopper or Rhino, and read the results. Also covers files in and out of the Infrared platform. Use when the user mentions Infrared, infrared.city, infrared-sdk, urban microclimate, wind / Lawson / PWC, solar / daylight / sun hours / SVF, UTCI / thermal comfort, view out, heating and cooling need, overheating, facade or roof analysis, a map or 3D app that shows results, Grasshopper or Rhino with Infrared, or uploads, imports or exports GeoJSON, OBJ, EPW, GeoTIFF or ZIP.
allowed-tools: Bash(pip:*), Bash(uv:*), Bash(python:*), Bash(python3:*), Bash(npm:*), Bash(node:*), Bash(curl:*)
license: Apache-2.0
---

# Use Infrared

Do not write SDK calls from memory. Read the page for your task (tables below), or fetch the docs.
Before the first job, read [before-you-run](references/before-you-run.md): coordinates, cost and
the traps that do not raise an error.

## Install

```bash
pip install "infrared-sdk>=1.3"                   # "[geodata]" adds public buildings, trees, ground
npm install @infrared-city/infrared-sdk@^1.3      # Node 18+, from npmjs.org
```

Get an API key at <https://infrared.city>. Set it as `INFRARED_API_KEY`. Never put it in code.
Energy balance from SDK 1.0 or 1.1 gets HTTP 422 (the old monthly method). Upgrade to 1.3.

## Quick start (Python)

```python
from infrared_sdk import InfraredClient, SvfModelRequest
from infrared_sdk.analyses.types import AnalysesName

lon, lat = 16.371, 48.208                                  # [lon, lat], WGS84
polygon = {"type": "Polygon", "coordinates": [[[lon, lat], [lon + 0.004, lat],
           [lon + 0.004, lat + 0.003], [lon, lat + 0.003], [lon, lat]]]}
buildings = my_buildings     # {id: {"coordinates": [x, y, z, ...], "indices": [...]}}, metres from the SW corner

client = InfraredClient()                                  # reads INFRARED_API_KEY
request = SvfModelRequest(analysis_type=AnalysesName.sky_view_factors)
print(client.preview_area(polygon, payload=request).would_bill_jobs, "job(s)")   # price first
result = client.run_area_and_wait(request, polygon, buildings=buildings)
grid = result.physical_grid()                              # real values, NaN = no value
```

TypeScript: [typescript/quickstart](references/typescript/quickstart.md).

## Models

One job is one 512 m tile for one analysis. The price can change: `preview_area` shows it.

| Question | Analysis (unit) | Status | Tokens per job | Page |
|---|---|---|---|---|
| How fast is the wind? | `wind-speed` (m/s) | | 10 | [01](references/analyses/01-wind-speed.md) |
| Is the wind comfortable? | `pedestrian-wind-comfort` (Lawson class) | | 50 | [02](references/analyses/02-pedestrian-wind-comfort.md) |
| Daylight, sun hours | `daylight-availability` (%), `direct-sun-hours` (h) | | 10 | [03](references/analyses/03-daylight-availability.md), [04](references/analyses/04-direct-sun-hours.md) |
| Open sky, solar energy | `sky-view-factors` (%), `solar-radiation` (kWh/m2) | | 10 | [05](references/analyses/05-sky-view-factors.md), [06](references/analyses/06-solar-radiation.md) |
| How does it feel outside? | `thermal-comfort-index` UTCI (C), `thermal-comfort-statistics` (%) | | 10 (50 with `advanced-wind`) | [07](references/analyses/07-thermal-comfort-utci.md), [08](references/analyses/08-thermal-comfort-statistics.md) |
| What does each facade see? | `view-out` (% of view) | Beta | 5 | [13](references/analyses/13-view-out.md) |
| Daylight in a room | `daylight-factor` (%) | Beta | 10 | [10](references/analyses/10-interior-daylight-factor.md) |
| Heating and cooling need, heat wave, design loads | `energy-balance` (kWh/m2 a, C, W) | Validated against EnergyPlus | 10 | [12](references/analyses/12-interior-energy-balance.md) |

Interior models (daylight factor, energy balance) are for API and SDK users. The web platform
does not offer them yet. Sensors on facades, roofs and own points: [09](references/analyses/09-facade-terrain.md).
Terrain and far shade: [11](references/analyses/11-terrain-and-context.md). Time windows: [03-time-period](references/03-time-period.md).

## The saved city (SDK 1.3)

For a city that the user changes again and again, do not run the whole area each time. Use a
saved city: `client.project(...)`, `project.update(...)` once for the whole city (variant `live`),
then `project.update(variant=..., base="live", edits=[...])`. Only the tiles near the edit run and
are billed. `project.price(...)` is free. Reads (`stats`, `export_geotiff`, 3D Tiles, report pages)
are free. Read the docs pages "The saved city" and "Edit, compare, promote" first
(<https://infrared.city/docs/sdk/sdk.md>).

## What do you want to build?

| Goal | SDK | Go to |
|---|---|---|
| Grasshopper or Rhino component | Python in Rhino 8 | [grasshopper](references/recipes/grasshopper.md), [geometry and drawing](references/recipes/grasshopper-geometry-and-drawing.md), [pitfalls](references/recipes/grasshopper-pitfalls.md) |
| Analysis, study or notebook | Python | [python/quickstart](references/python/quickstart.md), [own-data](references/python/own-data.md), [weather-and-time](references/python/weather-and-time.md), [surfaces-and-sensors](references/python/surfaces-and-sensors.md), [interior](references/python/interior.md), [errors-and-retries](references/python/errors-and-retries.md) |
| Web app for yourself (map, 3D facades) | TypeScript in the browser | [typescript/quickstart](references/typescript/quickstart.md), [map-grid](references/typescript/map-grid.md), [facades-3d](references/typescript/facades-3d.md), [facades-sampling](references/typescript/facades-sampling.md), [threads-and-workers](references/typescript/threads-and-workers.md) |
| Web app for many users (sign-in, secret key) | TypeScript + Cloudflare Worker proxy | [cloudflare-proxy](references/typescript/cloudflare-proxy.md), [persistence-and-users](references/recipes/persistence-and-users.md) |
| High-throughput backend (many sites, queue) | Python service | [python-fastapi-app](references/recipes/python-fastapi-app.md), [async-and-jobs](references/async-and-jobs.md), [throughput-and-limits](references/throughput-and-limits.md) |
| SketchUp, Blender or other CAD | Ruby or Python, same API | [sketchup-plugin](references/recipes/sketchup-plugin.md), [blender](references/recipes/blender.md) |
| Upload your own data to the platform (no code) | none | [platform-byo-upload](references/platform-byo-upload.md) |

Every app: [building-fast-apps](references/building-fast-apps.md) for speed,
[rendering-results-well](references/recipes/rendering-results-well.md) for colour scales.

## More references

- Inputs: [byo-inputs](references/byo-inputs.md), [shaping-data](references/shaping-data.md), [geospatial-crs](references/geospatial-crs.md), [geometry-pitfalls](references/geometry-pitfalls.md).
- Results: [grid-conventions](references/interpretation/grid-conventions.md), [wind](references/interpretation/wind-results.md), [solar](references/interpretation/solar-results.md), [thermal](references/interpretation/thermal-results.md), [facade results on your model](references/surface-results-integration.md).
- Ideas: [hackathon-tools](references/recipes/hackathon-tools.md). Cookbook notebooks `00` to `09`: [`cookbook/`](https://github.com/Infrared-city/infrared-skills/tree/main/cookbook).

## Docs for agents

- Guide: <https://infrared.city/docs/sdk/>. The whole guide as one file: <https://infrared.city/docs/sdk/sdk.md>.
- Page index: <https://infrared.city/docs/sdk/llms.txt>. Each page is Markdown too: add `index.md` to its URL.

End of task: read [reflection-and-feedback](references/reflection-and-feedback.md) once.
