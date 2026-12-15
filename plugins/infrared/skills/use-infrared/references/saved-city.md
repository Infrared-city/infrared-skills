# Edit a saved city

A saved city keeps your inputs, analyses and design variants together.
An update runs the tiles whose inputs changed. Reading a saved result
starts no job. Projects need the [SDK 1.3 preview](versions-and-preview.md).

## Start a project

Use `client.project("out/city")` for a folder in Python or Node.
For a [report page](sharing-and-report-pages.md), use Infrared storage.
Open it with `client.project(site="city", project="centre")` in Python
or `client.project({ site: "city", project: "centre" })` in TypeScript.
If the project is missing from the list, check the exact name. Use
`client.storage.add_project("city", "centre", kind="twin")` to register it.

For a new project, pass `city`, `buildings`, `trees` and `payloads` to
`project.price`. Check the price, then use the same inputs for
`project.update`. This builds `live`, the version viewers open first.

## Try a change

Omitting the variant changes `live`. To keep the original, start a new
variant from it. This example assumes that the existing city covers
the tree location and has a sky view layer.

```python
park = [{"op": "add", "layer": "trees", "points": [[16.3725, 48.2095]],
         "height_m": 10, "crown_m": 6}]
change = dict(variant="park", base="live", edits=park)
plan = project.price(**change, exact=True)
# Check plan.jobs and plan.tokens against the budget before the update.
project.update(**change, max_tokens=round(plan.tokens * 1.2))
stats = project.stats("sky-view-factors", variant="park")
```

TypeScript takes an options object with `exact: true` and `maxTokens`.
Edit fields keep names such as `height_m`. Use `promote("park")` only
when you want viewers to see the park as the new live design.

## Price, cache and repeats

The fast price is an estimate. It can miss saved results. Use the exact
preview for a budget check. A cap of about 1.2 times that price leaves
some margin. A price above the cap stops submission.

| What you repeat | What to expect |
|---|---|
| A read of a saved layer | The project supplies the data without a simulation. |
| An identical job | The server normally keeps the job for about 24 hours. While it keeps the job, a repeat is free. After expiry, the full charge applies. |
| Pedestrian wind comfort or thermal `advanced-wind` | Reuse also requires the same 12-hour UTC window. A new window starts at midnight and noon UTC. |
| A run from an older SDK | A change in the job key can cause a new charge. This includes the move from 1.0 to 1.3 and changes to thermal weather history. |

A reused geometry upload saves transfer time. It does not cover the
simulation charge. Save the merged result if you need it later.
The service refunds jobs that fail on the server.

## Recover an update

| Symptom | Cause and next step |
|---|---|
| The call timed out | Check `project.variants()` and the saved inputs. Repeating a move can shift the building twice. |
| A tile failed | Check `AreaRunError.update`. The saved variant can have gaps. Use `update(variant="park", edits=[])` to retry them after a price check. |
| An older edit vanished | A different `base` can rebuild an existing variant. Check `VARIANT_MADE_FROM_BASE`. Use one writer at a time. |
| A layer has no tiles after a ground edit | Partial updates have left other layers without tile links. Include all affected analyses together in `payloads`. |
| Shade stops at tile edges | Nearby context triangles can disappear. Put nearby buildings in `buildings`. Check [context reach](analyses/11-terrain-and-context.md) before a full `refresh="all"`. |

## Compare parts of a city

Name a fixed outline with `add_area` (`addArea`). Pass its name as
`area` when you price and update each variant. Edits outside the area
give `EDIT_OUTSIDE_AREA`. Use `compare` and check `same_basis` before
you rank variants. In `combine`, the last part wins where areas overlap.

## Take over a paid run

Use the original inputs, completed result and saved schedule. Starting
another area run here can cost money. Import one entry per analysis.

```python
project.take_over([{"payload": payload, "result": result, "schedule": schedule}],
                  city=polygon, buildings=buildings, variant="imported")
```

TypeScript uses `takeOver`. Check `TAKE_OVER_GAPS` for missing tiles.
Facade results need the matching layout. Edit from `base="imported"`.

## The legend: ramp or classes

For a saved layer, read `facts.legend.kind`. A ramp has `stops`.
A binned ramp can also have `classes`. For a class legend, match
`from <= value < to`. In memory, use `result.legend[i]` for wind
comfort code `i`. Its numeric limits can be absent.
See [colour scales](recipes/rendering-results-well.md) and
[viewer files](sharing-and-report-pages.md#build-your-own-viewer).
