# Saved city: project, variant, live, take over (SDK 1.3)

A saved city keeps a city, its analyses and their design variants in a store. **Build the city once. Change one part. Pay only for the tiles near the change.**
An `update` sends only the tiles whose inputs changed. Reads (statistics, GeoTIFF, 3D Tiles) cost 0 tokens. Use it when you edit a design many times, compare variants, or draw results in your own viewer.

**Needs SDK 1.3** (Python and TypeScript). SDK 1.0 has no `client.project`. Until 1.3 is on PyPI and npm, it is in the 1.3 test builds only (TypeScript 1.3.0-next.2, Python 1.3.0rc2). Read [versions-and-preview](versions-and-preview.md) first.
Do not copy API detail from here when the docs site has it: <https://infrared.city/docs/sdk/> chapter "The saved city". This page gives the shape and the traps.

Contents: The words · The short path · The calls · Where the project is kept · Price, cache and repeats · Rules that do not raise an error · Inputs by layer name · Sub-areas · Take over a paid run · Share · The legend · The store · Pitfalls

## The words

| Word | Meaning |
|---|---|
| project | One saved city: `client.project(target)`. "Saved city" is the same thing. |
| variant | One named version of the project, for example `park`. 1 to 64 characters of `a-z`, `0-9`, `_`, `-`. |
| live | The default variant: the one every viewer shows first. The first build writes it. |
| base | The variant that a new variant starts from (`base="live"`). |
| area | A named part with a fixed outline (`project.add_area`), to compare variants. |
| layer | One result of one analysis in a variant. |
| legend | How a viewer colours a layer: a ramp or classes (see below). |

## The short path

`polygon`, `buildings`, `trees` as in the quick start. Every change is a variant: give `variant` to keep `live` as it is.

```python
from infrared_sdk import InfraredClient, SvfModelRequest

client = InfraredClient()                                               # reads INFRARED_API_KEY
project = client.project("out/vienna")      # a folder; or site="vienna", project="centre" (your storage)
project.update(payloads=[SvfModelRequest(analysis_type="sky-view-factors")],
               city=polygon, buildings=buildings, trees=trees)          # writes "live"
park = [{"op": "add", "layer": "trees", "points": [[16.3725, 48.2095]], "height_m": 10, "crown_m": 6}]
plan = project.price(variant="park", base="live", edits=park, exact=True)   # free, same arguments as update
project.update(variant="park", base="live", edits=park, max_tokens=plan.tokens * 1.2)  # only tiles near the trees run
print(project.stats("sky-view-factors", variant="park"))               # free
project.promote("park")                                                 # "park" becomes live; no job
```

```ts
import { InfraredClient, initializeCore } from "@infrared-city/infrared-sdk";
await initializeCore();
const client = new InfraredClient();                                   // reads INFRARED_API_KEY
const project = client.project("out/vienna");   // Node folder; or { site: "vienna", project: "centre" }
await project.update({ payloads: [{ analysisType: "sky-view-factors" }], city: polygon, buildings, trees });
const park = [{ op: "add", layer: "trees", points: [[16.3725, 48.2095]], height_m: 10, crown_m: 6 }] as const;
const plan = await project.price({ variant: "park", base: "live", edits: park, exact: true });       // free
await project.update({ variant: "park", base: "live", edits: park, maxTokens: Math.ceil(plan.tokens * 1.2) });
console.log(await project.stats("sky-view-factors", { variant: "park" }));
await project.promote("park");
```

`plan.tokens` is the price in tokens and `plan.jobs` the jobs it would send. `exact` plans the run and can be slow on a large city.
TypeScript: the same verbs in camelCase, with one options object. The edit items keep the wire keys (`height_m`, `crown_m`, `by_m`).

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

## Where the project is kept

