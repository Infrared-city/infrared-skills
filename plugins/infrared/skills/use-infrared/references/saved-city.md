# Saved city: project, variant, live, take over (SDK 1.3)

Needs SDK 1.3 or later (Python and TypeScript). SDK 1.0 has no `client.project`.
Full guide: <https://infrared.city/docs/sdk/> chapter "The saved city".

**Build the city once. Change one part. Pay only for the tiles near the change.**
The project keeps every input, result and variant. Reads (statistics, GeoTIFF, 3D Tiles) cost 0 tokens.

## The words

| Word | Meaning |
|---|---|
| project | One saved city: `client.project(...)`. "Saved city" is the same thing. |
| variant | One named version of the project, for example `park`. |
| live | The variant that viewers show first. The first build writes it. |
| base | The variant that a new variant starts from (`base="live"`). |
| area | A named part with a fixed outline (`project.add_area`), to compare variants. |
| layer | One result of one analysis in a variant. |
| legend | How a viewer colours a layer: a ramp or classes (see below). |

## The short path

`polygon`, `buildings`, `trees` as in the quick start.

```python
from infrared_sdk import SvfModelRequest

svf = SvfModelRequest(analysis_type="sky-view-factors")
project = client.project("out/vienna")      # a folder; or site="vienna", project="centre" (your storage)
project.update(payloads=[svf], city=polygon, buildings=buildings, trees=trees)   # writes "live"
park = [{"op": "add", "layer": "trees", "points": [[16.3705, 48.2098]], "height_m": 10}]
print(project.price(variant="park", base="live", edits=park))   # free, same arguments as update
project.update(variant="park", base="live", edits=park)          # only the tiles near the trees run
print(project.stats("sky-view-factors", variant="park"))        # free
project.promote("park")                                          # "park" becomes live; no job
```

```ts
const svf = { analysisType: "sky-view-factors" } as const;
const project = client.project("out/vienna");   // Node folder; or { site: "vienna", project: "centre" }
await project.update({ payloads: [svf], city: polygon, buildings, trees });
const park = [{ op: "add", layer: "trees", points: [[16.3705, 48.2098]], height_m: 10 }] as const;
console.log(await project.price({ variant: "park", base: "live", edits: park }));
await project.update({ variant: "park", base: "live", edits: park });
console.log(await project.stats("sky-view-factors", { variant: "park" }));
await project.promote("park");
```

TypeScript: the same verbs in camelCase, with one options object. The edit items keep the
wire keys (`height_m`, `by_m`).

## Where the project is kept

| Target | Python | TypeScript |
|---|---|---|
| A folder | `client.project("out/vienna")` | `client.project("out/vienna")` (Node only) |
| Your Infrared storage | `client.project(site="vienna", project="centre")` | `client.project({ site: "vienna", project: "centre" })` |

A report page can read only a project in your Infrared storage.

## Rules that do not raise an error

- **An edit with no `variant` changes `live`.** Every viewer then shows the change. Always give
  `variant=` for an edit.
- **Do not send the same edit call two times.** The second call applies the edits again
  (a `move` moves two times). Read `project.variants()` when you do not know if the first call saved.
- `take_over` with no `variant` also writes `live`.
- A project in your storage is not in `client.storage.projects(site)` by itself. To list it, call
  `client.storage.add_project("vienna", "centre", kind="twin")` one time
  (TypeScript `addProject(site, project, { kind: "twin" })`).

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

## The legend: ramp or classes

Two different objects. Do not mix them.

**A result in memory (`AreaResult`):**

- A numeric result: `result.min_legend`, `result.max_legend` (TypeScript `minLegend`, `maxLegend`)
  give the colour range. There is no class list.
- A class result (pedestrian wind comfort): `result.legend` is a list of labels; code `i` is
  `result.legend[i]`. `min_legend` and `max_legend` are `None` (TypeScript: absent).
- One fixed range for several results: `shared_legend_range(...)` (TypeScript `sharedLegendRange`).

**A saved layer (`facts.legend` in a project):** an object. Read `legend.kind` first.

| | `kind: "ramp"` (most analyses) | `kind: "classes"` (for example pedestrian wind comfort) |
|---|---|---|
| Colours | `stops`: `[[value, colour], ...]`, low to high | `classes`: `[{id, label, from, to, color}, ...]` |
| Range | `min`, `max`; the root adds `dataMin`, `dataMax` | `min` = 0, `max` = number of classes |
| Value `v` | colour it on the ramp | the class with `from <= v < to` |

- A class legend has no `stops`. Code that reads `legend.stops[0]` fails on it.
- A stepped ramp (`interpolation: "binned"`) also has a `classes` list (its bins). So a
  non-empty `classes` does not mean a class layer. Only `legend.kind` tells you.

```js
function colourOf(legend) {
  if (legend.kind === "classes")
    return (v) => legend.classes.find((c) => v >= c.from && v < c.to)?.color ?? null;
  return (v) => rampColour(legend.stops, v);   // your interpolation on legend.stops
}
```

Fixed colour scales for each analysis: [rendering-results-well](recipes/rendering-results-well.md).
