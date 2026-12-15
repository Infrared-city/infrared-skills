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

`client.project(target)` selects one store. This call reads and writes nothing.
Choose one target. In TypeScript, await the project methods after
you create the handle.

| Target | Python | TypeScript |
|---|---|---|
| Local folder | `client.project("out/city")` | In Node, use an absolute path for `client.project(path)`. The SDK rejects `..`. |
| Infrared storage | `client.project(site="city", project="centre")` | `client.project({ site: "city", project: "centre" })` |
| Your S3-compatible bucket | Pass a mapping with `kind="bucket"` | Pass a `ProjectBucket` with `kind: "bucket"` |
| Your file store | Use a folder or bucket | Pass `{ root, files }` in the thread that owns the file functions |

For a bucket, give the endpoint and bucket name. Set `prefix` to the key
prefix of the saved city. The default is the bucket root. Keep the signing
keys in your server process. The SDK signs each request with them. Use Infrared
storage for a hosted [report page](sharing-and-report-pages.md).

A variant is a named design. `live` is the variant that every viewer shows.
The first build sets the coordinate frame and tile grid for all variants.
`base` selects the design to start from. Use 1 to 64 lower-case letters,
digits, underscores or hyphens for names. Use `label` for display text.

## Build the city

Use the site polygon as `city`. Measure meshes in metres from the
south-west corner of its bounds. The first build fixes this origin.
Check the [buildings, trees and ground](byo-inputs.md#mix-your-model-with-public-data)
against the terrain. Set `h` to the height of model z = 0 above sea level in metres.
Use the [UTCI](analyses/07-thermal-comfort-utci.md) request as `utci`
and the [sun hours](analyses/04-direct-sun-hours.md) request as `sun`.
Set `RUN_BUDGET` for the build and `EDIT_BUDGET` for the edit.

```python
import os

budget = int(os.getenv("RUN_BUDGET", "0"))
project = client.project(site="city", project="block")
build = dict(city=polygon, buildings=buildings, trees=trees, ground=ground,
             height={"h0_orthometric_m": h}, payloads=[utci, sun])
plan = project.price(**build, exact=True)
print(plan.jobs, plan.tokens, plan.warnings)
if plan.tokens <= budget:
    saved = project.update(**build, max_tokens=budget)
    print(saved.variant, saved.gaps, saved.warnings)
```

```ts
const budget = Number(process.env.RUN_BUDGET ?? 0);
const project = client.project({ site: "city", project: "block" });
const build = { city: polygon, buildings, trees, ground, height: { h0_orthometric_m: h }, payloads: [utci, sun] };
const plan = await project.price({ ...build, exact: true });
console.log(plan.jobs, plan.tokens, plan.warnings);
if (plan.tokens <= budget) {
  const saved = await project.update({ ...build, maxTokens: budget });
  console.log(saved.variant, saved.gaps, saved.warnings);
}
```

On a new project, omit `payloads` to save only the inputs. This starts no job.
To run a new analysis only on a new variant, pass the original layers to
`project.update(payloads=[request], city=polygon, layers=layers, variant=name, base="live")`.
This starts an area run. If the base lacks the layer, its row in `compare` shows `missing`.

### Choose update options

| Python | TypeScript | Purpose |
|---|---|---|
| `city`, `payloads` | Same | Site outline and one request or a list. A new request replaces the saved one of the same type, surfaces and climate. The same analysis under another climate stays beside it. |
| `buildings`, `trees`, `ground`, `installations` | Same | You can also use these names in `layers`. |
| `layers` | Same | Include `terrain`, `context` and view targets (`areas` and `landmarks`) here. |
| `variant`, `base`, `area`, `edits` | Same | Destination, starting design, named sub-area and changes in order. |
| `label`, `meta` | Same | Display name and your JSON facts, up to 8 KiB for `meta`. |
| `refresh="all"` | `refresh: "all"` | Check the whole variant again and run changed tiles. Price this choice first. |
| `height` | Same | Set the real height of model z = 0 for 3D layers. |
| `colours`, `colour_range` | `colours`, `colourRange` | Give one visual configuration per payload and choose the colour scale. |
| `context_reach_m` | `contextReachM` | Set the reach. The default is 600 m. |
| `terrain_context_margin_m` | `terrainContextMarginM` | — |
| `max_tokens`, `retries`, `area_timeout` | `maxTokens`, `retries`, `areaTimeout` | Set the budget, retry rounds and time limit. |
| `on_progress`, `on_accepted` | `onProgress`, `onAccepted` | Show progress and record accepted job IDs. |
| `on_saved` | `onSaved` | Receive the analysis and root when each analysis is saved. |
| `webhook_url`, `webhook_events` | `webhookUrl`, `webhookEvents` | Receive job events on your server. |
| `cancel` | `signal` | Supply an event or stop function in Python, an `AbortSignal` in TypeScript. |

Python also accepts `far_context`, `building_ids` and `override_protected`.
The TypeScript project options do not expose these controls.
`building_ids` selects whole tiles of those buildings. Use it with
unchanged settings and city. Python `update` and `price` refuse
`context_buffer_m` with a `TypeError`. TypeScript has no such option.

Pass `height` on the first build. Without a base, terrain or height, model z = 0
defaults to sea level (`HEIGHT_DEFAULT_SEA_LEVEL`). For terrain heights above sea
level, use `layers={"terrain": terrain}` and `h = 0`. For an ellipsoidal height,
use `height={"base_m": h}`. `update` and `take_over` inherit the base height.

## Price, cache and repeats

Pass the same design and inputs to `price` and `update`. A price check
writes nothing and starts no simulation. The default is a fast estimate.
Use `exact=True` or `exact: true` on `price` for the full plan.

| `Price` in Python, `ProjectPrice` in TypeScript | What to check |
|---|---|
| `tokens` | List price of the jobs the update would send. |
| `jobs` | All planned jobs, including [local wind calculations](throughput-and-limits.md#check-the-price). Use `tokens` for cost. |
| `kept` | Jobs reused from saved tiles. In Python, `None` unless every line is exact (`exact=True`). |
| `exact` | Whether all lines use a full plan. |
| `lines` | Breakdown by analysis. |
| `warnings` | Warnings of the plan. |

Only tiles sent for computation can incur charges. A saved tile with
the same inputs and options stays free, even if another SDK or model
version made it. Check `made_with_other_identity` (`madeWithOtherIdentity`)
before you compare designs. To reset a saved option, give its default.

The plan can show the full price of a free repeat.

- An identical repeat can be free for up to 24 hours. After that time, the same
  job is billed again.
- Pedestrian wind comfort and thermal comfort with `advanced-wind` on the
  same area share wind windows. For these runs and wall temperature with
  `advanced-wind`, a repeat is free only inside the same 12-hour window.
  The windows start at 00:00 and 12:00 UTC.
- UTCI and thermal comfort statistics can use the preceding 36 hours
  of `weather_history` for a window within one calendar month. Without
  it the walls start cold, with no warning. If you change the history,
  the run counts as a new job.

If the SDK refuses a plan over `max_tokens` before submission, it saves
no variant. If an update returns `not_sent` (`notSent`), those jobs reached
the cap. They are gaps with `MAX_TOKENS_REACHED`. They cost nothing and
are separate from failures.

Python `Update.jobs` counts all successful jobs.
TypeScript `sent` counts tiles. Check `kept`, `gaps` and `warnings`.
`Update.tokens` counts successful jobs at list price, excluding free repeats.
It excludes failed jobs and can be null if the price list was unavailable.
Use the account ledger for the actual charges.

## Edit a design

Pick a fresh name for an alternative. By default, an edit checks tiles
within 128 m of the change. For sun, sky and daylight, it also checks
where a changed building casts shade, up to 512 m from the building.
For wind speed, the SDK redraws the changed tiles and one ring around them.

Check the price and update for `EDIT_NEAR_REACH`. More distant tiles
keep their saved values. For the full reach, use `refresh="all"`
(TypeScript `refresh: "all"`) in both `project.price` and `project.update`.
The SDK checks the whole variant and reuses tiles whose inputs still match.

Start with a complete `live` build. Check that the polygon contains the
tree. By default, `project.price` checks each saved analysis for the edit.

```python
remaining = int(os.getenv("EDIT_BUDGET", "0"))
project.add_area("block", polygon)
park = [{"op": "add", "layer": "trees", "points": [[16.3725, 48.2095]],
         "height_m": 10, "crown_m": 6}]
change = dict(variant="park", base="live", area="block", edits=park)
plan = project.price(**change, exact=True)
print(plan.tokens, plan.warnings)
if plan.tokens <= remaining:
    update = project.update(**change, max_tokens=remaining)
    print(update.variant, update.added, update.gaps, update.warnings)
    if not update.gaps:
        table = project.compare("block", ["thermal-comfort-index", "direct-sun-hours"])
        for row in table["rows"]:
            print(row["variant"], row["same_basis"], row["reasons"])
```

For edits, omit `city` and the input layers. Both SDKs use the same edit
keys. Edits take effect in order.

| Operation | How to use it |
|---|---|
| `add` | Give `items` by ID or use one of the shapes below. Read `added` for the new IDs by layer. |
| `delete` | Select items with `ids` or `area`. |
| `move` | Give `by_m: [dx, dy]` in metres east and north. Ground patches cannot move. |
| `set` | Give `props` for the selected items. A null value removes a property. |

For a selection, give either `ids` or a GeoJSON Polygon or MultiPolygon
as `area`. A mesh uses the centre of its bounding box. A tree uses its
point. This selection differs from the name of a sub-area on `update`.

| Layer | Add a shape | Examples of `set` properties |
|---|---|---|
| `buildings` | `id`, `footprint`, `height_m`, optional `base_z_m` | `material`, `roof-material`, `energy-settings` |
| `trees` | `points: [[lon, lat]]`, `height_m`, crown diameter `crown_m`, optional `id_prefix` and `model_id` (`archetype-broadleaf`, `archetype-conifer`, `archetype-columnar` or `archetype-palm`) | `height`, `crownDiameter`, `modelId`, `transmissivity` |
| `ground` | GeoJSON `polygon`, optional `material` and `props`. An ID selects all matching features across layers. To change one patch, add a polygon. | `material`, `albedo`, `irrigated`, `soil-moisture` |
| `installations` | `id`, `footprint`, `thickness_m`, [material preset](design-parameters.md#2-installations-canopies-sails-pergolas-pv) in `type`, optional `height_m` and `base_z_m` | `type`, `material` with `transmittance` |

Use a GeoJSON Polygon or MultiPolygon in longitude and latitude for
`footprint`. Both SDKs reject a bare ring. If you omit `footprint`,
the SDK expects `items: {id: mesh}`.

```json
{"op":"add","layer":"installations","id":"shade","type":"shade-sail-light",
 "height_m":3,"thickness_m":0.1,"footprint":{"type":"Polygon","coordinates":[[
 [16.372,48.209],[16.3722,48.209],[16.3722,48.2091],[16.372,48.209]]]}}
```

`height_m` raises the installation above its base (default offset 0 m).
Set `base_z_m` for the base elevation. To change light transmission,
use `set` with the installation `ids` and `props.material.transmittance`.
To replace `terrain` or `context`, give a whole city on a base without edits.

## Read and export

Reads start no job and default to `live`. Use a layer ID from `project.stats()`
or select `climate`, `period` and `scenario` with Python keywords or TypeScript `opts`.
For a time window, read `project.stats()[layer_id]["dims"]["period"]` (`"MM-DDTHH/MM-DDTHH"`). Use `period=""` for the yearly layer.
If several layers still match, Python lists them in a `ValueError`.
Saved cities do not store PV yield. Read `result.pv_yield` from a solar radiation area run.

| Python | TypeScript | Result |
|---|---|---|
| `stats(analysis)` | `stats(analysis)` | Statistics by layer. Omit the analysis for all result layers. |
| `area_stats(analysis, area, variant=..., climate=..., period=..., scenario=...)` | `areaStats(analysis, area, opts)` | Ground cells with values give `count`, `area_m2`, `unit`, `mean`, `min`, `max` and `percentiles` (5, 25, 50, 75, 90, 95). Class maps give `classes` (shares from 0 to 1) without a mean. A missing layer gives `count` 0 and `missing`. |
| `compare(area, analyses, period=..., scenario=..., climate=...)` | `compare(area, analyses, opts)` | Read `area`, `base`, `reach_m`, `analyses` and `rows`. Each row gives `variant`, `same_basis` and `reasons`. Its `stats[analysis]` gives the numeric statistics above, `classes` without a mean or `missing` for an absent layer. |
| `building_means(analysis)` | `buildingMeans(analysis)` | Area-weighted facade means or building energy totals. |
| `rooms(analysis)` | `rooms(analysis)` | Room results for indoor daylight or energy. |
| `points("daylight-factor")` | `points("daylight-factor")` | Sensor positions and values. Filter by area, building or room. |
| `surface_values(analysis, ids)` | `surfaceValues(analysis, ids)` | Pass building IDs from `building_means`. Python raises `ValueError` for an ID with no tile. Each face has an ID (`region`) and NumPy `values` of shape `(nv, nu)`. NaN means no value. |
| `export_geotiff(analysis, area, path, variant=...)` | `exportGeoTiff({ analysis, area, path })` | Ground raster for an outline or named area. In Node, `path` also writes files. |
| `export_surfaces(analysis, path)` | `exportSurfaces(analysis, path)` | Coloured GLB files by tile. With building IDs, one file includes the whole matching tiles. |
| `inputs(area, buffer_m=...)` | `inputs({ area, bufferM })` | Saved input layers and their frame. Change the design and pass the returned object in `edits`. |

The north-up float32 GeoTIFF covers whole tiles in EPSG:4326. Its extent
can exceed the sub-area. Use the file’s [georeference](interpretation/grid-conventions.md).
Cells outside the polygon or under masked buildings or roads contain NaN.
Python returns a `GisRaster` with file paths, `units`, `size` and `bounds`.
Read its `path` with rasterio to get an array.

For GLB, test a sample in your viewer. For maps, check the exported outline against the site.

## Manage variants

- `variants()` lists names, roots, bases, update times and gaps.
  `base_moved` means that the base changed or is gone.
- `promote("park")` makes the park live. It shares files and starts no job.
- `protect("park")` in Python guards against accidental changes.
  `on=False` lifts the guard. An explicit `override_protected=True`
  can bypass it. TypeScript has no public `protect` method. Use a read-only
  storage target (`project_target(..., scope="r")`) to prevent writes.
- `delete_variant("park")` or `deleteVariant("park")` removes the named
  variant. You cannot delete `live` this way.
- `prune()` lists unused files by default. Review the list before
  `prune(dry_run=False)` or `prune({ dryRun: false })`. It keeps recent
  files for 24 hours. Run it when no update, promote or delete of the
  project runs. An update can reuse an older file that no variant uses,
  and `prune` can then delete it.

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

`changed.area` covers edited objects. The result box (`area` at the top
level of each variant in `variants()`) covers the tiles computed again.
It can extend beyond the edit. The `reach_m` of 512 m in the comparison
is a guide to where to look outside the area. Check the [reach of the
edit](#edit-a-design) for each analysis.

## Import a finished run

To import a ground run later, keep `schedule = client.run_area(...)`. Poll
`client.check_area_state(schedule)` until the jobs finish. Then get
`merged = client.merge_area_jobs(schedule)`. `run_area_and_wait` returns only the merged result.

```python
results = [{"payload": request, "result": merged, "schedule": schedule}]
project.take_over(results=results, city=polygon, buildings=buildings, trees=trees,
                  ground=ground, installations=installations, variant=name, base="live")
```

In TypeScript, use `project.takeOver({ results, city: polygon, ... })`. Import the
original inputs and one entry per analysis. Each entry can include `origin`
for source facts (up to 8 KiB of JSON). The import starts no job.

- The ground grid must match the schedule and project grid and cover the city.
- For facades or roofs, give `payload` and `result`. Merge with `facade_layout=True`
  or `facadeLayout: true`, or give `values` and their matching `layout`.
- For energy, include the optional schedule to check alignment. For
  indoor daylight, give the finished JSON or daylight frame. In TypeScript,
  use the result bytes or an object that holds the frame.

The SDK refuses an empty list, a grid without a matching schedule or wall surface
temperature. Use `update` for walls. Facade imports fail for missing buildings or
values, frames over 0.5 m from the building or values on cells without sensors.
Missing tiles give `TAKE_OVER_GAPS`. Imported tiles have the reason `taken-over`
and stay while their inputs match.

If an edit reaches a tile with imported daylight readings, the SDK keeps
the old readings. Look for `DAYLIGHT_RESULT_OUTDATED` in the update and
`facts.outdated` on the layer in the viewer. Import a complete daylight
result for the new design into the same variant to replace the readings.

With no variant, the import creates `live` only if it does not exist.
Otherwise it creates a named variant. A duplicate unnamed import is
refused and gives the name. Specify `live` only to replace it.

Check the exact price before the first edit near imported wind. The fast price
can miss nearby tiles. After the edit, statistics and GeoTIFF values near
the boundary can differ from the map by up to 1.7 m/s. Check that strip
before you use the numbers.

## Recover a save

| Situation | What to do |
|---|---|
| No `variant` | A whole build writes `live`. An edit creates `edit-` plus eight hex digits from the base and edits. Read `variant` and `VARIANT_AUTO_NAMED`. Repeating the same unnamed edit reuses its name. |
| Named edit | `variant="live"` edits live in place. A second in-place edit applies twice. Check `updated` and `inputs()` before you repeat a move. |
| Add an analysis to an existing variant | Use `update(variant=v, payloads=[request])`. Omit `base` to keep edits and other analyses. A different `base` rebuilds the variant and discards its edits (`VARIANT_MADE_FROM_BASE` in `Update.warnings`). |
| Two writers | If two calls save one variant, the last save wins (`VARIANT_REPLACED_OTHER_RUN`). Reopen the saved inputs. |
| Failed tile | Inspect `AreaRunError.update` in Python. If the edit was saved, price and run `update(variant="park", edits=[])` or `update({ variant: "park", edits: [] })` to fill gaps. |
| Selected analyses only | `ANALYSIS_NOT_CHOSEN` marks gaps in the other affected layers. An empty edit list fills these gaps too. |
| Stopped run | In Python, accepted jobs finish and save. Look for `stopped` errors and gaps. Check `updating` if the run stopped between analyses. |

## Follow the files

Open `project.json`. Follow the variant pointer to its root and then
the layer links. Select layers by `kind` and `facts`. IDs are opaque.

- Use `role` for analysis, part, inputs or context. Link a part to its
  `parent`. For view-out, read `target` and `column`.
- Check `analysis`, `dims`, `unit`, `label` and `shown_by_default`.
- Follow `facts.tiles` for ground maps or 3D tiles. Use the SDK's readers
  for values. See the [viewer guide](sharing-and-report-pages.md#build-your-own-viewer).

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
| `share(site, project, kind="short")` | `share(site, { project, kind: "short" })` | Limit the link to a project or path. Short links are unlisted and last 24 hours by default, at most 7 days. |
| `shares()` | `shares()` | List long links. Set an expiry if access should end automatically. |
| `rotate_share(tid)` | `rotateShare(tid)` | Replace a link. Check `oldTokenRevocation`. If it is `pending`, call `revoke_share` on the old link until its state is `revoked`. |
| `revoke_share(tid)` | `revokeShare(tid)` | End access. If the state is `revoking`, call again until it is `revoked`. |
| `report_from_template` | `reportFromTemplate` | Give the name, template, projects such as `["city/centre"]` and page settings. The default access is public. `private` needs a password. |
| `remove_project(site, project)` | `removeProject(site, project)` | Deletes the whole project and its files. Check the site and project first. |

Keep read links private. Anyone with a link can read its scope.
See [Edit a project](https://infrared.city/docs/sdk/#edit-a-project),
[Build your own viewer](https://infrared.city/docs/sdk/#own-viewer)
and [Report pages](https://infrared.city/docs/sdk/#report-pages).
