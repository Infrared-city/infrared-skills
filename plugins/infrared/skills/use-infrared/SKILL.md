---
name: use-infrared
description: >-
  Runs urban climate and building simulations with the Infrared SDK in Python
  or TypeScript and reads the results: wind, pedestrian wind comfort, sun
  hours, daylight, sky view, solar radiation, UTCI thermal comfort, interior
  daylight and energy. Also plans the app around the results (studies, design
  options, climate scenarios, results layout) and adds them to hosts such as
  Bentley iTwin, Grasshopper and Rhino, SketchUp or Blender. Use when the user
  mentions Infrared or infrared-sdk, an urban microclimate, wind, sun, daylight,
  heat stress, overheating or energy question, builds a climate or
  building-performance app, dashboard or plugin, or exchanges GeoJSON, OBJ,
  EPW or GeoTIFF files with Infrared.
allowed-tools: Bash(pip:*), Bash(uv:*), Bash(python:*), Bash(python3:*), Bash(npm:*), Bash(node:*), Bash(curl:*)
license: Apache-2.0
---

# Use Infrared

## What Infrared is

Infrared City is a climate intelligence layer for the built environment.
It lets developers and AI agents add climate simulation to their own tools.
Give it a site model (your own geometry, or public data as a fallback); it
returns maps on the ground, values on facades and roofs, or results for
single rooms.

- **SDK** in Python (`pip install infrared-sdk`) and TypeScript
  (`npm install @infrared-city/infrared-sdk`). It cuts large areas into
  tiles, sends the jobs, and merges the results.
- **Saved city (1.3 preview):** a project with design variants; an edit
  re-runs only what changed.
- **Platform** at <https://platform.infrared.city>: upload and view
  without code, and manage the API key and tokens.

## Simulations

| Analysis | Answers | Unit | Where | Page |
|---|---|---|---|---|
| `wind-speed` | How fast is the wind for each direction? | m/s | Ground | [01](references/analyses/01-wind-speed.md) |
| `pedestrian-wind-comfort` | Is the wind comfortable over a year (Lawson)? | class | Ground | [02](references/analyses/02-pedestrian-wind-comfort.md) |
| `daylight-availability` | What share of the selected time has enough daylight? | % | Ground, facades, roofs | [03](references/analyses/03-daylight-availability.md) |
| `direct-sun-hours` | How many hours of direct sun? | h | Ground, facades, roofs | [04](references/analyses/04-direct-sun-hours.md) |
| `sky-view-factors` | How open is the sky? | % | Ground, facades, roofs | [05](references/analyses/05-sky-view-factors.md) |
| `solar-radiation` | How much solar energy arrives? | kWh/m² | Ground, facades, roofs | [06](references/analyses/06-solar-radiation.md) |
| `thermal-comfort-index` | How does it feel outside (UTCI)? | °C | Ground | [07](references/analyses/07-thermal-comfort-utci.md) |
| `thermal-comfort-statistics` | For how long is it comfortable, hot or cold? | % of time | Ground | [08](references/analyses/08-thermal-comfort-statistics.md) |
| `daylight-factor` (beta) | Daylight in a room under an overcast sky | % | Rooms | [10](references/analyses/10-interior-daylight-factor.md) |
| `energy-balance` (beta) | Heating and cooling need; with 1.3, hourly room temperatures for a heat wave | kWh, °C | Rooms | [12](references/analyses/12-interior-energy-balance.md) |

Sensors on facades, roofs and terrain: [09](references/analyses/09-facade-terrain.md).
Terrain and far shade: [11](references/analyses/11-terrain-and-context.md).
Inputs per analysis: [analyses-at-a-glance](references/analyses-at-a-glance.md).
What a designer can change and what it moves (geometry, trees, materials,
installations, rooms, heat-wave operations, weather and settings):
[design-parameters](references/design-parameters.md).
Infrared also runs 3D wind fields and flood depth as beta services; ask
Infrared for access.

## Read first

- Before any simulation: [essentials](references/essentials.md). It covers
  coordinates, inputs, tiles and cost, and the mistakes that still run and
  bill but give a wrong result.
- When you use anything marked **1.3** or **(preview)**:
  [versions-and-preview](references/versions-and-preview.md).