| Target | Python | TypeScript |
|---|---|---|
| A folder | `client.project("out/vienna")` | `client.project("out/vienna")` (Node only) |
| Your Infrared storage | `client.project(site="vienna", project="centre")` | `client.project({ site: "vienna", project: "centre" })` |
| Your own S3-type bucket or file store | see the docs site | see the docs site; a file store is `{ root, files }` |

A report page can read only a project in your Infrared storage.

## Price, cache and repeats

- **Exact price first.** `price({ exact: true })` plans the run. The fast price is an estimate and cannot see saved results. Set `maxTokens` (`max_tokens`) to about 1.2 x the exact price. A run over `maxTokens` is refused before any job (TypeScript: `RangeError`); the jobs it did not send are in `notSent` (they are not failures).
- **Job retention (service behaviour).** The server keeps each job for about 24 hours (the SDK code only prunes files after 24 hours). The same job inside that time is not billed again; after it, the run is billed in full. There is no result cache. Other pages link here. A job that fails on the server is refunded.
- **Wind windows: 12 hours.** A repeat of pedestrian wind comfort, or of UTCI with `physics: "advanced-wind"`, is free only inside the same 12-hour UTC window (00:00 to 12:00 or 12:00 to 24:00). After 00:00 or 12:00 UTC it is paid again.
- **UTCI and comfort statistics send the 36 hours before the window** (the engine warms the walls through them). Night values change, and the job key changes: a repeat of such a run, and a replay of an old saved result, are paid once again.
- The first run of a city that you ran on 1.0 is paid again (job keys change once).
- A failed tile throws `AreaRunError` with `error.update`. The variant IS saved, with a gap. `update({ variant, edits: [] })` sends the gap again.
- `refresh: "all"` (`refresh="all"` in Python) is the explicit decision to compute the whole variant again. Without it an edit computes only the tiles it reaches (within `context_reach_m` in Python). An effect past that reach keeps its old values.
- **A partial update can leave the other analyses of a variant without tile pointers.** If you update only some analyses after the inputs changed, a viewer may find a layer with no tiles. After a change of the ground inputs, update all analyses of the variant in ONE call (every analysis in `payloads`). Treat this as a rule of thumb: it fits our evidence and is not stated in the SDK source.

## Rules that do not raise an error

- **An edit with no `variant` changes `live`.** Every viewer then shows the change. Always give `variant=` for an edit.
- **Do not send the same edit call two times.** The second call applies the edits again (a `move` moves two times). Read `project.variants()` when you do not know if the first call saved.
- `take_over` with no `variant` also writes `live`.
- A project in your storage is not in `client.storage.projects(site)` by itself. To list it, call `client.storage.add_project("vienna", "centre", kind="twin")` one time (TypeScript `addProject(site, project, { kind: "twin" })`).

## Inputs by layer name

`layers` takes `{ buildings, context, terrain, trees, ground, installations, areas, landmarks }`. Rules that matter for a ground analysis:
- Put the buildings around your site in `buildings`, not in `context`. A tile job sees full geometry only in its detail zone (the tile plus a margin). In our tests the SDK removed `context` triangles inside that zone (warning `CONTEXT_IN_DETAIL_ZONE`), so surroundings given as `context` vanished near every tile and shadows stopped at tile edges.
- Trees and `installations` get no far copies. A far tree or canopy is missing unless you also give a low-poly copy as `context`.
- `update` and `price` of a saved city refuse `contextBufferM` (only plain area runs accept it).
- View-out needs `layers: { areas, landmarks }` in every call that carries it.

## Sub-areas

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

## Take over a paid run

You have the results of an area run. Put them into a project with no job and no token.
Give one mapping for each analysis: the payload, the `AreaResult` and the `AreaSchedule` of the run.

```python
schedule = client.run_area(payload, polygon, buildings=buildings)   # or your saved schedule
result = client.merge_area_jobs(schedule)                           # after the jobs are done
project.take_over([{"payload": payload, "result": result, "schedule": schedule}],
                  city=polygon, buildings=buildings, variant="imported")
```

