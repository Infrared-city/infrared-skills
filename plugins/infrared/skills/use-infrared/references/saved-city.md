# Work with a saved city

A project keeps the site, settings and results. Try a park on a
variant and check the street temperatures before you make it live.
Reading the map starts no simulation.

## Contents

- [Choose a store](#choose-a-store) · [Build the city](#build-the-city) · [Price, cache and repeats](#price-cache-and-repeats)
- [Edit a design](#edit-a-design) · [Read and export](#read-and-export) · [Manage variants](#manage-variants)
- [Compare sub-areas](#compare-sub-areas) · [Import a finished run](#import-a-finished-run) · [Recover a save](#recover-a-save)
- [Create a report page](#create-a-report-page) · [Find a project](#find-a-project) · [Give read access](#give-read-access)
- [Build your own viewer](#build-your-own-viewer) · [Read the legend](#read-the-legend)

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
storage for a hosted [report page](#create-a-report-page).

A variant is a named design. `live` is the variant that every viewer shows.
The first build sets the coordinate frame and tile grid for all variants.
`base` selects the design to start from. Use 1 to 64 lower-case letters,
digits, underscores or hyphens for names. Use `label` for display text.

## Build the city

Use the site polygon as `city`. Measure meshes in metres from the
south-west corner of its bounds. The first build fixes this origin.
Check the [buildings, trees and ground](inputs.md#data-sources)
against the terrain.
See [Python](python/reference.md#saved-city) and [TypeScript](typescript/reference.md#saved-city)
for build and edit calls. Use the [UTCI](analyses/heat.md#thermal-comfort-index) and [sun hours](analyses/sun-and-solar.md#direct-sun-hours) requests for the example.

On a new project, omit `payloads` to save only the inputs. This starts no simulation.
To run a new analysis only on a new variant, pass the original layers to
`project.update(payloads=[request], city=polygon, layers=layers, variant=name, base="live")`.
This starts an area run. If the base lacks the layer, its row in `compare` shows `missing`.

For a weather analysis, set `climate` to a name of 1 to 64 lowercase letters
(a–z), digits, underscores or hyphens. The name distinguishes saved layers.
It does not change the weather, the job identity or an area run.

### Choose update options

| Python | TypeScript | Purpose |
|---|---|---|
| `city`, `payloads` | Same | Site outline and one request or a list. A new request replaces the saved one of the same type, surfaces, climate, period and scenario. The same analysis under another climate stays beside it. |
| `buildings`, `trees`, `ground`, `installations` | Same | You can also use these names in `layers`. |
| `layers` | Same | Include `terrain`, `context` and view targets (`areas` and `landmarks`) here. |
| `variant`, `base`, `area`, `edits` | Same | Destination, starting design, named sub-area and changes in order. |
| `label`, `meta` | Same | Display name and your JSON facts, up to 8 KiB for `meta`. |
| `refresh="all"` | `refresh: "all"` | Check the whole variant again and run changed tiles. |
| `height` | Same | Set the real height of model z = 0 for 3D layers. |
| `colours`, `colour_range` | `colours`, `colourRange` | Give one visual configuration per payload and choose the colour scale. |
| `context_reach_m` | `contextReachM` | Set the reach. The default is 600 m. |
| `terrain_context_margin_m` | `terrainContextMarginM` | Set the terrain margin in metres. |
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

Set `height` on the first build. Let `h` be the elevation of model z = 0
in metres. For a height above sea level (EGM2008), pass
`height={"h0_orthometric_m": h}`. If the terrain already uses these
elevations, pass `layers={"terrain": terrain}` and set `h` to 0.
For a height above the WGS84 ellipsoid, use `height={"base_m": h}`.
`update` and `take_over` inherit the base height. Without a base, terrain
or height, the SDK uses sea level (`HEIGHT_DEFAULT_SEA_LEVEL`).

## Price, cache and repeats

For an optional estimate, pass the same design and inputs to `price` and `update`. A price check
writes nothing and starts no simulation. The default is a fast estimate.
Use `exact=True` or `exact: true` on `price` for the full plan.

Read `tokens` for the estimate, `lines` for each analysis and `warnings`
for input problems. Check `exact` before you use the plan.

Inspect `kept` for saved results. Check `made_with_other_identity`
(`madeWithOtherIdentity`) before you compare designs. A saved result
can come from another SDK or model version. To reset a saved option,
give its default.

If the plan exceeds the limit, check whether the variant exists. After
an update, inspect `gaps` and `warnings`. Check `not_sent` (`notSent`)
for gaps marked `MAX_TOKENS_REACHED` before you use the map.

## Edit a design

Pick a fresh name for an alternative. By default, an edit checks tiles
within 128 m of the change. For sun, sky and daylight, it also checks
where a changed building casts shade, up to 512 m from the building.
For wind speed, the SDK redraws the changed tiles and one ring around them.

Check the update or optional estimate for `EDIT_NEAR_REACH`. More distant tiles
keep their saved values. For the full reach, use `refresh="all"`
(TypeScript `refresh: "all"`) on the update and any estimate.
The SDK checks the whole variant and reuses tiles whose inputs still match.

Start with a complete `live` build. Check that the polygon contains the
tree. Adjust the tree position to fit your site. By default, `project.price` checks each saved analysis for the edit.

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
| `installations` | `id`, `footprint`, `thickness_m`, [material preset](inputs.md#installations) in `type`, optional `height_m` and `base_z_m` | `type`, `material` with `transmittance` |

Use a GeoJSON Polygon or MultiPolygon in longitude and latitude for
`footprint`. Both SDKs reject a bare ring. If you omit `footprint`,
the SDK expects `items: {id: mesh}`.

`height_m` raises the installation above its base (default offset 0 m).
Set `base_z_m` for the base elevation. To change light transmission,
use `set` with the installation `ids` and `props.material.transmittance`.
To replace `terrain` or `context`, give a whole city on a base without edits.

## Read and export

Reads default to `live`. Use a layer ID from `project.stats()`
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
| `surface_values(analysis, ids)` | `surfaceValues(analysis, ids)` | Pass building IDs from `building_means`. Python raises `RuntimeError` for an ID with no tile. Each face has an ID (`region`) and NumPy `values` of shape `(nv, nu)`. NaN means no value. |
| `export_geotiff(analysis, area, path, variant=...)` | `exportGeoTiff({ analysis, area, path })` | Ground raster for an outline or named area. In Node, `path` also writes files. |
| `export_surfaces(analysis, path)` | `exportSurfaces(analysis, path)` | Coloured GLB files by tile. With building IDs, one file includes the whole matching tiles. |
| `inputs(area, buffer_m=...)` | `inputs({ area, bufferM })` | Saved input layers and their frame. Change the design and pass the returned object in `edits`. |

The north-up float32 GeoTIFF covers whole tiles in EPSG:4326. Its extent
can exceed the sub-area. Use the file’s [georeference](results.md#export).
Cells outside the polygon or under masked buildings or roads contain NaN.
Python returns a `GisRaster` with file paths, `units`, `size` and `bounds`.
Read its `path` with rasterio to get an array.

Use the exact facade layer ID, for example
`project.export_surfaces("sky-view-factors:surfaces", path)`.
The ID `sky-view-factors` selects the ground layer in this example.
`surface_values` returns face values without geometry or frames.
You need a matching layout to place the cells.

The GLB from `export_surfaces` requires `EXT_meshopt_compression` and
`KHR_mesh_quantization`. It also contains `EXT_structural_metadata`.
Rhino 8 and Blender 4.5 cannot import this file directly. Decode it first
with `gltf-transform` or `gltfpack`. Check the colours and scale after
conversion. For a run, use [render buffers](results.md#render-buffers)
to keep the cell layout and values. For maps, check the outline against the site.

## Manage variants

- `variants()` lists names, roots, bases, update times and gaps.
  `base_moved` means that the base changed or is gone.
- `promote("park")` makes the park live. It shares files and starts no simulation.
- `protect("park")` in Python guards against accidental changes.
  `on=False` lifts the guard. An explicit `override_protected=True`
  can bypass it. TypeScript has no public `protect` method. Use a read-only
  storage target from `await client.storage.projectTarget(site, project, "r")` to prevent writes.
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
   This is an update. You can set a token limit for the area where the designs meet.

`changed.area` covers edited objects. The result box (`area` at the top
level of each variant in `variants()`) covers the tiles computed again.
It can extend beyond the edit. The `reach_m` of 512 m in the comparison
is a guide to where to look outside the area. Check the [reach of the
edit](#edit-a-design) for each analysis.

## Import a finished run

To import a ground run later, keep `schedule = client.run_area(...)`. Poll
`client.check_area_state(schedule)` until the jobs finish. Then get
`merged = client.merge_area_jobs(schedule)`. `run_area_and_wait` returns only the merged result.

In TypeScript, use `project.takeOver({ results, city: polygon, ... })`. Import the
original inputs and one entry per analysis. Each entry can include `origin`
for source facts (up to 8 KiB of JSON). The import starts no simulation.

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

You can request an exact estimate for imported wind edits.
After the edit, compare the map with the statistics and GeoTIFF
values near the tile boundaries. They can differ there.

## Recover a save

| Situation | What to do |
|---|---|
| No `variant` | A whole build writes `live`. An edit creates `edit-` plus eight hex digits from the base and edits. Read `variant` and `VARIANT_AUTO_NAMED`. Repeating the same unnamed edit reuses its name. |
| Named edit | `variant="live"` edits live in place. A second in-place edit applies twice. Check `updated` and `inputs()` before you repeat a move. |
| Add an analysis to an existing variant | Use `update(variant=v, payloads=[request])`. Omit `base` to keep edits and other analyses. A different `base` rebuilds the variant and discards its edits (`VARIANT_MADE_FROM_BASE` in `Update.warnings`). |
| Two writers | If two calls save one variant, the last save wins (`VARIANT_REPLACED_OTHER_RUN`). Reopen the saved inputs. |
| Failed tile | Inspect `AreaRunError.update` in Python. If the edit was saved, run `update(variant="park", edits=[])` or `update({ variant: "park", edits: [] })` to fill gaps. |
| Selected analyses only | `ANALYSIS_NOT_CHOSEN` marks gaps in the other affected layers. An empty edit list fills these gaps too. |
| Stopped run | In Python, accepted jobs finish and save. Look for `stopped` errors and gaps. Check `updating` if the run stopped between analyses. |

## Create a report page

Use Infrared storage for reports and read links. See [Python](python/reference.md#sharing) and [TypeScript](typescript/reference.md#sharing).

A report opens at `https://<name>.infrared.report` after review.
Wait until `review` clears before you share the URL. Choose an available
name with lower-case letters, digits and hyphens.

New reports default to public access. The free plan permits only
private reports. On that plan, set `access="private"` and supply
a password when you create the report.

Read the password from a secret store. Give it to the reader separately.
TypeScript uses `reportFromTemplate`. The page loads the first project
when it opens, so a new variant needs no new publication.

Read `review` with `client.storage.reports()`.

| State | What the reader sees |
|---|---|
| `review` | The check is still running. Check again later. |
| `held` | The previous version stays online. Read `reasons`. |
| `None` or `null` | The new version is online. |

If all analyses disappear, check every layer in the project. One ground
layer without a tile index can fail validation for the whole city.
Changing the selected variant leaves the broken layer in place.

Use `edit_report_page` for labels and titles, `update_report_projects`
for the list of cities and `rollback_report` for a previous version.
For a custom design, download the template with `report_template`,
edit its files and use `publish_report`. Read project data under
`/_data/<site>/<project>/` on the page host. Keep API keys on the server.

## Find a project

The first save to Infrared storage lists the site and project in
`client.storage.sites()` and `client.storage.projects(site)`. If a
listing fails, check the update warnings. The save can still succeed.
Use `project_target(site, project, scope="r")` or
`projectTarget(site, project, "r")` for temporary read access.
The default scope allows writes.

## Give read access

Anyone with the URL can read the shared data. Limit the scope and
duration. Store the URL securely. The response contains a secret token.
Do not log or paste it.

Long links appear in `shares()` and have no expiry unless you set one.
Short links are unlisted and last one day by default, up to seven days.
After `rotate_share`, check `oldTokenRevocation`. If it is `pending`,
call `revoke_share` with the old ID until the state is `revoked`.

## Build your own viewer

Follow `project.json` → `v/<variant>.json` → `root` → `layers[].facts.tiles`.

1. Read the site frame in `project.json`. Open the selected variant file, for example `v/live.json`, in the same store. Only the variant file contains the `root` link.
2. Open that root. Resolve each relative link against the file that contains it. Keep links inside the store. File names can change with content.
3. Select a layer by `kind`, `facts.role` and `facts.analysis`. For a part, follow `facts.parent` to its analysis. For view-out, read `target` and `column`.
4. Match `climate`, `period` and `scenario` in `facts.dims`. A wind scenario can give reference speed and direction. An automatic heat-wave period is `hottest-7-days`. Check the unit and [legend](#read-the-legend).
5. Open `facts.tiles` for that layer. If the link is missing, show the reason. Read the encoding, `lo`, `step` and `nodata.code` from `facts.values`.

**Ground.** The index lists lossless WebP value tiles in Web Mercator.
Open every PMTiles archive in `files`. One can cover zooms 12–14 and
another 15–16. Check each header's `minZoom` and `maxZoom` because
`facts.zooms` can omit levels. For `value_u16_webp`, read the pixel bytes
as `code = 256 * R + G`. Skip 65535. Use `value = lo + step * code`.

**Facades and walls.** The link opens a 3D Tiles 1.1 tileset. Each GLB
needs a reader for `EXT_meshopt_compression` and `KHR_mesh_quantization`.
The material uses `KHR_materials_unlit`. Its
`EXT_structural_metadata` property texture holds `value` and the
`no_value` mask. For `value_u8_png`, use R and skip 255. For
`value_u16_png`, `code_bytes` gives the high and low bytes. Decode as
for 16-bit ground tiles. A nonzero mask means there is no reading.
Apply the legend in a shader. See the [viewer recipes](results.md#saved-value-tiles)
and the [iTwin alternative](platforms/itwin.md#draw-results).

For a fast CesiumJS viewer, see the [fast viewer recipe](recipes/fast-saved-city-cesium-viewer.md).

The SDK has no typed tile reader. A viewer reads the files directly.
For tables, arrays or exports use [project reads](#read-and-export).

## Read the legend

Read `facts.legend`. Branch on `legend.kind`. A class legend has no `stops`.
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
