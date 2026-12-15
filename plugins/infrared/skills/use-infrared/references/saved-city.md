# Work with a saved city

A project keeps the site, settings and results. Try a park on a
variant and check the street temperatures before you make it live.
Reading the map starts no simulation.

## Contents

- [Choose a store](#choose-a-store) · [Build the city](#build-the-city) · [Price, cache and repeats](#price-cache-and-repeats)
- [Edit a design](#edit-a-design) · [Read and export](#read-and-export) · [Manage variants](#manage-variants)
- [Compare sub-areas](#compare-sub-areas) · [Import a finished run](#import-a-finished-run) · [Recover a save](#recover-a-save)
- [Follow the files](#follow-the-files) · [The legend, ramp or classes](#the-legend-ramp-or-classes) · [Share the city](#share-the-city)

## Choose a store

`client.project(target)` selects one store. This step does no I/O.
Choose one target. In TypeScript, await the project methods after
you create the handle.

| Target | Python | TypeScript |
|---|---|---|
| Local folder | `client.project("out/city")` | `client.project("out/city")` in Node |
| Infrared storage | `client.project(site="city", project="centre")` | `client.project({ site: "city", project: "centre" })` |
| Your S3-compatible bucket | Pass a mapping with `kind="bucket"` | Pass a `ProjectBucket` with `kind: "bucket"` |
| Your file store | Use a folder or bucket | Pass `{ root, files }` in the thread that owns the file functions |

For a bucket, give the endpoint and bucket name. Choose one prefix
per project. Keep the signing credentials on the server. Use Infrared
storage for a hosted [report page](sharing-and-report-pages.md).

A variant is a named design. `live` is the one a viewer opens first.
The first build sets the coordinate frame and tile grid for all variants.
`base` selects the design to start from. Use 1 to 64 lower-case letters,
digits, underscores or hyphens for names. Use `label` for display text.

## Build the city

Use the site polygon as `city`. Supply local meshes in metres from the
south-west corner of its bounds. Check the buildings against the terrain
and the tree positions before you run. This example assumes that you have
a client, a polygon, buildings and an approved token budget.

```python
from infrared_sdk import SvfModelRequest

project = client.project("out/city")
sky = SvfModelRequest(analysis_type="sky-view-factors")
build = dict(city=polygon, buildings=buildings, payloads=[sky])
plan = project.price(**build, exact=True)
print(plan.jobs, plan.tokens, plan.warnings)
if plan.tokens <= budget:
    saved = project.update(**build, max_tokens=budget)
```

```ts
const project = client.project("out/city");
const build = { city: polygon, buildings,
  payloads: [{ analysisType: "sky-view-factors" as const }] };
const plan = await project.price({ ...build, exact: true });
console.log(plan.jobs, plan.tokens, plan.warnings);
if (plan.tokens <= budget) {
  const saved = await project.update({ ...build, maxTokens: budget });
  console.log(saved.variant, saved.gaps, saved.warnings);
}
```

On a fresh project, give `city` and its layers without `payloads` to
save only the inputs. This starts no job. To add analyses, call `update`
with the payloads. The SDK reads the saved city.

### Choose update options

| Python | TypeScript | Purpose |
|---|---|---|
| `city`, `payloads` | Same | Site outline and one request or a list. A new request for the same layer replaces its settings. |
| `buildings`, `trees`, `ground`, `installations` | Same | Supply each layer once. You can also use its name in `layers`. |
| `layers` | Same | Include `terrain`, `context` and view targets (`areas` and `landmarks`) here. |
| `variant`, `base`, `area`, `edits` | Same | Destination, starting design, named sub-area and changes in order. |
| `label`, `meta` | Same | Display name and your JSON facts, up to 8 KiB for `meta`. |
| `analyses` | Same | Select saved analyses by type or layer ID. Explicit payloads always run. |
| `refresh="all"` | `refresh: "all"` | Check the whole variant again and send jobs whose identity differs. Price this choice first. |
| `height` | Same | Set the real height of model z = 0 for 3D layers. |
| `colours`, `colour_range` | `colours`, `colourRange` | Give one visual configuration per payload and choose the colour scale. |
| `context_reach_m` | `contextReachM` | Set the reach of supplied distant geometry. The default is 600 m. |
| `terrain_context_margin_m` | `terrainContextMarginM` | Include more terrain near tile edges. |
| `max_tokens`, `retries`, `area_timeout` | `maxTokens`, `retries`, `areaTimeout` | Set the budget, retry rounds and time limit. |
| `on_progress`, `on_accepted` | `onProgress`, `onAccepted` | Show progress and record accepted job IDs. |
| `on_saved` | `onSaved` | Receive the analysis and root when each analysis is saved. |
| `webhook_url`, `webhook_events` | `webhookUrl`, `webhookEvents` | Receive job events on your server. |
| `cancel` | `signal` | Supply an event or stop function in Python, an `AbortSignal` in TypeScript. |

Python also accepts `far_context`, `building_ids` and `override_protected`.
The TypeScript project options do not expose these controls.
`building_ids` selects whole tiles of those buildings. Use it with
unchanged settings and city. Both `price` and `update` refuse
`context_buffer_m` (`contextBufferM`). This option belongs to area runs.

Use `height={"h0_orthometric_m": h}` for an orthometric height or
`{"base_m": h}` for an ellipsoidal height. An update inherits the base
height. If your terrain already has heights above sea level, set
`h0_orthometric_m` to zero to avoid adding the site elevation twice.

## Price, cache and repeats

Pass the same design and inputs to `price` and `update`. A price check
writes nothing and starts no simulation. The default is a fast estimate.
Use `exact=True` or `exact: true` on `price` for the full plan.

| `Price` in Python, `ProjectPrice` in TypeScript | What to check |
|---|---|
| `tokens` | List price of the jobs the update would send. |
| `jobs` | Job count, including free wind jobs. A facade tile can need multiple jobs. |
| `kept` | Jobs the plan can reuse. Only an exact plan gives this count. |
| `exact` | Whether all lines use a full plan. |
| `lines` | Breakdown by analysis. |
| `warnings` | Missing inputs, limits and other plan warnings. |

Only tiles sent for computation can incur charges. A saved tile with
the same inputs and options stays free, even if a different engine
version made it. Check `made_with_other_identity` (`madeWithOtherIdentity`)
before you compare designs. To reset a saved option, give its default.

A plan cannot see jobs the server still holds for your account.
This matters when you repeat an area run or build the same site elsewhere.

- The server keeps an identical job for 24 hours. If it returns that
  job, the repeat is free. After expiry, a fresh submission bills again.
- Pedestrian wind comfort and thermal runs with `advanced-wind` also
  need the same UTC window. The windows start at 00:00 and 12:00 UTC.
- UTCI and thermal comfort statistics can use the preceding 36 hours
  of `weather_history`. This changes night values and the job key.
  A changed key can mean a charge on the first repeat. See the
  [migration table](migrating-to-1.3.md).

The SDK refuses a plan over `max_tokens` before submission. The first
build uses a fast price check, then checks each job. If it returns
`not_sent` (`notSent`), those jobs reached the cap. They are gaps with
`MAX_TOKENS_REACHED`. They cost nothing and are separate from failures.

Python `Update.jobs` counts successful jobs, including free wind jobs.
TypeScript `sent` counts tiles. Check `kept`, `gaps` and `warnings`.
`Update.tokens` counts successful sends at list price, less replays.
It excludes failed jobs and can be null if the price list was unavailable.
Use the account ledger (`GET /billing/bills`) for the actual charges.

## Edit a design

Pick a fresh name for an alternative. This example needs a city that
covers the tree location. Use your remaining budget for the edit.

```python
park = [{"op": "add", "layer": "trees", "points": [[16.3725, 48.2095]],
         "height_m": 10, "crown_m": 6}]
change = dict(variant="park", base="live", edits=park)
plan = project.price(**change, exact=True)
if plan.tokens <= remaining:
    update = project.update(**change, max_tokens=remaining)
    print(update.variant, update.added, update.warnings)
```

For edits, omit `city` and the input layers. The project reads the
affected cells. TypeScript uses the same keys inside each edit, including
`height_m`. Later edits see the effect of earlier ones.

| Operation | How to use it |
|---|---|
| `add` | Give `items` by ID or use one of the shapes below. Read `added` for the new IDs by layer. |
| `delete` | Select items with `ids` or `area`. A ground ID selects every feature with that ID. |
| `move` | Give `by_m: [dx, dy]` in metres east and north. Ground patches cannot move. |
| `set` | Give `props` for the selected items. A null value removes a property. |

For a selection, give either `ids` or a GeoJSON Polygon or MultiPolygon
as `area`. A mesh uses the centre of its bounding box. A tree uses its
point. This selection differs from the name of a sub-area on `update`.

| Layer | Add a shape | Examples of `set` properties |
|---|---|---|
| `buildings` | `id`, `footprint`, `height_m`, optional `base_z_m` | `material`, `roof-material`, `energy-settings` |
| `trees` | `points` in lon/lat, `height_m`, crown diameter `crown_m`, optional `model_id` and `id_prefix` | `height`, `crownDiameter`, `modelId`, `transmissivity` |
| `ground` | `polygon`, optional `material` and `props` | `material`, `albedo`, `irrigated`, `soil-moisture` |
| `installations` | `id`, `footprint`, `thickness_m`, `type`, optional `height_m` and `base_z_m` | `material`, `type` |

Heights of added items start at the local ground. To replace `terrain`
or `context`, supply a whole city. A different city cannot overwrite a
base that contains edits. Start a separate design from unedited inputs.

## Read and export

These calls start no simulation. Reads default to `live`. To read the
park, give `variant="park"` or `{ variant: "park" }`. Use the layer ID
or select by analysis and `climate`, `period` and `scenario` if necessary.
For example, `scenario="wind-direction=270"` can select a west wind.

| Python | TypeScript | Result |
|---|---|---|
| `stats(analysis)` | `stats(analysis)` | Statistics by layer. Omit the analysis for all result layers. |
| `building_means(analysis)` | `buildingMeans(analysis)` | Area-weighted facade means or building energy totals. |
| `rooms(analysis)` | `rooms(analysis)` | Room results for indoor daylight or energy. TypeScript also has `roomResult(analysis)`. |
| `points("daylight-factor")` | `points("daylight-factor")` | Sensor positions and values. Filter by area, building or room. |
| `surface_values(analysis, ids)` | `surfaceValues(analysis, ids)` | Face values for selected buildings, including view measures. |
| `export_geotiff(analysis, area, path)` | `exportGeoTiff({ analysis, area, path })` | Ground raster for an outline or named area. In Node, `path` also writes files. |
| `export_surfaces(analysis, path)` | `exportSurfaces(analysis, path)` | Coloured GLB files by tile. With building IDs, one file includes the whole matching tiles. |
| `inputs(area, buffer_m=...)` | `inputs({ area, bufferM })` | Saved input layers and their frame. Change the design and pass the returned object in `edits`. |

For GLB, check that the viewer supports mesh compression and quantised
coordinates. For maps, check the exported outline against the site.

## Manage variants

- `variants()` lists names, roots, bases, update times and gaps.
  `base_moved` means that the base changed or is gone.
- `promote("park")` makes the park live. It shares files and starts no job.
- `protect("park")` in Python guards against accidental changes.
  `on=False` lifts the guard. An explicit `override_protected=True`
  can bypass it. TypeScript has no public `protect` method. Use read-only
  access to prevent writes.
- `delete_variant("park")` or `deleteVariant("park")` removes the named
  variant. You cannot delete `live` this way.
- `prune()` lists unused files by default. Review the list before
  `prune(dry_run=False)` or `prune({ dryRun: false })`. It keeps recent
  files for 24 hours. Wait for all writes to finish first. A writer can
  still need a file that has no link from a saved root.

## Compare sub-areas

1. Call `add_area(name, polygon)` or `addArea(name, polygon)`. You can
   change `label` and `meta`. A different outline needs a new name.
2. Use `areas(near=...)` or `areas({ near })` to find nearby areas.
   Filter designs with `variants(area=name)` or `variants({ area: name })`.
3. Give `area` and a named variant with the edit. The SDK refuses
   `area` on `live` and reports `EDIT_OUTSIDE_AREA` for an outside edit.
4. Read `area_stats(analysis, area)` or `areaStats(analysis, area)`.
   Check `count` and `missing`. Class maps give shares by class.
5. Draw the inputs together. Check the same outline, units and period.
   `compare(area, analyses)` puts the base first. Check `same_basis` and
   `reasons` before you report a difference. Gaps or a changed base
   can invalidate a comparison.
6. Use `combine([(area, variant), ...], variant="mix")` or
   `combine(parts, { variant: "mix" })` to apply designs in order.
   The last part wins on every layer in an overlap, even an empty layer.
   This is an update. Set a cap for jobs where the designs meet.

The change box (`changed.area`) covers affected tiles. It can extend
beyond the edit. Check the suggested `reach_m` of 512 m for shadows and
look at neighbouring wind tiles too.

## Import a finished run

Use `take_over(results, city=polygon, ...)` or
`takeOver({ results, city: polygon, ... })` with the original inputs.
The import starts no simulation. Include `payload` for each analysis.
Use `origin` to record source facts as JSON up to 8 KiB.

- For ground, give the merged `result` and its `schedule`. The grid must
  match the schedule and the project grid. The run must cover the city.
- For facades, supply a merge that kept the layout (`facade_layout=True`
  or `facadeLayout: true`), or give `values` and their matching `layout`.
- For energy, include the optional schedule to check alignment. For
  indoor daylight, give the finished JSON or daylight frame. In TypeScript,
  use the result bytes or an object that holds the frame.

An empty list, a grid without its schedule, a mismatch, missing facade
site data or wall surface temperature will fail. A facade import also fails
if a building or its values are missing, a frame is over 0.5 m from its
building or a cell without a sensor has a value. Use `update` for walls.
Missing tiles give `TAKE_OVER_GAPS`. Imported tiles have the reason
`taken-over` and stay while their inputs match.

With no variant, the import creates `live` only if it does not exist.
Otherwise it creates a named variant. A duplicate unnamed import is
refused and gives the name. Specify `live` only to replace it.

Check the exact price before the first edit near imported wind. Blending
can require up to 11 × 11 tiles around a change. The fast price can miss
them. After the edit, statistics and GeoTIFF values near the boundary
can differ from the map. Check that strip before you use the numbers.

## Recover a save

| Situation | What to do |
|---|---|
| No `variant` | A whole build writes `live`. An edit creates `edit-` plus eight hex digits from the base and edits. Read `variant` and `VARIANT_AUTO_NAMED`. Repeating the same unnamed edit reuses its name. |
| Named edit | `variant="live"` edits live in place. A second in-place edit applies twice. Check `updated` and `inputs()` before you repeat a move. |
| Different `base` on an existing variant | `VARIANT_MADE_FROM_BASE` means the call rebuilt the design from that base. Earlier changes can disappear. |
| Two writers | Use one writer per folder, including across Python and Node. The last save wins. Check `VARIANT_REPLACED_OTHER_RUN` and reopen the saved inputs. |
| Failed tile | Inspect `AreaRunError.update` in Python. If the edit was saved, price and run `update(variant="park", edits=[])` or `update({ variant: "park", edits: [] })` to fill gaps. |
| Selected analyses only | `ANALYSIS_NOT_CHOSEN` marks gaps in the other affected layers. An empty edit list fills these gaps too. |
| Stopped run | In Python, accepted jobs finish and save. Look for `stopped` errors and gaps. Check `updating` if the run stopped between analyses. |

## Follow the files

Open `project.json`. Follow the variant list (`v/index.json`) and
pointer (`v/<name>.json`) to a root named by its content (`r/<sha>.json`).
A new save moves the pointer. Designs can share unchanged files.
The store also keeps statistics in `s/` and named areas in `a/`.
Follow the links in the store instead of constructing paths.

Choose layers by `kind` and `facts`. IDs are opaque. Show `ground`,
`facades`, `walls`, `indoor`, `grey`, `trees`, `installations`, `terrain`
and `view-target`. Skip the internal `inputs` and `jobs` layers.

- Use `role` for analysis, part, input or context. Link a part to its
  `parent`. For view-out, read `target` and `column`.
- Read `analysis`, `analysisSurfaces`, `dims`, `weather`, `far`, `unit`,
  `label` and `shown_by_default`. Check `kindVersion` before decoding.
- Follow `facts.tiles` for ground WebP ranges, 3D tiles or terrain.
  Without a tile link there is nothing to draw. Mask missing values
  before decoding with `facts.values`. See the [viewer steps](sharing-and-report-pages.md#build-your-own-viewer).

## The legend, ramp or classes

Branch on `legend.kind`. A class legend has no `stops`.
Accessing `legend.stops[0]` on it fails.

| Kind | How to draw |
|---|---|
| `ramp` | Use `min`, `max` and `stops` for continuous colour. Read `mode`, `fixed`, `dataMin` and `dataMax` for the scale and data range. |
| `ramp` with `classes` | Use one colour per bin. It is still a numeric ramp. |
| `classes` | Use `from <= value < to` and `color`. Count by `id` and display `label`. |

`colour_range="data"` uses rounded limits around the 2nd and 98th
percentiles. It is the default for UTCI, wall temperature, solar radiation,
sun hours, daylight availability and wind speed. Other scales default to
`fixed`. Classes need no range. Edits keep the scale of their layer
(`COLOUR_RANGE_NOT_USED`). For comparisons, colour the values on one scale.

## Share the city

Use `client.storage`. The first update or import into Infrared storage
lists the site and project automatically in `sites()` and `projects(site)`
with project kind `twin`. If a listing fails, the save can still succeed.
Check the update warnings. Folders and your own buckets have no such list.

| Python | TypeScript | Purpose |
|---|---|---|
| `add_project` | `addProject` | Set listing details such as label, kind and metadata. |
| `project_target(site, project, scope="r")` | `projectTarget(site, project, "r")` | Get a temporary read credential. The default `rw` allows writes. |
| `share(site, project, kind="short")` | `share(site, { project, kind: "short" })` | Limit the link to a project or path. Short links are unlisted and last one day by default, up to seven days. |
| `shares()` | `shares()` | List long links. Set an expiry if access should end automatically. |
| `rotate_share(tid)` | `rotateShare(tid)` | Replace a link. Check that the previous token was revoked. |
| `revoke_share(tid)` | `revokeShare(tid)` | End access. Check the returned state. |
| `report_from_template` | `reportFromTemplate` | Give the name, template, projects such as `["city/centre"]` and page settings. Set private access and a password for restricted data. |
| `remove_project(site, project)` | `removeProject(site, project)` | Deletes the whole project and its files. Check the site and project first. |

Keep read links private. Anyone with a link can read its scope.
See [Edit a project](https://infrared.city/docs/sdk/#edit-a-project),
[Build your own viewer](https://infrared.city/docs/sdk/#own-viewer)
and [Report pages](https://infrared.city/docs/sdk/#report-pages).
