# Design an Infrared app and run the SDK

Read this before you build an app, plugin, dashboard or report that shows
Infrared results to people. It is platform-neutral. For a host, also read
the [host guide for your application](../SKILL.md#what-do-you-want-to-do).

## Contents

- [Workflow](#workflow) · [App parts](#app-parts) · [Choose studies](#choose-studies)
- [Result dimensions](#result-dimensions) · [Ways to organise results](#ways-to-organise-results) · [Run state](#run-state)
- [Check the controls](#check-the-controls) · [Before you show the app](#before-you-show-the-app) · [Choose where to run the SDK](#choose-where-to-run-the-sdk)
- [Browser drawing](#browser-drawing) · [Workers](#workers) · [Responsiveness and caching](#responsiveness-and-caching) · [Users and storage](#users-and-storage)

## Workflow

Start with the decision the user must make. For example, will the
bedroom get too hot in 2050, and which change will help?

- [ ] Identify the users and write two to four user stories.
- [ ] Choose the [app parts](#app-parts) each story needs.
- [ ] Select [studies](#choose-studies) and the variants to run.
- [ ] List the [dimensions](#result-dimensions) of each result.
- [ ] Choose a [layout](#ways-to-organise-results) and a [run state](#run-state).
- [ ] Show a one-page design with real labels and values at two widths.
- [ ] [Test the controls](#check-the-controls) on a saved project.
- [ ] [Inspect every mode](#before-you-show-the-app) with real results.

## App parts

Pick only what a user story needs.

| Part | Answers | Pays off when | Skip when |
|---|---|---|---|
| Site risk report | What threatens this place today and in 2050? | First visit; risk managers | The user only compares designs |
| Studies | Which questions we simulate, with which weather and time and run options | Several studies; users start runs | One fixed, read-only study |
| Results | How bad, where, when? | Always | — |
| Design options and operations | What helps? | A decision between measures | Monitoring only |
| Comparison | How much better is B than A? | Adaptation decisions | One design |
| Live (forecast or replay) | What happens in the next hours? | Operators, events | Planning only |
| Story or tour, report export | Show findings to others | Meetings, approvals | Daily tools |
| Input check | Is the model placed, scaled and mapped right? | Before every paid run | — |
| Provenance | Can I trust this number? (analysis, weather file, assumptions) | Any verdict | Sketches |
| Alerts, portfolio, cost and carbon | Thresholds; worst site; payback | Operators; owners of many sites; investment | One site, comfort only |
| Agent commands | The same flows for an AI agent | Automation | Cheap if the UI already uses commands |

Link the parts: a report finding opens the study that tests it; a study
opens its results; a map caption names the study, condition and option.

## Choose studies

A study is a question with fixed conditions (weather, time) and a set of
analyses. Start with the studies that answer the user's decision, and run
every sensible variant of them: missing combinations make comparisons hard
to read. Drop invalid combinations (AC with windows open). Use these studies to screen designs. For compliance use a certified method.

| Study | Analyses and time | Variants worth running | Show | Limits |
|---|---|---|---|---|
| Overheating | [`energy-balance`](analyses/interior.md#energy-balance) with a full weather year. Use the same week in a future file | Designs × operations. Use heat-wave `solar_shading` for blinds and shutters and `installations` for fixed shading | Hottest room peak, air Kelvin-hours above 26 and 31 °C, hot nights, room chart | A typical year's hottest week is not an extreme heatwave. Name how the future file was made. For a verdict use an adaptive-comfort method (EN 16798-1, CIBSE TM52/TM59) |
| Annual energy | `energy-balance`, full year, today and future | Designs; operations only as fixed schedules | Heating and cooling separately, monthly bars | Schedules are assumptions; say so |
| Daylight | `daylight-factor`, no weather | Only what changes daylight (glazing, shading) | Mean per room, grid on the floor | Says nothing about direct sun, glare or annual autonomy |
| Outdoor heat | `thermal-comfort-index` (UTCI) for a hot window; `thermal-comfort-statistics` for hours | Trees, shade, surfaces | Map and zone values | Include the buildings and trees that shade the area |
| Sun and shade | `direct-sun-hours` summer and winter day | Massing, trees | Hours map | Cheap context for heat and gardens |
| Pedestrian wind | `pedestrian-wind-comfort` (Lawson) over a year, or `wind-speed` per direction | Building massing and trees | Comfort classes at entrances and corners | Wind analyses remove installations, including screens. |
| Solar | `solar-radiation` on roofs and facades | Roof layout | kWh/m² per roof | — |

Before you compare options, check that the maps line up. Use the same
area, period, units and scale. Explain the uncertainty in the results.

Choose grid size and dates for the question and the limits of each model.
For a future climate, supply a generated or modified EPW. Show its source and method.

## Result dimensions

One value depends on many choices. Classify each once for this app and
use the same names in data, storage keys and UI. Which SDK inputs each
design option or operation can change: [design inputs](inputs.md#design-variants).

| Dimension | Examples | Usually | New run? | Changed by |
|---|---|---|---|---|
| Site and context | Location, terrain, neighbours, existing trees | Fixed | Yes | Project |
| Model version | Changeset, CAD revision | Hidden, stored with the run | Yes | Edits |
| Design option | Extension, canopy, new trees, roof insulation, solar glass | Design option | Yes | Planner |
| Operation | Blinds, night ventilation, window opening, AC setpoint | Operation, nested under a design | Yes | Occupant, daily |
| Climate and event | Today, 2050, hottest week, design storm | Condition (part of a study) | Yes | Study author |
| Time window | Hour, week, year, forecast hours | Condition | Yes | Study author |
| Analysis and statistic | UTCI p90, room peak, annual kWh | Analysis | Often shares a run | Reader |
| Scope | Whole house, room, zone, ground, facade, hour | Scope | Usually no | Reader |
| Provenance | SDK version, weather file, units, time zone | Hidden, in details | — | Run |

For each design option, call `update` on a [saved-city variant](saved-city.md#compare-sub-areas),
then call `compare` on the same sub-area.

Items that can sit on more than one axis; decide from the user stories:

- **2050.** A condition for a planner who compares; the fixed context for
  an investor who only looks at 2050.
- **Window opening, blinds, night air.** Input changes, so some tools call
  them design variants. They cost nothing to build, change daily and
  combine with every design: treat them as operations under a design.
  A built item (automatic shutters) is a design option.
- **AC.** An operation when it is a setting; a design option when the
  question is whether to install it.
- **Trees.** Design option when planned, context when existing.
- **Occupancy.** Context when fixed by use; operation when the user can
  change it.

By default one control changes one dimension. Merge on purpose only (a
preset such as "Summer night, blinds closed") and label what it sets.

## Ways to organise results

| Choice | Options | Trade-off |
|---|---|---|
| Navigation | Workflow tabs (Site · Studies · Results · Live); one scroll dashboard; map first with a floating inspector; a question wizard | Tabs suit many studies; a dashboard suits readers; map-first suits "where"; a wizard suits one decision |
| Results layout | Sections per study with one card per metric; options × analyses grid; ranked comparison table; topic groups | Study sections keep the project's own structure; a grid compares but is dense; a ranking hides maps; topic groups invent a second structure |
| What-if choices | Side rail with a value per row; pill bar; drop-down; grid columns | A rail shows many values but needs width; pills wrap and mix with other rows; drop-downs suit long lists (rooms) |
| Moving between results | Back to overview; previous/next and a jump list in the detail view; tabs per result | Previous/next keeps the reader in place |
| Selection state | One shared selection object; a route or URL; per-component state; auto-jump to the first result | One object or a route is restorable and agent-friendly; per-component state causes jumps; auto-jump changes the user's question |

Choose by primary user:

| User | Often works |
|---|---|
| Homeowner, one decision | Question first, one results page, options with values |
| Planner comparing measures | Studies + results with options and A/B difference maps |
| Venue operator | Live first: forecast, alerts, time scrubber |
| Risk manager | Site report first, hazards linked to studies |
| Engineer | Results with inspector, room and surface scope, export |

## Run state

Runs move `draft → queued → running → done | failed | cancelled`.
Save the model revision, design, weather file, time window and analysis
settings with each result. When a user opens a run or changes an input,
compare the current inputs with the saved ones. Mark the result as
outdated if they differ and show what changed. For imported daylight,
also check [the layer status](saved-city.md#import-a-finished-run).

An optional estimate can show the cost to update missing or outdated results. Show a missing
result, a failed run and a zero value separately.

## Check the controls

Check these actions on a real saved project.

1. When the user changes a design, operation or comparison, keep the
   study, metric, room, scroll position and open detail.
2. A missing run says what is missing and offers Run. It does not blank
   other studies or switch to another study.
3. Navigation and header do not move between modes.
4. Every editor has a visible Back that restores view and scroll.
5. Reopening a project shows the same values, whatever order the data
   arrives in.
6. Caption, legend and chart name the same study, option, metric and time.

## Before you show the app

- Overlay the inputs on the model and look: placement, scale, height,
  north, context, rooms.
- Run every promised study and variant; reopen; read the values.
- Inspect every mode with real results at a narrow and a wide width.
- Show the app with real results only; a test value shown as real costs trust.

## Choose where to run the SDK

| Pattern | When to use it | Details |
|---|---|---|
| Node.js backend | A host or web app needs an interactive UI. Keep the key and request checks on the server. | Use `worker_threads` for planning and merging. Pass the session's site and any token limit from the server. |
| Python FastAPI | Several clients need one service. Return a run ID while a background thread runs the SDK. | [FastAPI walkthrough](https://github.com/Infrared-city/infrared-skills/tree/sdk-1.3-preview/cookbook/apps/python-fastapi). A cached ID can still be running. |
| Browser with a proxy | A map needs local interaction. A Cloudflare Worker or your backend signs requests. | [Proxy walkthrough](https://github.com/Infrared-city/infrared-skills/tree/sdk-1.3-preview/cookbook/apps/cloudflare-proxy). Keep the key out of the bundle and `VITE_*` variables. |

Limit the proxy to the routes the app needs. For result downloads accept
only result IDs. Resolve each storage URL on the server after an access check.
Use the same proxy during development. Bind to localhost so other devices
cannot spend tokens. Use a Worker secret on Cloudflare. Keep local secrets out of Git.

### Browser drawing

In Vite, exclude `@infrared-city/infrared-sdk` from `optimizeDeps` with
`optimizeDeps.exclude`. Set `build.target` to `"es2022"`.
Import `@infrared-city/infrared-sdk/core.wasm?url` as `coreUrl`.
Call `await initializeCore({ url: new URL(coreUrl, location.href) })`
before a browser run. See the [TypeScript setup](typescript/reference.md#runtime-and-workers)
and the [worker entry](#browser).

The [map app](https://github.com/Infrared-city/infrared-skills/tree/sdk-1.3-preview/cookbook/apps/map-grid)
draws a run in MapLibre with a deck.gl `BitmapLayer`. Use nearest sampling.
The [three.js viewer](https://github.com/Infrared-city/infrared-skills/tree/sdk-1.3-preview/cookbook/apps/facades-3d)
uses one mesh with shader `texelFetch`. Drawing 217,083 cells on 10,031
surfaces took 2.7 s. Reuse matching layouts and swap values.

For a saved city, select the [layer](saved-city.md#build-your-own-viewer)
first. A PMTiles protocol or `PMTilesOverlay` alone cannot colour the
ground values. Decode each WebP and apply the legend. For facades, load
the 3D Tiles with meshopt support and use a shader on the property
texture. For one scene without a ground tileset, place the decoded
ground mosaic on a quad under the facades. See the [one-scene recipe](results.md#saved-value-tiles)
and [sensor and zone colours](results.md#browser-viewers).

## Workers

**Never run planning or merging on the browser main thread or a host
UI loop.** Even an async call can freeze the window. Keep SDK handles
with the worker that created them. Pass bytes between workers.

| Where | Start with | Why |
|---|---|---|
| Browser | One Web Worker per signed-in session | The page stays free to draw. |
| Node script | One process and `await initializeCore()` | Reuse one client for the site. |
| Interactive Node host | One dedicated `worker_threads` worker | The host can respond during a run. |
| Large facade job on Node 22 or later | Try the thread pool | Check planning and merge time on your model. |

### Browser

In the worker entry file, call `serveSdkWorker()` from `@infrared-city/infrared-sdk/worker`.

On the page, use `createWorkerClient` from the same package entry.
Pass the worker, compiled module, plain configuration
and a `getToken` callback. The callback runs on the page.
Keep the Infrared key behind a [proxy](#choose-where-to-run-the-sdk).

For a split run, call `runArea` in the worker. Use a plain page client
to check status. When the jobs finish, call `mergeAreaJobs` in the worker.
A transferred result buffer belongs to the receiver. Reading it again
on the sender can fail.

The browser and worker entries refuse `threads` above one. Changing
cross-origin isolation headers cannot enable this option.

### Node

Choose the thread count before the first SDK call. For a large facade
job on Node 22 or later, try `initializeCore({ threads: 4 })` in a fresh process.

Measure planning and merge time on your site. Extra threads have little
effect on small ground runs. Node 20 cannot start the thread pool.

A pool failure can end the process. Look for a worker failure message
on stderr. Save accepted job IDs for recovery. Split large inputs if
the worker runs out of memory. For many runs, use a [queue](sdk-overview.md#estimates-and-limits).

## Responsiveness and caching

Measure where the wait occurs. A slow upload, a frozen map and a long
merge have different remedies.

Show a saved example on first load. Label the site, analysis and period.
Opening a page then starts no simulation. Replace the sample when the
user runs their own site.

| Symptom | What happened | What works |
|---|---|---|
| Every click uploads the site | The app creates a client for each click | Reuse one client per process or signed-in session. |
| A reload uploads unchanged geometry | The browser replaced the worker | Give the client a persistent `geometryUrlStore` in IndexedDB. Clear it at sign-out. |
| The map freezes during planning | An async call can still block the page | Use one [Web Worker](#workers). |
| Status checks get HTTP 429 | Too many calls | Queue runs and let the SDK check progress. |
| Memory peaks during a merge | Several large results arrive together | Queue large runs and limit concurrent merges. |
| A worker stops after submission | The simulation can still be active | Check accepted IDs and the [saved schedule](sdk-overview.md#save-and-resume) before a new submission. |

Check [saved results](saved-city.md#price-cache-and-repeats) before you repeat work.
Protect stored geometry URLs as carefully as model files.

Decode once. A mouse move only needs a lookup in the decoded data.
Group nearby point reads into one request.

Use the [grid and surface readers](results.md) and a shared scale.
Save the merged result if users will return to it. Release unused
schedules with `client.forget_schedule(schedule)` in Python or
`client.jobs.captures.forgetSchedule` in TypeScript.
Close the Python client at shutdown. End the browser worker when the
user changes.

## Users and storage

Use a verified session to identify the user. Check access before you
start a run or return a result. A run ID alone gives no proof of access.

### Store a run

1. Read the user ID from the session. Check the user's quota. An [estimate](sdk-overview.md#estimates-and-limits) can help.
2. Make an input hash. Reserve the pair `(user_id, input_hash)` in a
   transaction. A unique constraint prevents two clicks from starting
   two runs. If the row exists, return its status.
3. Save the [schedule](sdk-overview.md#save-and-resume) so another
   worker can continue after a restart. Check an incomplete run before
   you start it again.
4. Save the merged result in private storage. Save its location with
   the run. Mark the run complete only after the write succeeds.
5. Check ownership before you issue a short-lived download link.
   Keep the link out of logs. Anyone with the link can read the file.

### The cache key

Include the SDK version, analysis settings, weather, site, all geometry
and layers. Include a revision or snapshot ID for public data that can
change. Use a stable JSON representation. For an input that already
contains only JSON values, see [input hashing](python/reference.md#runtime-and-workers).

For a [saved city](saved-city.md), include the project, variant and
revision. A variant name alone can refer to an edited design.

### Check access and recovery

- Submit the same inputs twice. Check that the app returns one run ID.
- Use another account. Check that it cannot read the first user's result.
- Restart a worker. Check that it finds the saved schedule and can
  open a completed result without another simulation.
