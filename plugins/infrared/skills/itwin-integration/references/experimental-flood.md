# Experimental: flood service

> **Experimental.** This service is not part of the Infrared SDK. Access is on request from Infrared. The API and the outputs may change. Follow the service documentation you receive first. This page holds the rules we found when we drew its results in a BIM viewer.

Levels: **MUST** (with an ID from `SKILL.md`) breaks correctness. **SHOULD** is the pattern we found best. **MAY** is our choice.

## 1. What it computes

- A surface water flood model for one site: a rain event falls on the terrain and the model moves the water over time.
- Outputs: water depth at time steps (for example every 15 min), the maximum depth, the maximum speed, a flood extent, a velocity field and a time series. Flow lines can be drawn from the velocity.
- Drainage: by default no water leaves through sewers. The result is then a worst case. A drainage loss is an input you must source.
- It is a model of where water collects. It is not a validated depth forecast (section 6).

## 2. Flow of a call

1. Send the request: window, buildings, ground materials, terrain and the rain event. You get a `call_id`.
2. Poll the job. Do not retry on your own after a failure: show the error.
3. Read the result manifest and let the display follow it (kinds, units, times). Do not hard-code the time steps.
4. Download the files you keep. The service keeps them for a few days only.
5. The token stays in the backend (**M6**). Send an explicit `User-Agent` on every request.

## 3. The request

- **MUST M9** The window origin is the CENTRE of the window.
- **MUST M13** Every building is ONE closed manifold mesh (roofs included, no overlapping shells in one entry). The solids are burned into the terrain as obstacles. Make thin sheets into watertight cell solids of the model's cell size, as in `experimental-3d-wind.md` section 3.
- **SHOULD** Window: cover the whole site box plus a margin. The service has a minimum size and a maximum size (read the catalogue). The model cell size is about 2 m.
- **Rain:** send a hyetograph (pairs of minute and mm/h). The last point must come before the run duration. A design rain comes from a source you can name (a local drainage code or station data). **MUST M18** Do not invent intensities. A rain with no source cannot run: the UI says "rain data not loaded" and has no Run button.
- Ground materials (roughness and losses) come from the ground polygons of the site (`translator.md`).
- **MUST M14** Terrain: a bare-earth DEM, in a PROJECTED CRS in metres (for example a UTM zone). A geographic CRS such as EPSG 4326 is refused (HTTP 422). The DEM must cover the whole domain plus a margin (about 40 m wider than the window worked). Otherwise the service refuses with "cells have no data".
  - The service default (`dem: "auto"`) is a coarse global surface model (about 30 m). It gave single deep pits that are most likely terrain artefacts (the cause is inferred). Roofs and trees in a surface model look like walls to water.
  - Your own DEM (from the model terrain and an open bare-earth set) is better, but ours also had trenches at edges that looked like DEM faults. Neither is validated.
  - Pass your DEM with a pre-signed upload from the service, then give its URL and EPSG in the request. Write the GeoTIFF bytes yourself and check them with the service (the npm `geotiff` package crashed the SDK worker).
- **SHOULD** Show which terrain the run used, taken from the run's request (`auto` = service model, own = your terrain), not from a setting that can change after the run.

## 4. Converting results

- Depth per step and the maximum are ground rasters. Cut them into coloured tiles with the legend and drape them on the site (`visualisation.md` section 1).
- **SHOULD** Make building cells (no data) stay empty with a crisp edge.
- Put the time steps on the time dock: a step strip, play loops over the steps, plus a "Max" cell as its own layer. Take the steps from the manifest.
- Flow lines from the velocity: optional. Draw them as for wind (`experimental-3d-wind.md` section 4).
- Keep the values file and the legend on the original grid. Upsampling is for the picture only.

## 5. Drawing

- **MAY** Calm, semi-transparent blue. Colour and opacity grow with depth (stops at 0.05, 0.15, 0.3, 0.5 and 1.0 m, light to dark).
- **MAY** Dry cells (under 5 cm) are fully transparent with a soft 5 to 10 cm fade. Upsample the depth bilinearly over the wet neighbours (2 or 3 times) before you colour it so there are no stair steps. Do this in a worker.

