---
name: use-infrared
description: Runs Infrared urban microclimate simulations (wind, pedestrian wind comfort, solar radiation, sun hours, daylight, sky view factor, UTCI thermal comfort, comfort statistics, interior daylight factor and energy balance) from Python (`pip install infrared-sdk`) or TypeScript (`npm install @infrared-city/infrared-sdk`), in scripts, web apps, Grasshopper or Rhino, and read the results. Also covers files in and out of the Infrared platform. Use when the user mentions Infrared, infrared.city, infrared-sdk, urban microclimate, wind / Lawson / PWC, solar / daylight / sun hours / SVF, UTCI / thermal comfort, facade or roof analysis, a map or 3D app that shows results, Grasshopper or Rhino with Infrared, or uploads, imports or exports GeoJSON, OBJ, EPW, GeoTIFF or ZIP. For building Infrared into an iTwin or BIM host app, also use itwin-integration.
allowed-tools: Bash(pip:*), Bash(uv:*), Bash(python:*), Bash(python3:*), Bash(npm:*), Bash(node:*), Bash(curl:*)
license: Apache-2.0
---

# Use Infrared

Do not write SDK calls from memory. Read the page for your language, or fetch the docs (below).

**Versions.** Stable: Python 1.0, TypeScript 1.0.1 and 1.1.0. Pages marked **(preview)** need a 1.3 test build. Check the installed version first: [versions-and-preview](references/versions-and-preview.md).
The SDK uses the production endpoint by default. Set `INFRARED_BASE_URL` only when Infrared gave you another one.

## Coordinates: read this before your first job (mandatory)

A frame error does not raise. The job runs, bills, and gives a plausible result in the wrong place.

| Data | Frame |
|---|---|
| `polygon`, `vegetation`, `ground_materials` | WGS84 degrees, `[lon, lat]`. Not `[lat, lon]`, not a projected CRS |
| `buildings`, `context_geometry`, `ground_geometry` | Metres, x east, y north, z up. `(0, 0)` = south-west corner of the polygon's bounding box |
| Ground result | 2-D grid, row 0 = south (flip rows for an image). Place it with `result.bounds` |
| Facade and roof result | The metre frame of your meshes. `origin` = centre of cell `(0, 0)`, not a corner |

Read [geospatial-crs](references/geospatial-crs.md) before a job, [grid-conventions](references/interpretation/grid-conventions.md) before a result.
## What do you want to build?

| Goal | SDK | Go to |
|---|---|---|
| Grasshopper or Rhino component | Python in Rhino 8 | [grasshopper](references/recipes/grasshopper.md), [geometry and drawing](references/recipes/grasshopper-geometry-and-drawing.md), [pitfalls](references/recipes/grasshopper-pitfalls.md) |
| Analysis, study or notebook for yourself | Python | [python/quickstart](references/python/quickstart.md), `cookbook/notebooks/00_quickstart.ipynb` |
| Web app for yourself (browser, map, 3D facades) | TypeScript in the browser | [typescript/quickstart](references/typescript/quickstart.md), [map-grid](references/typescript/map-grid.md), [facades-3d](references/typescript/facades-3d.md), [facades-sampling](references/typescript/facades-sampling.md), `cookbook/apps/map-grid`, `cookbook/apps/facades-3d` |
| Web app for many users (sign-in, secret key) | TypeScript front end + Cloudflare Worker proxy | [cloudflare-proxy](references/typescript/cloudflare-proxy.md), `cookbook/apps/cloudflare-proxy`, [persistence-and-users](references/recipes/persistence-and-users.md) |
| High-throughput backend (many sites, queue, cache) | Python service | [python-fastapi-app](references/recipes/python-fastapi-app.md), `cookbook/apps/python-fastapi` |
| SketchUp, Blender or other CAD | Ruby or Python, same API | [sketchup-plugin](references/recipes/sketchup-plugin.md), [blender](references/recipes/blender.md) |
| Edit a design, compare variants (preview) | Saved city, 1.3 builds | [saved-city](references/saved-city.md), [design-variants](references/design-variants.md), [compare-and-derive](references/recipes/compare-and-derive.md) |
| Share results: report page, share link, own viewer (preview) | `client.storage`, 1.3 builds | [sharing-and-report-pages](references/sharing-and-report-pages.md) |
| Infrared inside a BIM or CAD host (iTwin, plugin) | TypeScript backend | skill `itwin-integration` |
| Upload your own data to the platform (no code) | none | [platform-byo-upload](references/platform-byo-upload.md) |

