# Run a simulation with the SDK

Use an area run for a site, a single request for points or one room model,
and a saved city for repeated edits. Choose the [analysis](../SKILL.md#simulations)
by question, unit and sensor position.

## Contents

- [Choose a call](#choose-a-call) · [Request and call arguments](#request-and-call-arguments) · [Tiles and results](#tiles-and-results)
- [Estimates and limits](#estimates-and-limits) · [Progress and timeouts](#progress-and-timeouts) · [Save and resume](#save-and-resume)
- [Webhooks](#webhooks) · [Errors and recovery](#errors-and-recovery) · [Warnings](#warnings)
- [Migration](#migration)


## Choose a call

| Task | Python | TypeScript |
|---|---|---|
| Wait for a merged area | `run_area_and_wait` | `runAreaAndWait` |
| Keep a run across a restart | `run_area` | `runArea` |
| Check jobs | `check_area_state` | `checkAreaState` |
| Merge a ground result | `merge_area_jobs` | `mergeAreaJobs` |
| Build or edit a [saved city](saved-city.md) | `project.update` | `project.update` |

For a script or notebook, start with the [Python](python/quickstart.md)
or [TypeScript](typescript/quickstart.md) sky view example.
It uses one closed building and needs no weather. A run uses tokens.
For a worker or server, see [architecture patterns](architecture-patterns.md).
Keep one client per process or user session. Close the Python client at shutdown.
In TypeScript, call `await initializeCore()` once in each thread.

## Request and call arguments

![One run with inputs, tiles and a ground grid](images/run-model.svg)

Set `analysis_type` in Python or `analysisType` in TypeScript to the analysis ID.
Use only fields for that model. A misspelt field can fail Python validation.
TypeScript can drop an unknown top-level field and use a default.

| Where | What to supply |
|---|---|
| Request (payload) | Model, weather, `time_period`, physics, thermal controls, `analysis_surfaces`, `ground_geometry` and `context_geometry` as applicable |
| Area call | Request, `polygon` and layer arguments such as `buildings`, `vegetation` and `ground_materials`. TypeScript takes an options object. |
| Installations | Choose one place. Use a call argument, an entry in `layers` or the request field. Two copies fail. |
| Single scene | Supply the model geometry on the request. For points use `geometries`. For rooms use [nested entities](analyses/interior.md). |

Use site metres for meshes and longitude and latitude for the polygon,
tree points and ground patches. Draw the [inputs](inputs.md) over the
source model. Verify the origin and north in plan and the height in section.
For a weather analysis, record the source and local hours.
For example, a summer window and an annual window can give different
wind comfort classes at the same entrance.

## Tiles and results

The SDK cuts the polygon into tiles. It moves the geometry to each
tile's frame and skips empty tiles. A ground tile spans 512 m.
The merged raster has 1 m cells. Wind tiles overlap. The SDK blends
wind speed along the wind direction.

To reuse one geometry upload in Python, pass a list of requests as the
first argument. Results follow request order. Keep a separate schedule
for each analysis if you submit the list with `run_area`.

| Result | What to keep |
|---|---|
| Ground | One merged grid per run, actual bounds, mask and legend. Row zero is south. |
| Surface | One set of sensor grids and building aggregates. Keep the matching layout for drawing. |
| Solar panels | `pv_yield` by installation ID and side on the area result. |
| Points | Original positions and `output` values in the same order. |
| Interior | Sensor positions, room or zone IDs, building IDs and units. |
| Every run | Warnings, input revision, weather source, settings and period. |

Use the [result readers](results.md) before you draw or export values.
A ground map and a facade map need separate requests.
A saved project can hold both. To [import a ground result](saved-city.md#import-a-finished-run),
keep its original schedule.

## Estimates and limits

Estimates and token limits are optional. A preview starts no simulation.
It can help you choose a site size, a physics tier or a sensor spacing.
For a representative estimate, supply the same polygon, request and layers
as the run. Without `payload` a Python preview can estimate a wind grid.

| Step | Python | TypeScript |
|---|---|---|
| Preview the area | `client.preview_area(polygon, payload=request, exact=True, **layers)` | `await client.previewArea(polygon, { ...layers, payload: request, exact: true })` |
| Read the estimate | `preview.estimated_cost_tokens` | `preview.estimatedCostTokens` |
| Limit the run | `max_tokens=budget` | `maxTokens: budget` |

The default preview is fast. Set `exact` for the full plan.
For a room request use `client.analyses.preview_parts`.
For an edit use [project.price](saved-city.md#price-cache-and-repeats).
To budget several analyses, include every request and variant.
A missing estimate does not mean zero cost.

A token cap covers initial submissions. Set `retries=0` if the limit
must also exclude automatic retry rounds. After a stop, check accepted
jobs and any gaps. Earlier analyses can still be active.

### Choose the level of detail

Start with a small area of the same model. Site area alone can give a
poor estimate of work. Check the largest tile and the number of surfaces.
Halving `surface_grid_size` can give about four times as many cells.
Each small facet can need a whole sensor cell. Changing target buildings,
landmarks or spacing can change the plan.

The SDK splits or refuses oversized inputs. Check the warnings.
For large facade jobs, simplify the mesh, increase spacing or reduce
`max_sensors_per_job` if the plan underestimates the count.
Queue large merges to limit peak memory.
If status calls return HTTP 429, reduce `max_requests_per_second`
(`maxRequestsPerSecond`) and let the SDK poll.

## Progress and timeouts

Use `on_progress` with the waiting call. Read `succeeded` and `total`.
In TypeScript, read `completedCount` and `totalCount` in `onProgress`.
To silence the default progress text, pass an empty callback.

The waiting call retries failed tiles once by default. A second retry
loop can submit a new run. If a tile still fails, Python raises
`AreaRunError` without a merged map. Inspect `failed_jobs` and `failed_tiles`.

The Python area timeout defaults to 3600 seconds. A timeout ends the wait.
Jobs can continue. Keep `area_state` and the schedule.
See [Python examples](python/reference.md#jobs-and-recovery)
and [TypeScript examples](typescript/reference.md#jobs-and-recovery).

## Save and resume

1. Submit with `run_area` or `runArea`. Record each accepted job ID and
   tile immediately in `on_accepted` or `onAccepted`. This protects the IDs
   if the process stops during submission.
2. Save the returned `AreaSchedule` with the original request and layers.
   Use `to_dict` and `AreaSchedule.from_dict` with JSON in Python.
   Use `areaScheduleToJSON` and `areaScheduleFromJSON` in TypeScript.
3. Reload the schedule and check the state. In Python reuse a `known`
   dictionary between state checks. Wait for all jobs to finish.
4. Merge successful jobs when the schedule is complete and has no failures.
   For failed tiles use `retry_from` or `retryFrom`. Python `run_area`
   has no `retries` option. Save the new schedule.
5. Store the merged result separately. Use `result.to_dict()` where
   available. A schedule holds job information only.

- **Keep the original outline.** Changing it can start a full run
  (`RESUME_AREA_CHANGED`). With `retry_from`, edits can start new jobs
  for changed tiles. A change to weather or settings can affect all tiles.

- **`failed_submissions`** are tiles whose submit failed. `retry_from` sends them again.
  **`uncertain_submissions`** can already have a job. Resume with the saved
  schedule before you consider a fresh submission.
- **Ctrl-C or a stopped thread** during submission can give you
  `exc.partial_schedule`. Pass it to `retry_from=` to resume the run.
- **Facade and roof runs:** merge in the process that submitted. Another process gets the
  values, but `columns.render_buffers()` then needs the saved layout ("Serve many users" in the guide).
- **A schedule that you will not merge:** call `client.forget_schedule(schedule)`.

TypeScript `AreaTimeoutError` and `AreaRunAbortedError` carry `partialSchedule`.
For unused captures call `client.jobs.captures.forgetSchedule(schedule)`.
For saved edits, [repair gaps](saved-city.md#recover-a-save). Repeating an in-place move can move a building twice.

## Webhooks

Register your HTTPS receiver once with `client.webhooks.register`.
Select `production` or `development`. Set `webhook_url` and `webhook_events`
on submission for success and failure events.
A waiting call still waits when you add a webhook.

Check the Standard Webhooks signature on the raw body and headers before
you parse JSON. Keep the signing secret on the server. Reject an invalid
signature. Ignore duplicate `webhook-id` values.
Queue verified events and reply quickly. A delivery reports a job event.
Collect events, check the schedule once and merge with the SDK when complete.
See [Python](python/reference.md#webhooks) and [TypeScript](typescript/reference.md#webhooks).

## Errors and recovery

Separate input validation, HTTP transport and server job failures.
Python checks the request at construction and the polygon at preview or run time.
A lost reply can leave an active job. Check the schedule before you retry.

| Exception | Meaning | What to do |
|---|---|---|
| `ValidationError` (pydantic) | Bad request field | Fix the value |
| `PolygonValidationError` | Invalid polygon | Check the ring and coordinate order |
| `AreaRunError` | A tile failed after the retry (`failed_tiles`, `failed_jobs`) | Read the tile errors, fix and resume |
| `AreaTimeoutError` | `area_timeout` passed (`area_state`) | Raise the timeout, or use `run_area` and check later |
| `PartsRunError` | An interior run in parts failed (`schedule`) | `run_and_wait(request, retry_from=exc.schedule)` |
| `JobFailedError` | One job failed on the server (`job_id`, `error_message`) | Read the message before you retry |
| `JobSubmitError` | Submit failed (`status_code`, `retry_after`) | See the HTTP table |
| `AmbiguousSubmitResponseError` | The submit answer was unclear | Check `uncertain_submissions` |
| `ResultsDownloadError` | A download failed | Usually network. Try once or twice more |
| `WeatherServiceError` | Weather catalog failed (`retry_after`) | The SDK already retried 3 times |
| `EpwParseError`, `WeatherModelInputsError` | Bad EPW, or the weather cannot feed the model | Use an hourly EPW with 8760 rows (8784 in a leap year) |
| `GeodataDependencyError` | Missing geodata dependencies | [Install the geodata extra](../SKILL.md#preview-install) |
| `BigPayloadError` family | A large upload failed (`code`: `REF_TOO_LARGE`, `REF_EXPIRED`, ...) | Weld and simplify meshes. Expired links retry by themselves |

Base class of all job errors: `InfraredJobError`. The big-payload errors are not in that family.

### HTTP responses

| Code | Cause | Action |
|---|---|---|
| 401, 403 | Bad or missing key | Fix `INFRARED_API_KEY` before retrying |
| 402 | No credits | The SDK stops sending tiles. Earlier tiles can still run. Add credits, then retry |
| 413 | Request too large | Weld meshes, simplify, or cut the area |
| 422 | The server refused the input | Read the message (below) |
| 429, 5xx | Rate limit or server error | The SDK retries |

### HTTP 422 and worker messages

| Problem | What to do |
|---|---|
| Too many facade sensors | Raise `surface_grid_size` |
| `not seated on the terrain` | `terrain_alignment="assume-aligned"` and the model sits off the terrain. Use `"auto-align"` |
| Missing weather data | The weather arrays were left out. Build the request with `from_weatherfile_payload` |

For thermal comfort, check the weather for these errors.

- a weather series has not exactly one value for each hour of the window;
- an entry is not a number;
- all air temperature values, or all humidity values, are null;
- the `utci-output` value is unknown.

Fix the series before you retry (use `from_weatherfile_payload` with the same `TimePeriod`).

## Warnings

Read `result.warnings` even after success. Python also uses `warnings.warn`
and the SDK logger. Look for a code and message. A warning can mean the
model changed an input. Check that the run still answers the question.

| Code | Meaning |
|---|---|
| `WIND_SPEED_MISSING` | Null wind hours were filled by interpolation. |
| `TEMPERATURE_MISSING`, `HUMIDITY_MISSING` | Null hours were filled. |
| `UTCI_INPUT_OUT_OF_RANGE` | Hours were clamped: air temperature -50 to 50 C, mean radiant minus air -30 to 70 K, wind 0.5 to 17 m/s, vapour pressure up to 5 kPa. The text gives the share of hours. |
| `WIND_SPEED_NEGATIVE` | A negative wind speed. The model used its absolute value. |
| `BUILDING_HEIGHT_CLIPPED_FOR_WIND` | A geometry is taller than 100 m. The wind model clips it. |
| `DAYLIGHT_NO_SUN_HOURS` | No sun in the window (polar night). The result is 0 %, not an error. |
| `MATERIAL_IGNORED_BY_MODEL` | A building `material` went to a model that does not read it (for example, sun hours or SVF). It has no effect. |
| `MATERIAL_FIELD_INVALID`, `MATERIAL_PRESET_UNKNOWN` | A material field was removed, or an unknown preset became `default`. |
| `INSTALLATION_DROPPED` | An installation has no effect and was dropped. |
| `INSTALLATIONS_WIND_NOT_MODELLED` | UTCI or TCS with sails, meshes or screens: the pieces change the radiation, not the wind. State this limit in the report. |
| `ROOF_MATERIAL_ADVANCED_ONLY` | `roof-material` was sent with `physics` = `standard`. It was ignored. Use `advanced` (default), or remove it. |
| `LOCAL_WIND_UNAVAILABLE` | The analysis uses the supplied weather wind. Check whether you need local wind before you use the result. |
| `PHYSICS_TIER_RETIRED` | A retired `physics` value ran as `standard`. |
| `TREE_SIZE_DEFAULTED` | Check invalid or missing [tree sizes](inputs.md#trees). |
| `INSTALLATIONS_NOT_SUPPORTED`, `LAYER_NOT_SUPPORTED` | Layer or installation group not supported by the target model (dropped before run). |
| `MATERIAL_FIELD_UNKNOWN`, `MATERIAL_INVALID`, `MATERIAL_KEY_MISSPELT`, `MATERIAL_PRESET_MISSING`, `MATERIAL_ROOF_PRESET_ON_FACADE` | Material checks before submission (model-dependent warnings carry a `<model>: ` prefix). |

The SDK checks materials before the run. Its texts have the shape
`CODE (group, n entries, e.g. ids): text`, for example `MATERIAL_NOT_SUPPORTED (installations,
9 entries, e.g. sail, ...)`: the model does not read `material` (sky view factor, sun hours),
so check the shade from the shape separately.

### Checks after a warning

- An out-of-range latitude raises `PolygonValidationError`. Swapped values within range can give `NO_BUILDINGS_AT_PLACE`. Check the site and `result.bounds` even without a warning.
- Use degrees Celsius. Fahrenheit inputs can produce clamped UTCI hours. Confirm weather station distance and wind directions.
- Inspect [ground overlaps](inputs.md#ground-materials), [installation effects](inputs.md#installations) and the [thermal tier](analyses/heat.md#thermal-comfort-index).
- If an input had no effect, correct it before you compare variants.
- Inspect stored results and the affected orientations before you submit another job.

## Migration

| Code or data from an older SDK | What to do now |
|---|---|
| Older packages from PyPI or npm | [Install the preview](../SKILL.md#preview-install) and check the package in the host. |
| Separate internal gains and `ach_natural` | Under `energy_settings.occupancy`, give the total heat from people, lights and equipment in `internal_gains` (W/m²). Convert the supply air flow to `ventilation_per_floor_area` (m³/(h·m²)). |
| Monthly energy requests | The service refuses them. Use the hourly room model with location and a full year of hourly weather. Recompute the baseline. |
| `solar_model`, `thermal_model`, `system-efficiency`, `unzoned-interior-b` | Remove these inputs. Unknown fields fail validation. |
| Indoor `spatial_volumes`, `target` and `exterior_ground_reflectance` | Use `rooms`, `building_id` and `ground_albedo`. |
| `opening_factor`, `floor_index` or `floor_uuid` | Use `glazing_transmittance` and a list such as `floors=[0]`. |
| `emit_cell_tris=True`, `SurfaceTriangles` or `SurfaceSensorGrid.triangles()` | Check `CELL_TRIS_REMOVED`. Use `result.columns.render_buffers()` or `surfaceRenderBuffers(columns)`. |
| `transport="json"` for area runs | The SDK warns `TRANSPORT_JSON_REMOVED`. Remove the option. |
| Incompatible saved schedules | `SCHEDULE_FROM_OLDER_SDK` prevents a retry. Start a fresh run. |
| Saved cities in an unsupported format | Rebuild from the inputs. Use `client.project` for 3D tiles. |
| An edit with no variant changed `live` | It creates a named variant. Set `variant="live"` only to edit the live design. |
| Wind speed or direction outside the range | Wind speed must be above 0 and at most 30 m/s. Give the direction in whole degrees from 0 to 360. |
| Wind with `terrain_alignment` | Wind uses height above ground and ignores this option. |
| Wind and pedestrian comfort baselines | Recompute with blended fields. |
| Default thermal physics | The default is `advanced`. Set `standard` explicitly to keep that tier. Check roof and ground materials. |
| Local shade only | Check `far_context`. Tall buildings can affect results at a distance. |
| Tree feature collections and building parts | Trees now count. Check tree sizes, building IDs and the height of the highest part after a merge. |
| Saved results from an older SDK | Check [saved results](saved-city.md#price-cache-and-repeats) before you compare designs. |
| `preview_area` or `previewArea` as a full plan | The default is a fast estimate. Request `exact` and await the TypeScript call. |
| Tile limits, `max_workers`, `job_timeout` or `batch_submit` | Remove these controls. They have no effect and give a `DeprecationWarning` or a `TypeError` on `Project.update`. Optionally use `max_tokens` for cost and `area_timeout` for time. |
| Jobs above the cap treated as failures | Check `not_sent` or `notSent` on an update. An area run can stop after earlier analyses have started. |

The daylight factor request still accepts `global_transform`.
See the [SDK guide](https://infrared.city/docs/sdk/), [cost and retry](https://infrared.city/docs/sdk/#cost-and-retry),
[Python API](https://infrared.city/docs/sdk/python/) and [TypeScript API](https://infrared.city/docs/sdk/api/typescript/).