## 6. Card honesty

- **MUST M19** Say that no drainage is a worst case (when the loss is zero). Name the rain event and its source.
- Name the terrain source from the run (section 3).
- **MUST M19** Take the headline from the site box, not from a single cell. Flag single-cell pits: a depth of metres on a flat plaza is a terrain artefact until you prove it is not.
- **MUST M19** Do not print a depth as a result until the terrain is validated. Say "where water collects", not "how deep".
- Look at a map of the max depth over the model and over a satellite image before you claim a result (**M20**).

## 7. Approval and cost

- **MUST M5** A run needs a per-case approval, as for 3D wind (`experimental-3d-wind.md` section 7). Return `needs_approval` until the user confirms. Check the separate service budget before submission. An AI agent never holds an approval.
- Real calls run only when the feature is on in your backend. The service has a daily start limit.

## 8. Missing inputs

Drainage networks, canal sections and tide boundaries are usually not open data. Flood results need them for a true depth. Say what is missing on the card.

## 9. Traps we met (trap, why, do this)

| Trap | Why | Do this |
|---|---|---|
| HTTP 422 "must be a projected CRS in metres". | A geographic CRS (EPSG 4326) is refused. | Resample your DEM into a UTM zone for the site. |
| The service refuses the DEM: "cells have no data". | The DEM does not cover the whole domain. | Cover the domain plus a margin (about 40 m wider than the window). |
| Deep single-cell pits (several metres) in the result. | The default terrain is a coarse global surface model (about 30 m). Roofs and trees act as walls. | Send your own bare-earth DEM. Treat any depth of metres on a flat plaza as an artefact until you prove it is not. |
| Your own DEM makes trenches at the site edge or river. | Deck tops, floors and cut-outs in the model become holes or walls in a grid. | Build the DEM at 1 m from the ground pieces (kerbs, planters keep their relief). Ignore deck tops. Check channel levels against survey data. Record each correction. Report any gaps in validation. |
| The GeoTIFF is rejected, or the worker crashes. | The npm `geotiff` package pulls a web-worker shim that crashes an SDK worker. | Write the minimal GeoTIFF bytes by hand (projected CRS tags, float pixels) and test them against the service. |
| A debug copy of the DEM leaks. | It holds the site terrain. | Write a debug copy only to an owner-only folder, off the main thread, or not at all. |
| The card names the wrong terrain. | The card read the study setting, which can change after the run. | Read the terrain from the run's own request (`auto` or own). A run with another terrain than the study asks for never takes the card. |
| The headline depth is a pit outside the site. | The grid is bigger than the site, so the maximum is somewhere else. | Count only cells inside the site box for the headline and the KPI. |
| A ponding chip sits on a terrain pit. | A terrain pit is not a ponding place. | Do not make a hotspot of a very deep, very small cell group. Cluster the hotspots ("N ponding spots"). |
| A deep pond bottom flattens a profile chart. | The axis range took the minimum. | Take the height range from the 2nd percentile of the ground. |
| The map shows a dry plaza as wet at the start. | Rain with no drainage collects everywhere. | State "no drainage, worst case" on the card. Do not call the numbers a forecast. |
| Time steps on the dock are wrong. | They were hard-coded. | Read the steps from the manifest. The dock reads each step and a "Max" cell last. |
| Flow lines hide the water. | Thick, bright lines. | Thin (1 to 2 px), light cyan-white lines. Put the speed in the opacity (about 0.55 to 0.9 at overview scale). |
| A restart of the host loses a running job. | The job id lived only in memory. | Save the job id at submit and resume polling after a restart. Mark a case with no id as lost. |
| "Not kept" shows for a result that exists. | An early read cached its null. | Never cache a miss. |
| A run starts by accident. | No gate. | Per-case approval. One job at a time. A daily start limit. |