Every row: read [building-fast-apps](references/building-fast-apps.md) for speed, [run-model](references/run-model.md) for setup, [warnings-and-refusals](references/warnings-and-refusals.md) for warning codes, and [agent-workflow](references/agent-workflow.md) for variant comparisons.
## Concepts and guidance
### What each analysis answers
Full input-by-model matrix: [analyses-at-a-glance](references/analyses-at-a-glance.md).
| Question | Analysis (unit) | Page |
|---|---|---|
| How fast is the wind? Is it comfortable for people? | `wind-speed` (m/s), `pedestrian-wind-comfort` (class) | [01](references/analyses/01-wind-speed.md), [02](references/analyses/02-pedestrian-wind-comfort.md) |
| How much daylight? How many hours of direct sun? | `daylight-availability` (% of window), `direct-sun-hours` (h) | [03](references/analyses/03-daylight-availability.md), [04](references/analyses/04-direct-sun-hours.md) |
| How open is the sky? How much solar energy? | `sky-view-factors` (%), `solar-radiation` (kWh/m2) | [05](references/analyses/05-sky-view-factors.md), [06](references/analyses/06-solar-radiation.md) |
| What does it feel like outside? For how long is it comfortable, hot, cold? | `thermal-comfort-index` UTCI (degrees C), `thermal-comfort-statistics` (% of window) | [07](references/analyses/07-thermal-comfort-utci.md), [08](references/analyses/08-thermal-comfort-statistics.md) |
| Daylight in a room? Heating and cooling need? (Beta) | `daylight-factor` (%), `energy-balance` (kWh/m2 a) | [10](references/analyses/10-interior-daylight-factor.md), [12](references/analyses/12-interior-energy-balance.md) |

### Inputs: your data first
- Your own buildings, trees, ground and installations are the main path ([byo-inputs](references/byo-inputs.md)). Ask what the user has
  (BIM, Rhino, IFC, GeoJSON). Public data (Overture, city data) is a fallback. Its source and heights vary: say so. Getting data and shaping it for the SDK are two separate jobs: read [shaping-data](references/shaping-data.md) first.
- Sensors: ground, facades and roofs, or own points ([09](references/analyses/09-facade-terrain.md)). Terrain and far
  shade (`far_context="height"` up to 2,500 m and `context_reach_m` 600 m in 1.3; 128 m in 1.0): [11](references/analyses/11-terrain-and-context.md). Time: [03](references/03-time-period.md).

### Area runs and results
The SDK cuts the area into 512 m tiles, uploads the geometry once, sends one job for each tile and
analysis, polls, and merges. A failed tile raises (no map with holes); server-failed jobs are refunded automatically. A repeat while the server still keeps the jobs is not billed again; after that it is billed in full (retention: `references/saved-city.md`, "Price, cache and repeats").
- Always read values with the helper: `result.physical_grid()` (Python), `areaGridValuesF32(result)` (TypeScript).
  Never read the raw array: its stored type differs by analysis. NaN means no value. A facade at 0.0 is real. Ground cells under buildings can be 0.0: mask them with the footprints before a mean or a minimum.
- Use a fixed colour scale for each analysis: [rendering-results-well](references/recipes/rendering-results-well.md).
- Cost: preview first (free, reads the public price list). 1.0: price from `would_bill_jobs`. 1.3 **(preview)**: the price is fast by default; pass `exact=True` (`exact: true`) for the bill and set `max_tokens` (`maxTokens`) to about 1.2 x the exact price. API key: <https://platform.infrared.city/dashboard?tab=subscription>. One job is one tile for one analysis.

## Python

```bash
pip install infrared-sdk    # "[geodata]" adds public buildings, trees, ground. Set INFRARED_API_KEY; never put it in code.
```

```python
from infrared_sdk import InfraredClient, SvfModelRequest
from infrared_sdk.analyses.types import AnalysesName

lon, lat = 16.371, 48.208                                  # [lon, lat], WGS84
polygon = {"type": "Polygon", "coordinates": [[[lon, lat], [lon + 0.004, lat],
           [lon + 0.004, lat + 0.003], [lon, lat + 0.003], [lon, lat]]]}
# Your meshes {id: {"coordinates": [x, y, z, ...], "indices": [...]}}, metres from the SW corner (own-data.md).
buildings = my_buildings

client = InfraredClient()                                  # reads INFRARED_API_KEY
request = SvfModelRequest(analysis_type=AnalysesName.sky_view_factors)
print(client.preview_area(polygon, payload=request).would_bill_jobs, "job(s)")   # free
result = client.run_area_and_wait(request, polygon, buildings=buildings)
grid = result.physical_grid()                              # real values, NaN = no value
```

