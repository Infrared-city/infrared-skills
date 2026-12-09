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

- **MUST M5** A run needs a per-case approval, as for 3D wind (`experimental-3d-wind.md` section 7). A command returns `needs_approval` until the user confirms. An AI agent never holds an approval.
- Real calls run only when the feature is on in your backend. The service has a daily start limit.

## 8. Missing inputs

Drainage networks, canal sections and tide boundaries are usually not open data. Flood results need them for a true depth. Say what is missing on the card.