- Then the page for your task below. The API changes between versions;
  the pages are more reliable than memory.

## Preflight before a paid run

```
- [ ] SDK version checked; 1.3 features only on a 1.3 build
- [ ] API key in INFRARED_API_KEY, not in code, files, logs or a frontend
- [ ] Polygon in [lon, lat]; meshes in metres, z up, origin at the SW corner
- [ ] Inputs drawn on a map or the model and looked at
- [ ] Weather: a time window and weather for UTCI, comfort statistics and
      solar radiation; hourly wind for pedestrian wind comfort; a full year
      for energy balance
- [ ] UTCI: trees and ground materials given (without them the map is flat)
- [ ] Sun hours: the window covers daylight hours only
- [ ] Cost previewed with the same inputs and checked against the budget
      (1.3: set max_tokens near 1.2 x the exact price)
```

After the run: read `result.warnings`, check that the values are plausible
and look at a picture of the result before you report numbers.

## What do you want to do?

| Task | Read |
|---|---|
| Plan an app for people: users, studies, design options, scenarios, results layout | [app-design](references/app-design.md) |
| First script or notebook | [python/quickstart](references/python/quickstart.md), [typescript/quickstart](references/typescript/quickstart.md), [run-model](references/run-model.md) |
| Your own buildings, trees, ground, terrain | [byo-inputs](references/byo-inputs.md), [shaping-data](references/shaping-data.md), [geospatial-crs](references/geospatial-crs.md), [geometry-pitfalls](references/geometry-pitfalls.md) |
| Weather, time windows, sensors | [03-time-period](references/03-time-period.md), [python/weather-and-time](references/python/weather-and-time.md), [python/surfaces-and-sensors](references/python/surfaces-and-sensors.md) |
| Rooms: daylight, energy, overheating | [12](references/analyses/12-interior-energy-balance.md), [10](references/analyses/10-interior-daylight-factor.md), [python/interior](references/python/interior.md) |
| Read and draw results | [interpretation/grid-conventions](references/interpretation/grid-conventions.md), [surface-results-integration](references/surface-results-integration.md), [rendering-results-well](references/recipes/rendering-results-well.md) |
| Design variants, saved city, compare | [saved-city](references/saved-city.md), [design-variants](references/design-variants.md), [compare-and-derive](references/recipes/compare-and-derive.md), [agent-workflow](references/agent-workflow.md) |
| Web app (map, 3D facades, many users) | [typescript/map-grid](references/typescript/map-grid.md), [typescript/facades-3d](references/typescript/facades-3d.md), [typescript/cloudflare-proxy](references/typescript/cloudflare-proxy.md), [persistence-and-users](references/recipes/persistence-and-users.md) |
| Backend service, many sites, speed | [python-fastapi-app](references/recipes/python-fastapi-app.md), [building-fast-apps](references/building-fast-apps.md), [async-and-jobs](references/async-and-jobs.md), [throughput-and-limits](references/throughput-and-limits.md), [typescript/threads-and-workers](references/typescript/threads-and-workers.md) |
| A host platform | [Bentley iTwin and BIM hosts](references/platforms/itwin.md), Grasshopper and Rhino ([start](references/platforms/grasshopper.md), [geometry](references/platforms/grasshopper-geometry-and-drawing.md), [pitfalls](references/platforms/grasshopper-pitfalls.md)), [SketchUp](references/platforms/sketchup-plugin.md), [Blender](references/platforms/blender.md) |
| Share results, report pages | [sharing-and-report-pages](references/sharing-and-report-pages.md) |
| Files for the Infrared platform (no code) | [platform-byo-upload](references/platform-byo-upload.md) |
| Warnings, errors, refusals | [warnings-and-refusals](references/warnings-and-refusals.md), [python/errors-and-retries](references/python/errors-and-retries.md) |

## Docs and examples

- SDK guide: <https://infrared.city/docs/sdk/> (one file: <https://infrared.city/docs/sdk/sdk.md>, index: <https://infrared.city/docs/sdk/llms.txt>).
- Cookbook: notebooks, scripts and apps in [`cookbook/`](https://github.com/Infrared-city/infrared-skills/tree/main/cookbook).
- When you finish, [reflection-and-feedback](references/reflection-and-feedback.md) asks what in this skill helped or was missing.
