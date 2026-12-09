# The saved city (preview, SDK 1.3 builds)

A saved city keeps a city, its analyses and their design variants in a store. An `update` sends only the tiles whose inputs changed. Use it when you edit a design many times, compare variants, or draw results in your own viewer.
**Preview:** it is in 1.3 builds only (TypeScript 1.3.0-next.2, Python 1.3.0rc2). It is not in 1.0. Read [versions-and-preview](versions-and-preview.md) first.
Do not copy API detail from here when the docs site has it: <https://infrared.city/docs/sdk/>. This page gives the shape and the traps.

Contents: One city, many variants · The calls · Price, cache and repeats · Inputs by layer name · Sub-areas · The store · Pitfalls

## One city, many variants

- `client.project(target)` returns a project. `target` is a folder (Node or Python), your Infrared storage (`{ site, project }`), your own S3-type bucket, or your own file store (TypeScript: `{ root, files }`).
- Build the city once. Every change is a **variant** that computes and pays only the tiles near the change.
- A variant name has 1 to 64 characters of `a-z`, `0-9`, `_`, `-`. The default variant is `live`: the one every viewer shows. Give `variant` to keep `live` as it is.

TypeScript:
```ts
import { InfraredClient, initializeCore } from "@infrared-city/infrared-sdk";
await initializeCore();
const client = new InfraredClient();                                   // reads INFRARED_API_KEY
const project = client.project("out/vienna");                          // a folder
await project.update({ payloads: [{ analysisType: "sky-view-factors" }], city: polygon, buildings });   // builds "live"

const park = [{ op: "add", layer: "trees", points: [[16.3725, 48.2095]], height_m: 10, crown_m: 6 }] as const;
const plan = await project.price({ variant: "park", base: "live", edits: park, exact: true });       // free
await project.update({ variant: "park", base: "live", edits: park, maxTokens: Math.ceil(plan.tokens * 1.2) });
console.log(await project.variants());
```

Python:
```python
from infrared_sdk import InfraredClient, SvfModelRequest

client = InfraredClient()
project = client.project("out/vienna")                                  # a folder; or site="...", project="..."
project.update(payloads=[SvfModelRequest(analysis_type="sky-view-factors")], city=polygon, buildings=buildings)
park = [{"op": "add", "layer": "trees", "points": [[16.3725, 48.2095]], "height_m": 10, "crown_m": 6}]
plan = project.price(variant="park", base="live", edits=park, exact=True)   # free
project.update(variant="park", base="live", edits=park, max_tokens=plan.tokens * 1.2)
```
`plan.tokens` is the price in tokens and `plan.jobs` the jobs it would send. `exact` plans the run and can be slow on a large city.

## The calls

| Call | What it does | Cost |
|---|---|---|
| `update` | Builds or changes a variant. | Pays for the tiles that changed. |
| `price` | Prices an update. Fast by default; `exact: true` plans the run. | Free. |
| `variants` | Lists the variants (name, label, base, `area_name`, `gaps`, `updating`). | Free. |
| `promote(name)` | Makes a variant the new `live`. | Free. |
| `deleteVariant(name)` (`delete_variant`) | Removes a variant. | Free. |
| `prune` | Deletes files no variant uses. `dryRun` is true by default; the SDK keeps files for 24 hours before it prunes them. | Free. |
| `inputs({ area?, variant? })` | The inputs the city keeps. | Free. |
| `stats`, `buildingMeans`, `surfaceValues`, `rooms`, `points` | Read values. Each takes `{ variant, climate, period }`. No job, no token. | Free. |
| `exportGeoTiff({ analysis, area, variant })`, `exportSurfaces` (Node) | GeoTIFF with a QGIS and SLD legend; plain GLB files. | Free. |
| `takeOver` (`take_over`) | Imports finished results with no job. It refuses facade values whose layout does not match. | Free. |

TypeScript names are camelCase; Python names are snake_case. `WorkerClient.project(target)` runs the reads in the SDK worker (`createWorkerClient`, Node).

## Price, cache and repeats