TypeScript: `project.takeOver({ results: [...], city: polygon, buildings, variant: "imported" })`.
The inputs must be those of the run. A tile with no result is a gap (warning `TAKE_OVER_GAPS`).
Then edit a new variant from `base="imported"`.

## Share

| Who reads it | How |
|---|---|
| A client or a council | A report page: `client.storage.report_from_template(name, "twin-viewer", projects=["vienna/centre"])` |
| A developer with a viewer | A read link: `client.storage.share("vienna", "centre")` gives `url` and `token` |
| A script that only reads | `client.storage.project_target("vienna", "centre", scope="r")`, then `client.project(...)` with it |

More: [sharing-and-report-pages](sharing-and-report-pages.md).

## The legend: ramp or classes

Two different objects. Do not mix them.

**A result in memory (`AreaResult`):**

- A numeric result: `result.min_legend`, `result.max_legend` (TypeScript `minLegend`, `maxLegend`) give the colour range. There is no class list.
- A class result (pedestrian wind comfort): `result.legend` is a list of labels; code `i` is `result.legend[i]`. `min_legend` and `max_legend` are `None` (TypeScript: absent).
- One fixed range for several results: `shared_legend_range(...)` (TypeScript `sharedLegendRange`).

**A saved layer (`facts.legend` in a project):** an object. Read `legend.kind` first.

| | `kind: "ramp"` (most analyses) | `kind: "classes"` (for example pedestrian wind comfort) |
|---|---|---|
| Colours | `stops`: `[[value, colour], ...]`, low to high | `classes`: `[{id, label, from, to, color}, ...]` |
| Range | `min`, `max`; the root adds `dataMin`, `dataMax` | `min` = 0, `max` = number of classes |
| Value `v` | colour it on the ramp | the class with `from <= v < to` |

- A class legend has no `stops`. Code that reads `legend.stops[0]` fails on it.
- A stepped ramp (`interpolation: "binned"`) also has a `classes` list (its bins). So a non-empty `classes` does not mean a class layer. Only `legend.kind` tells you.

```js
function colourOf(legend) {
  if (legend.kind === "classes")
    return (v) => legend.classes.find((c) => v >= c.from && v < c.to)?.color ?? null;
  return (v) => rampColour(legend.stops, v);   // your interpolation on legend.stops
}
```

Fixed colour scales for each analysis: [rendering-results-well](recipes/rendering-results-well.md).

## The store (for your own viewer)

The saved city is a set of static files named by their content. Follow the links; never build a path: `project.json`, then a variant pointer, then a root, then the list of layers. Each layer has a `kind` and `facts` (`tiles`, `legend`, `unit`, `values`, `analysis`, `dims`, `role`, `part`). Read facts and kind; do not parse the layer id.
- Ground layers have one tile index. Each tile is a WebP of value codes read by byte range. Value = `lo + step * code`; a no-data code means no value.
- Facade and roof layers are 3D Tiles 1.1 with meshopt compression and value pages. A viewer without WebAssembly support cannot decode them: decode in a backend.
- A layer with no `facts.tiles` has nothing to draw. Say so, and do not draw an empty layer.
- Prefer the SDK reads (`stats`, `surfaceValues`, `exportGeoTiff`) when you only need numbers: they need no token and no job.
For a full integration into a CAD or BIM host, see [platforms/itwin](platforms/itwin.md).

## Pitfalls

- Do not write one folder with Python and TypeScript at once. A conditional write takes a lock file `.ir-put-lock`. If a process on another machine dies while it holds the lock, delete the file by hand.
- Two edits of one variant in the same second: the last save wins.
- A `base` other than the variant for a variant that exists makes it again from that base (warning `VARIANT_MADE_FROM_BASE`). What the variant held before is gone.
- Trees: give height and crown. A tree edit can cost several hundred tokens. A valley with no terrain gives flat full sun.
