---
name: use-infrared
description: Runs Infrared urban microclimate and building simulations (wind, pedestrian wind comfort, solar radiation, sun hours, daylight, sky view factor, UTCI, comfort statistics, interior daylight factor, energy balance) from Python (`pip install infrared-sdk`) or TypeScript (`npm install @infrared-city/infrared-sdk`), reads the results, and plans the app around them: studies, design options, climate scenarios, results layout. Covers the saved city (variants, pay only for changed tiles), platform file exchange, and host pages for Bentley iTwin, Grasshopper and Rhino, SketchUp and Blender. Use when the user mentions Infrared, infrared-sdk, urban microclimate, wind, Lawson, sun hours, daylight, SVF, UTCI, thermal comfort, overheating, facade or roof analysis; builds or designs a climate or building-performance app, dashboard or plugin; integrates results into iTwin, an iModel or another BIM or CAD host; or exchanges GeoJSON, OBJ, EPW or GeoTIFF with Infrared.
allowed-tools: Bash(pip:*), Bash(uv:*), Bash(python:*), Bash(python3:*), Bash(npm:*), Bash(node:*), Bash(curl:*)
license: Apache-2.0
---

# Use Infrared

Infrared simulates urban microclimate and building performance. This page
routes you to the right reference. Read the page for your task before you
write SDK calls; the API is not stable enough to write from memory.

**First:** read [essentials](references/essentials.md) (coordinates, inputs,
tiles, cost and the traps that do not raise errors). Check the installed SDK
version against [versions-and-preview](references/versions-and-preview.md);
items marked **1.3** or **(preview)** need SDK 1.3.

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

## Which analysis?

| Question | Analysis | Page |
|---|---|---|
| How fast is the wind? Comfortable for people? | `wind-speed`, `pedestrian-wind-comfort` | [01](references/analyses/01-wind-speed.md), [02](references/analyses/02-pedestrian-wind-comfort.md) |
| Daylight? Hours of direct sun? | `daylight-availability`, `direct-sun-hours` | [03](references/analyses/03-daylight-availability.md), [04](references/analyses/04-direct-sun-hours.md) |
| Open sky? Solar energy? | `sky-view-factors`, `solar-radiation` | [05](references/analyses/05-sky-view-factors.md), [06](references/analyses/06-solar-radiation.md) |
| How does it feel outside, for how long? | `thermal-comfort-index` (UTCI), `thermal-comfort-statistics` | [07](references/analyses/07-thermal-comfort-utci.md), [08](references/analyses/08-thermal-comfort-statistics.md) |
| Facades, roofs, terrain, far shade | sensors and context | [09](references/analyses/09-facade-terrain.md), [11](references/analyses/11-terrain-and-context.md) |
| Daylight in a room? Room temperature, heating and cooling? | `daylight-factor`, `energy-balance` | [10](references/analyses/10-interior-daylight-factor.md), [12](references/analyses/12-interior-energy-balance.md) |

All inputs by analysis: [analyses-at-a-glance](references/analyses-at-a-glance.md).

## Docs and examples

- SDK guide: <https://infrared.city/docs/sdk/> (one file: <https://infrared.city/docs/sdk/sdk.md>, index: <https://infrared.city/docs/sdk/llms.txt>).
- Cookbook: notebooks, scripts and apps in [`cookbook/`](https://github.com/Infrared-city/infrared-skills/tree/main/cookbook).
- When you finish, [reflection-and-feedback](references/reflection-and-feedback.md) asks what in this skill helped or was missing.