- **Exact price first.** `price({ exact: true })` plans the run. The fast price is an estimate and cannot see saved results. Set `maxTokens` to about 1.2 x the exact price. A run over `maxTokens` is refused before any job (TypeScript: `RangeError`); the jobs it did not send are in `notSent` (they are not failures).
- **Job retention (service behaviour).** The server keeps each job for about 24 hours (the SDK code only prunes files after 24 hours). Wind comfort and `advanced-wind` UTCI repeat free only inside one 12-hour UTC window. The same job inside the window is not billed again; after it, the run is billed in full. Other pages link here. A job that fails on the server is refunded.
- **Wind windows: 12 hours.** A repeat of pedestrian wind comfort, or of UTCI with `physics: "advanced-wind"`, is free only inside the same 12-hour UTC window (00:00 to 12:00 or 12:00 to 24:00). After 00:00 or 12:00 UTC it is paid again.
- **UTCI and comfort statistics send the 36 hours before the window** (the engine warms the walls through them). This is in the "Unreleased" notes of both SDKs, so check your build. Night values change, and the job key changes: a repeat of such a run, and a replay of an old saved result, are paid once again.
- The first run of a city that you ran on 1.0 is paid again (job keys change once).
- Read `variants()` before you repeat a call with `edits`: a repeat applies them twice.
- A failed tile throws `AreaRunError` with `error.update`. The variant IS saved, with a gap. `update({ variant, edits: [] })` sends the gap again.
- `refresh: "all"` (`refresh="all"` in Python) is the explicit decision to compute the whole variant again. Without it an edit computes only the tiles it reaches (within `context_reach_m` in Python). An effect past that reach keeps its old values.
- **A partial update can leave the other analyses of a variant without tile pointers.** If you update only some analyses after the inputs changed, a viewer may find a layer with no tiles. After a change of the ground inputs, update all analyses of the variant in ONE call (every analysis in `payloads`). Treat this as a rule of thumb: it fits our evidence and is not stated in the SDK source.

## Inputs by layer name

`layers` takes `{ buildings, context, terrain, trees, ground, installations, areas, landmarks }`. Rules that matter for a ground analysis:
- Put the buildings around your site in `buildings`, not in `context`. A tile job sees full geometry only in its detail zone (the tile plus a margin). In our tests the SDK removed `context` triangles inside that zone (warning `CONTEXT_IN_DETAIL_ZONE`), so surroundings given as `context` vanished near every tile and shadows stopped at tile edges.
- Trees and `installations` get no far copies. A far tree or canopy is missing unless you also give a low-poly copy as `context`.
- `update` and `price` of a saved city refuse `contextBufferM` (only plain area runs accept it).
- View-out needs `layers: { areas, landmarks }` in every call that carries it.

## Sub-areas (preview: `1.3.0-next.2`, `1.3.0rc2` only)

A project can be a whole city. Name areas in it and make many variants for each area. Only the area and its near zone are computed and paid.
```ts
await project.addArea("block-a", blockPolygon, { label: "Block A" });
await project.update({ variant: "a1", base: "live", area: "block-a", edits });
await project.variants({ area: "block-a" });
const rows = await project.compare("block-a", ["thermal-comfort-index"]);   // one row per variant (free)
const one  = await project.areaStats("thermal-comfort-index", "block-a");
await project.combine([["block-a", "a1"], ["block-b", "b1"]], { variant: "both" });
```
Python: `project.add_area(name, polygon, label=)`, `project.update(area=...)`, `project.variants(area=)`, `project.compare(area, analyses)`, `project.area_stats(analysis, area)`, `project.combine(parts, variant=)`.
- An edit that changes an item outside its area is refused before any job (`EDIT_OUTSIDE_AREA`, also by `price`). A broken outline is refused at once (`AREA_OUTLINE_INVALID`).
- `compare` returns mean, min, max, area, class shares for comfort classes, and a `same_basis` flag with reasons. View-out has no compare yet.
- Where areas overlap in `combine`, the last part wins.

## The store (for your own viewer)

The saved city is a set of static files named by their content. Follow the links; never build a path: `project.json`, then a variant pointer, then a root, then the list of layers. Each layer has a `kind` and `facts` (`tiles`, `legend`, `unit`, `values`, `analysis`, `dims`, `role`, `part`). Read facts and kind; do not parse the layer id.
- Ground layers have one tile index. Each tile is a WebP of value codes read by byte range. Value = `lo + step * code`; a no-data code means no value.
- Facade and roof layers are 3D Tiles 1.1 with meshopt compression and value pages. A viewer without WebAssembly support cannot decode them: decode in a backend.
- A layer with no `facts.tiles` has nothing to draw. Say so, and do not draw an empty layer.
- Prefer the SDK reads (`stats`, `surfaceValues`, `exportGeoTiff`) when you only need numbers: they need no token and no job.
For a full integration into a CAD or BIM host, see the skill `itwin-integration`.

## Pitfalls

- Do not write one folder with Python and TypeScript at once. A conditional write takes a lock file `.ir-put-lock`. If a process on another machine dies while it holds the lock, delete the file by hand.
- Two edits of one variant in the same second: the last save wins.
- A `base` other than the variant for a variant that exists makes it again from that base (warning `VARIANT_MADE_FROM_BASE`). What the variant held before is gone.
- Trees: give height and crown. A tree edit can cost several hundred tokens. A valley with no terrain gives flat full sun.
