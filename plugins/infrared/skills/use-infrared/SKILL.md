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
  Revit with Dynamo, Grasshopper, Rhino 8, SketchUp or Blender. Use when
  the user mentions Infrared City, infrared.city, infrared-sdk or
  exchanging GeoJSON, OBJ, EPW or GeoTIFF files with Infrared.
allowed-tools: Bash(pip:*), Bash(uv:*), Bash(python:*), Bash(python3:*), Bash(npm:*), Bash(node:*), Bash(curl:*)
license: Apache-2.0
---

# Use Infrared

**Contents**

- [What Infrared is](#what-infrared-is) · [Install and key](#install-and-key) · [Simulations](#simulations) · [Tasks](#what-do-you-want-to-do) · [Examples](#docs-and-examples)

## What Infrared is

Infrared City is a climate intelligence layer for the built environment.
It lets developers and AI agents add climate simulation to their own tools.
Give it a site model. Use your own geometry or public data. It
returns maps on the ground, values on facades and roofs, or results for
single rooms.

The [SDK](references/sdk-overview.md) splits a site into tiles and joins the results.
A [saved city](references/saved-city.md) keeps design variants and updates the tiles that an edit affects.

## Install and key

Get a key and check tokens on the [platform](https://platform.infrared.city/dashboard?tab=subscription).
Set `INFRARED_API_KEY` in the process that runs the SDK.
Keep it out of browsers and logs. Anyone with the key can spend tokens.
The default API base URL is `https://api.infrared.city/v2`.
If Infrared supplies another endpoint, set `INFRARED_BASE_URL` to that exact URL.
Do not add `/v2` to a custom root.

### Preview install

Use the SDK 1.3 preview in your project environment. Choose one package.
For npm, set `GITHUB_TOKEN` with package read access. Put these literal lines in the project `.npmrc`.

```ini
@infrared-city:registry=https://npm.pkg.github.com
//npm.pkg.github.com/:_authToken=${GITHUB_TOKEN}
```

```bash
# Python 3.9+ with optional public data (the cookbook needs 3.11+)
python -m pip install --pre -i https://test.pypi.org/simple/ --extra-index-url https://pypi.org/simple/ "infrared-sdk[geodata]==1.3.0rc4"
# Or use uv in an environment without pip
uv pip install --index https://test.pypi.org/simple/ --index https://pypi.org/simple/ --index-strategy unsafe-best-match "infrared-sdk[geodata]==1.3.0rc4"
# Node.js 18+ (npm init -y in an empty project)
npm install @infrared-city/infrared-sdk@1.3.0-next.4
# For public buildings and other Parquet data
npm install hyparquet hyparquet-compressors
```

Check the installed package in the host with `python -m pip show infrared-sdk`
or `npm ls @infrared-city/infrared-sdk`. See [migration](references/sdk-overview.md#migration).

## Simulations

| Analysis | Answers | Unit | Where | Page |
|---|---|---|---|---|
| `wind-speed` | How fast is the wind for each direction? | m/s | Ground | [wind](references/analyses/wind.md#wind-speed) |
| `pedestrian-wind-comfort` | Is the wind comfortable over a year (Lawson)? | class | Ground | [wind](references/analyses/wind.md#pedestrian-wind-comfort) |
| `daylight-availability` | What share of the selected time has enough daylight? | % | Ground, facades, roofs, points | [sun-and-solar](references/analyses/sun-and-solar.md#daylight-availability) |
| `direct-sun-hours` | How many hours of direct sun? | h | Ground, facades, roofs, points | [sun-and-solar](references/analyses/sun-and-solar.md#direct-sun-hours) |
| `sky-view-factors` | How open is the sky? | % | Ground, facades, roofs, points | [sun-and-solar](references/analyses/sun-and-solar.md#sky-view-factor) |
| `solar-radiation` | How much energy arrives? What is the PV yield? | kWh/m², kWh per panel | Ground, facades, roofs, points, panels | [sun-and-solar](references/analyses/sun-and-solar.md#solar-radiation) |
| `thermal-comfort-index` | How does it feel outside (UTCI)? | °C | Ground | [heat](references/analyses/heat.md#thermal-comfort-index) |
| `thermal-comfort-statistics` | For how long is it comfortable, hot or cold? | % of time | Ground | [heat](references/analyses/heat.md#thermal-comfort-statistics) |
| `daylight-factor` (beta) | Daylight in a room under an overcast sky | % | Rooms, points, flat surfaces | [interior](references/analyses/interior.md#daylight-factor) |
| `energy-balance` (beta) | Heating and cooling need or hourly room temperatures in a heat wave | kWh/m² per year (need), °C (heat-wave rooms) | Zones, buildings | [interior](references/analyses/interior.md#energy-balance) |
| `view-out` (experimental) | What can you see from each facade? | % of the view (median distance in m with composition) | Facades | [sun-and-solar](references/analyses/sun-and-solar.md#view-out) |
| `wall-surface-temperature` (experimental) | How hot are the walls and how does the street feel? | °C | Walls, ground | [heat](references/analyses/heat.md#wall-surface-temperature) |

Use the results to screen designs. Certification requires a separate assessment.
Beta and experimental models can change in a minor release.

## What do you want to do?

| Task | Read |
|---|---|
| Run a first example | [Python](references/python/quickstart.md#client) or [TypeScript](references/typescript/quickstart.md#client) |
| Find code by task | [Python reference](references/python/reference.md#contents) or [TypeScript reference](references/typescript/reference.md#contents) |
| Choose data | [Sources](references/inputs.md#data-sources), [layer table](references/inputs.md#which-analysis-uses-which-layer), [LiDAR](references/inputs.md#lidar), [terrain](references/inputs.md#terrain-and-far-context) |
| Check the CRS or reproject a site | [Coordinates](references/inputs.md#coordinates-and-crs), [GIS and CAD](references/inputs.md#convert-gis-and-cad-data) |
| Find mesh errors or dark facades | [Mesh checks](references/inputs.md#buildings-and-mesh-checks), [overlapping solids](references/inputs.md#how-sensors-and-solids-interact) |
| Upload GeoJSON or OBJ in a browser | [Platform browser uploads](references/inputs.md#platform-browser-uploads) |
| Choose sensors or weather | [Sensors](references/inputs.md#sensors), [weather and time](references/inputs.md#weather-and-time-periods) |
| Plan a run or limit tokens | [Choose a call](references/sdk-overview.md#choose-a-call), [estimates and limits](references/sdk-overview.md#estimates-and-limits) |
| Receive webhooks | [Events](references/sdk-overview.md#webhooks), [Python](references/python/reference.md#webhooks), [TypeScript](references/typescript/reference.md#webhooks) |
| Handle errors and retries | [Recovery](references/sdk-overview.md#errors-and-recovery), [resume jobs](references/sdk-overview.md#save-and-resume), [warnings](references/sdk-overview.md#warnings) |
| Draw ground, facade or room results | [Ground grids](references/results.md#ground-grids), [render buffers](references/results.md#render-buffers), [rooms](references/results.md#rooms-and-points) |
| Draw results in iTwin | [Setup](references/platforms/itwin.md#setup), [draw results](references/platforms/itwin.md#draw-results), [check results](references/platforms/itwin.md#check-results) |
| Draw results in Revit with Dynamo | [Setup](references/platforms/revit-dynamo.md#setup), [draw results](references/platforms/revit-dynamo.md#draw-results), [check results](references/platforms/revit-dynamo.md#check-results) |
| Draw results in Grasshopper | [Setup](references/platforms/grasshopper.md#setup), [draw results](references/platforms/grasshopper.md#draw-results), [check results](references/platforms/grasshopper.md#check-results) |
| Draw results in Rhino | [Setup](references/platforms/rhino.md#setup), [draw results](references/platforms/rhino.md#draw-results), [check results](references/platforms/rhino.md#check-results) |
| Draw results in SketchUp | [Setup](references/platforms/sketchup.md#setup), [draw results](references/platforms/sketchup.md#draw-results), [check results](references/platforms/sketchup.md#check-results) |
| Draw results in Blender | [Setup](references/platforms/blender.md#setup), [draw results](references/platforms/blender.md#draw-results), [check results](references/platforms/blender.md#check-results) |
| Export GeoTIFF, PNG or GLB | [Run results](references/results.md#export), [saved layers](references/saved-city.md#read-and-export) |
| Set colours and legends | [Shared scales](references/results.md#legends-and-colour-scales), [saved legends](references/saved-city.md#read-the-legend) |
| Compare options | [Design variants](references/inputs.md#design-variants), [compare maps](references/results.md#compare-designs), [compare sub-areas](references/saved-city.md#compare-sub-areas) |
| Save or edit a city | [Build](references/saved-city.md#build-the-city), [edit](references/saved-city.md#edit-a-design), [recover](references/saved-city.md#recover-a-save) |
| Import a run with `take_over` or `takeOver` | [Import a finished run](references/saved-city.md#import-a-finished-run) |
| Build an app | [Workflow](references/architecture-patterns.md#workflow), [backend and proxy](references/architecture-patterns.md#choose-where-to-run-the-sdk), [browser setup](references/architecture-patterns.md#browser-drawing) |
| Share a report or build a viewer | [Reports](references/saved-city.md#create-a-report-page), [access](references/saved-city.md#give-read-access), [viewer](references/saved-city.md#build-your-own-viewer) |
| Make a fast CesiumJS viewer for a saved city | [Fast viewer recipe](references/recipes/fast-saved-city-cesium-viewer.md) |

Draw the inputs together. Check the site, units, north, heights, layers and time.
After the run, read the warnings. Check the map against the model before you report numbers.

## Docs and examples

- SDK guide: <https://infrared.city/docs/sdk/> (one file: <https://infrared.city/docs/sdk/sdk.md>, index: <https://infrared.city/docs/sdk/llms.txt>).
- Cookbook: notebooks, scripts and apps in [`cookbook/`](https://github.com/Infrared-city/infrared-skills/tree/sdk-1.3-preview/cookbook).
