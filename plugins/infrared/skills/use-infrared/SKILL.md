---
name: use-infrared
description: Runs Infrared urban microclimate and building simulations (wind, pedestrian wind comfort, solar radiation, sun hours, daylight, sky view factor, UTCI, comfort statistics, interior daylight factor, energy balance) from Python (`pip install infrared-sdk`) or TypeScript (`npm install @infrared-city/infrared-sdk`), reads the results, and plans the app around them: studies, design options, climate scenarios, results layout. Covers the saved city (variants, pay only for changed tiles), platform file exchange, and host pages for Bentley iTwin, Grasshopper and Rhino, SketchUp and Blender. Use when the user mentions Infrared, infrared-sdk, urban microclimate, wind, Lawson, sun hours, daylight, SVF, UTCI, thermal comfort, overheating, facade or roof analysis; builds or designs a climate or building-performance app, dashboard or plugin; integrates results into iTwin, an iModel or another BIM or CAD host; or exchanges GeoJSON, OBJ, EPW or GeoTIFF with Infrared.
allowed-tools: Bash(pip:*), Bash(uv:*), Bash(python:*), Bash(python3:*), Bash(npm:*), Bash(node:*), Bash(curl:*)
license: Apache-2.0
---

# Use Infrared

## What Infrared is

Infrared City is a climate intelligence layer for the built environment.
It simulates how wind, sun, heat, daylight and energy behave around and
inside buildings, for any site, on demand, through one API. You bring the
geometry (or use public data); Infrared returns maps on the ground, values
on facades and roofs, and results per room.

- **SDK** in Python (`pip install infrared-sdk`) and TypeScript
  (`npm install @infrared-city/infrared-sdk`). Large areas are cut into
  512 m tiles and merged for you.
- **Saved city (1.3):** a project with design variants; an edit re-runs
  only the changed tiles.
- **Platform** at <https://platform.infrared.city> for upload and viewing
  without code. Billing is in tokens: one job is one tile for one analysis.

## Simulations

| Analysis | Answers | Unit | Where |
|---|---|---|---|
| `wind-speed` | How fast is the wind for a direction? | m/s | Ground |
| `pedestrian-wind-comfort` | Is the wind comfortable over a year (Lawson)? | class | Ground |
| `direct-sun-hours` | How many hours of direct sun? | h | Ground, facades |
| `daylight-availability` | How much of the window has daylight? | % | Ground, facades |
| `sky-view-factors` | How open is the sky? | % | Ground, facades |
| `solar-radiation` | How much solar energy arrives? | kWh/m² | Ground, facades, roofs |
| `thermal-comfort-index` | How does it feel outside (UTCI)? | °C | Ground |
| `thermal-comfort-statistics` | For how long is it comfortable, hot or cold? | % of time | Ground |
| `daylight-factor` (beta) | Daylight in a room under an overcast sky | % | Rooms |
| `energy-balance` (beta) | Room temperature, heating and cooling need | °C, kWh | Rooms |

3D wind fields and flood depth are available as beta services on request.
Inputs per analysis: [analyses-at-a-glance](references/analyses-at-a-glance.md).
One page per analysis in `references/analyses/` (01–12).

## Always read first

1. [essentials](references/essentials.md): coordinates, inputs, tiles,
   cost and the traps that do not raise an error. A frame mistake still
   runs and bills, and puts a plausible result in the wrong place.
2. [versions-and-preview](references/versions-and-preview.md): items
   marked **1.3** or **(preview)** need SDK 1.3.
3. The page for your task (table below). The API changes between versions,
   so code from memory tends to be wrong.

## Preflight before a paid run

```
- [ ] SDK version checked; preview features only on 1.3
- [ ] Key in INFRARED_API_KEY, not in code, logs or the frontend
- [ ] Polygon in [lon, lat]; meshes in metres, z up, from the SW corner
- [ ] Inputs overlaid on a map or the model and looked at
- [ ] Weather given for UTCI, comfort statistics and solar radiation
- [ ] Time window right (no night hours for sun hours; local time)
- [ ] Price previewed; cap set near 1.2 x the exact price
- [ ] After the run: result.warnings read, values plausible, picture looked at
```

## What do you want to do?

| Task | Read |
|---|---|
| Plan an app for people: users, studies, design options, scenarios, results layout | [app-design](references/app-design.md) |
| First script or notebook | [python/quickstart](references/python/quickstart.md), [typescript/quickstart](references/typescript/quickstart.md), [run-model](references/run-model.md) |
| Your own buildings, trees, ground, terrain | [byo-inputs](references/byo-inputs.md), [shaping-data](references/shaping-data.md), [geospatial-crs](references/geospatial-crs.md), [geometry-pitfalls](references/geometry-pitfalls.md) |
| Weather, time windows, sensors, interiors | [03-time-period](references/03-time-period.md), [python/weather-and-time](references/python/weather-and-time.md), [python/surfaces-and-sensors](references/python/surfaces-and-sensors.md), [python/interior](references/python/interior.md) |
| Read and draw results | [interpretation/grid-conventions](references/interpretation/grid-conventions.md), [surface-results-integration](references/surface-results-integration.md), [rendering-results-well](references/recipes/rendering-results-well.md) |
| Design variants, saved city, compare | [saved-city](references/saved-city.md), [design-variants](references/design-variants.md), [compare-and-derive](references/recipes/compare-and-derive.md), [agent-workflow](references/agent-workflow.md) |
| Web app (map, 3D facades, many users) | [typescript/map-grid](references/typescript/map-grid.md), [typescript/facades-3d](references/typescript/facades-3d.md), [typescript/cloudflare-proxy](references/typescript/cloudflare-proxy.md), [persistence-and-users](references/recipes/persistence-and-users.md) |
| Backend service, many sites, speed | [python-fastapi-app](references/recipes/python-fastapi-app.md), [building-fast-apps](references/building-fast-apps.md), [async-and-jobs](references/async-and-jobs.md), [throughput-and-limits](references/throughput-and-limits.md) |
| A host platform | [Bentley iTwin and BIM hosts](references/platforms/itwin.md), [Grasshopper and Rhino](references/platforms/grasshopper.md), [SketchUp](references/platforms/sketchup-plugin.md), [Blender](references/platforms/blender.md) |
| Share results, report pages | [sharing-and-report-pages](references/sharing-and-report-pages.md) |
| Files for the Infrared platform (no code) | [platform-byo-upload](references/platform-byo-upload.md) |
| Warnings, errors, refusals | [warnings-and-refusals](references/warnings-and-refusals.md), [python/errors-and-retries](references/python/errors-and-retries.md) |

## Docs and examples

- SDK guide: <https://infrared.city/docs/sdk/> (one file: <https://infrared.city/docs/sdk/sdk.md>, index: <https://infrared.city/docs/sdk/llms.txt>).
- Cookbook: notebooks, scripts and apps in [`cookbook/`](https://github.com/Infrared-city/infrared-skills/tree/main/cookbook).
- When you finish, [reflection-and-feedback](references/reflection-and-feedback.md) asks what in this skill helped or was missing.