More: [own-data](references/python/own-data.md), [weather-and-time](references/python/weather-and-time.md), [surfaces-and-sensors](references/python/surfaces-and-sensors.md),
[interior](references/python/interior.md), [errors-and-retries](references/python/errors-and-retries.md).

## TypeScript

```bash
npm install @infrared-city/infrared-sdk   # Node 18+, from npmjs.org, no token
```

If an `.npmrc` (also the global `~/.npmrc`) maps `@infrared-city` to GitHub Packages, npm looks there and not on npmjs.org. Remove that line, or add a local `.npmrc` with `@infrared-city:registry=https://registry.npmjs.org`.
```ts
import { InfraredClient, initializeCore, areaGridValuesF32, type AreaResult } from "@infrared-city/infrared-sdk";

await initializeCore();                                    // once, before any area run
const client = new InfraredClient({ apiKey: process.env.INFRARED_API_KEY });
const polygon = { type: "Polygon", coordinates: [[[16.371, 48.208], [16.375, 48.208], [16.375, 48.211], [16.371, 48.211], [16.371, 48.208]]] };
const buildings = { tower: { coordinates, indices } };     // your meshes in metres (see references/typescript/quickstart.md)

const plan = await client.previewAreaBatches({ analysisType: "sky-view-factors" }, polygon, { buildings });
console.log(plan.plannedJobCount);                         // free
const result = await client.runAreaAndWait({ analysisType: "sky-view-factors" }, polygon, { buildings });
const grid = areaGridValuesF32(result as AreaResult);      // Float32Array, NaN = no value
```
Facades and roofs: `surfaceRenderBuffers(columns)`. TypeScript pages and apps: see the table above.

## Docs for agents
- Guide: <https://infrared.city/docs/sdk/>. The whole guide as one file: <https://infrared.city/docs/sdk/sdk.md>
- Page index: <https://infrared.city/docs/sdk/llms.txt>, <https://infrared.city/docs/sdk/1.0/llms.txt>. Each page is Markdown too: add `index.md` (for example <https://infrared.city/docs/sdk/1.0/python/sdk/index.md>)

## Other topics
- Cookbook notebooks `00_quickstart` to `09_all_analyses` in [`cookbook/`](https://github.com/Infrared-city/infrared-skills/tree/main/cookbook). Platform files: [upload](references/platform-byo-upload.md).
- [Facade results on your model](references/surface-results-integration.md), [jobs](references/async-and-jobs.md), [recipes](references/recipes/hackathon-tools.md).

## Silent traps (none of these raise an error)
- A frame error (see Coordinates): lat/lon swapped, Y-up, centimetres, origin not at the south-west corner. An open mesh. Overlapping solids: facades at 0 ([geometry-pitfalls](references/geometry-pitfalls.md)).
- Weather left out of a thermal or solar request: billed, then fails. Use `from_weatherfile_payload`.
- No `ground_geometry` means a flat plane. Terrain in `buildings` gives a shattered mesh.
- Night hours in a `direct-sun-hours` window count as sun. On 1.0, shade beyond 128 m past a tile is missing (1.3 enables `far_context="height"` up to 2,500 m). A bare UTCI request (no `ground_materials`, `vegetation`, terrain) gives flat one-colour maps. Use the rich call in [07](references/analyses/07-thermal-comfort-utci.md). A UTCI window may include dark hours: `advanced` models the afterglow after sunset.
- 1.3 (preview): UTCI `physics` defaults to `advanced` (`physics=None` opts out to `standard`); `advanced-wind` costs several times more per tile. Wind speed and PWC auto-blend overlapping tiles by default (on 1.0, merge wind speed with `strategy="directional_blend"`). A flat 100 % statistic says nothing: see [08](references/analyses/08-thermal-comfort-statistics.md).
- Interior entities must be nested. `preview_area` without `payload=` prices the wind grid. Read `result.warnings` on every run ([warnings-and-refusals](references/warnings-and-refusals.md)).
End of task: read [references/reflection-and-feedback.md](references/reflection-and-feedback.md) once.
