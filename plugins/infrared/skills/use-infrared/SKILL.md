---
name: use-infrared
description: >-
  Run urban climate and building simulations with the Infrared SDK in Python
  or TypeScript. Use for wind, pedestrian wind comfort (Lawson/PWC), sun
  hours, daylight, sky view factor (SVF), solar radiation, PV yield, view-out,
  wall surface temperature, UTCI, heat stress, thermal comfort,
  overheating or energy use on a site or
  building model. Read ground maps, facade or roof results, room values
  and result legends. Edit a saved city and compare design variants.
  Plan a climate app, dashboard or plugin for the web, Bentley iTwin,
  Revit with Dynamo, Grasshopper, Rhino, SketchUp or Blender. Use when
  the user mentions Infrared City, infrared.city, infrared-sdk or
  exchanging GeoJSON, OBJ, EPW or GeoTIFF files with Infrared.
allowed-tools: Bash(pip:*), Bash(uv:*), Bash(python:*), Bash(python3:*), Bash(npm:*), Bash(node:*), Bash(curl:*)
license: Apache-2.0
---

# Use Infrared

## Contents

- [Infrared](#what-infrared-is) · [Simulations](#simulations) · [First steps](#read-first)
- [Preflight](#preflight-before-a-paid-run) · [Tasks](#what-do-you-want-to-do) · [Docs and examples](#docs-and-examples)

## What Infrared is

This skill follows the current SDK. For an older SDK, use the skill branch of that version in Infrared-city/infrared-skills.

Infrared City is a climate intelligence layer for the built environment.
It lets developers and AI agents add climate simulation to their own tools.
Give it a site model. Use your own geometry or public data. It
returns maps on the ground, values on facades and roofs, or results for
single rooms.

- The [SDK](references/install.md) for Python and TypeScript cuts large
  areas into tiles, sends the jobs and merges the results.
- A [saved city](references/saved-city.md) keeps design variants. An edit
  runs the affected tiles again.
- Go to **Platform** at <https://platform.infrared.city> to get the API key and see your tokens.

## Simulations

| Analysis | Answers | Unit | Where | Page |
|---|---|---|---|---|
| `wind-speed` | How fast is the wind for each direction? | m/s | Ground | [01](references/analyses/01-wind-speed.md) |
| `pedestrian-wind-comfort` | Is the wind comfortable over a year (Lawson)? | class | Ground | [02](references/analyses/02-pedestrian-wind-comfort.md) |
| `daylight-availability` | What share of the selected time has enough daylight? | % | Ground, facades, roofs, points | [03](references/analyses/03-daylight-availability.md) |
| `direct-sun-hours` | How many hours of direct sun? | h | Ground, facades, roofs, points | [04](references/analyses/04-direct-sun-hours.md) |
| `sky-view-factors` | How open is the sky? | % | Ground, facades, roofs, points | [05](references/analyses/05-sky-view-factors.md) |
| `solar-radiation` | How much energy arrives? What is the PV yield? | kWh/m², kWh per panel | Ground, facades, roofs, points, panels | [06](references/analyses/06-solar-radiation.md) |
| `thermal-comfort-index` | How does it feel outside (UTCI)? | °C | Ground | [07](references/analyses/07-thermal-comfort-utci.md) |
| `thermal-comfort-statistics` | For how long is it comfortable, hot or cold? | % of time | Ground | [08](references/analyses/08-thermal-comfort-statistics.md) |
| `daylight-factor` (beta) | Daylight in a room under an overcast sky | % | Rooms, points, flat surfaces | [10](references/analyses/10-interior-daylight-factor.md) |
| `energy-balance` (beta) | Heating and cooling need or hourly room temperatures in a heat wave | kWh/m² per year (need), °C (heat-wave rooms) | Zones | [12](references/analyses/12-interior-energy-balance.md) |
| `view-out` (experimental) | What can you see from each facade? | % of the view (median distance in m with composition) | Facades | [13](references/analyses/13-view-out.md) |
| `wall-surface-temperature` (experimental) | How hot are the walls and how does the street feel? | °C | Walls, ground | [14](references/analyses/14-wall-surface-temperature.md) |

See [09](references/analyses/09-facade-terrain.md) for surface sensors and [custom points](references/python/surfaces-and-sensors.md#your-own-sensor-points).
See [11](references/analyses/11-terrain-and-context.md) for terrain and distant shade.
Check [model inputs](references/analyses-at-a-glance.md) and
[which design changes affect each model](references/design-parameters.md).

## Read first

- Choose a model in the [SDK overview](references/sdk-overview.md).
  [Install and check the SDK](references/install.md) or read the
  [migration table](references/migrating.md).
- Before any simulation: [essentials](references/essentials.md). It covers
  coordinates, inputs, tiles and cost, and the mistakes that still run and
  bill but give a wrong result.
- Read the page for your task before you write the calls.

## Preflight before a paid run

```
- [ ] Check the installed package against the install page.
- [ ] Use the default (production) endpoint. Set INFRARED_BASE_URL only
      if Infrared gave you another endpoint.
- [ ] Keep INFRARED_API_KEY out of code, files, logs and the frontend.
- [ ] Use [lon, lat] and meshes in metres, z up, from the SW corner of the bounds.
- [ ] Draw the inputs together and check their positions.
- [ ] For UTCI and comfort statistics, give hourly weather (7 columns and rain).
      For wall temperature, use the UTCI inputs. For solar radiation, give
      direct and diffuse radiation. For pedestrian wind comfort, give hourly
      wind. For energy balance, give one full year of hourly weather.
- [ ] For UTCI, give trees, roof and ground materials. They change the result.
      The default physics level is advanced.
- [ ] Keep sun hours inside daylight hours. Night hours count as sun.
      The SDK refuses a window across midnight.
- [ ] Name a variant for saved-city edits.
- [ ] Call preview_area with payload= and the same layers, or project.price.
      Use exact=True for the plan. Set max_tokens within the budget.
- [ ] Read grid values with physical_grid() or areaGridValuesF32.
      Never read raw arrays. They can give plausible wrong values.
```

After the run: read `result.warnings`, check that the values are plausible
and look at a picture of the result before you report numbers.

## What do you want to do?

| Task | Read |
|---|---|
| Plan an app for people: users, studies, design options, scenarios, results layout | [app-design](references/app-design.md) |
| First script or notebook | [python/quickstart](references/python/quickstart.md), [typescript/quickstart](references/typescript/quickstart.md), [run-model](references/run-model.md) |
| Your own buildings, trees, ground, terrain | [byo-inputs](references/byo-inputs.md), [shaping-data](references/shaping-data.md), [geospatial-crs](references/geospatial-crs.md), [geometry-pitfalls](references/geometry-pitfalls.md) |
| Prepare a LiDAR point cloud for simulation | [LiDAR to site geometry](references/recipes/lidar.md) |
| Weather, time windows, sensors | [03-time-period](references/03-time-period.md), [python/weather-and-time](references/python/weather-and-time.md), [python/surfaces-and-sensors](references/python/surfaces-and-sensors.md) |
| Rooms: daylight, energy, overheating | [12](references/analyses/12-interior-energy-balance.md), [10](references/analyses/10-interior-daylight-factor.md), [python/interior](references/python/interior.md) |
| Interpret results | [Wind](references/interpretation/wind-results.md), [solar and daylight](references/interpretation/solar-results.md), [thermal comfort](references/interpretation/thermal-results.md) |
| Read and draw results | [interpretation/grid-conventions](references/interpretation/grid-conventions.md), [surface-results-integration](references/surface-results-integration.md), [rendering-results-well](references/recipes/rendering-results-well.md) |
| Design variants, saved city, compare | [saved-city](references/saved-city.md), [import a wind map](https://github.com/Infrared-city/infrared-skills/blob/main/cookbook/scripts/take_over_wind.py), [design-variants](references/design-variants.md), [compare-and-derive](references/recipes/compare-and-derive.md), [agent-workflow](references/agent-workflow.md) |
| Web app (map, 3D facades, many users) | [typescript/map-grid](references/typescript/map-grid.md), [typescript/facades-3d](references/typescript/facades-3d.md), [facades-sampling](references/typescript/facades-sampling.md), [typescript/cloudflare-proxy](references/typescript/cloudflare-proxy.md), [persistence-and-users](references/recipes/persistence-and-users.md) |
| Backend service, many sites, speed | [python-fastapi-app](references/recipes/python-fastapi-app.md), [building-fast-apps](references/building-fast-apps.md), [async-and-jobs](references/async-and-jobs.md), [throughput-and-limits](references/throughput-and-limits.md), [typescript/threads-and-workers](references/typescript/threads-and-workers.md) |
| A host platform | [Bentley iTwin and BIM hosts](references/platforms/itwin.md), [Revit with Dynamo](references/platforms/revit-dynamo.md), [Grasshopper](references/platforms/grasshopper.md), [Rhino selection](references/platforms/rhino.md), [SketchUp](references/platforms/sketchup-plugin.md), [Blender](references/platforms/blender.md) |
| Share results, report pages | [sharing-and-report-pages](references/sharing-and-report-pages.md) |
| Files for the Infrared platform (no code) | [platform-byo-upload](references/platform-byo-upload.md) |
| Warnings, errors, refusals | [warnings-and-refusals](references/warnings-and-refusals.md), [python/errors-and-retries](references/python/errors-and-retries.md) |

## Docs and examples

- SDK guide: <https://infrared.city/docs/sdk/> (one file: <https://infrared.city/docs/sdk/sdk.md>, index: <https://infrared.city/docs/sdk/llms.txt>).
- Cookbook: notebooks, scripts and apps in [`cookbook/`](https://github.com/Infrared-city/infrared-skills/tree/main/cookbook).
- If a step was missing or incorrect, offer an [optional feedback draft](references/reflection-and-feedback.md).
