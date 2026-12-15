# Keep an Infrared app responsive

Measure where the wait occurs. A slow upload, a frozen map and a long
merge have different remedies.

## Choose a starting point

| What the reader needs | Starting point |
|---|---|
| A figure for a study | [Python quick start](python/quickstart.md) |
| A map with a site picker | [Browser map](typescript/map-grid.md) |
| Values on walls and roofs | [3D viewer](typescript/facades-3d.md) |
| A map inside a CAD model | [SketchUp](platforms/sketchup-plugin.md) |
| A service for several clients | [FastAPI](recipes/python-fastapi-app.md) |

## Before a run

Show a saved example on first load. Label the site, analysis and period.
Opening a page then starts no simulation. Replace the sample when the
user runs their own site.

Use the same geometry, analysis and settings for preview and run.
Without the payload, Python can price a wind grid. Preview each analysis
and check the [price and limits](throughput-and-limits.md).

## During a run

| Symptom | What happened | What works |
|---|---|---|
| Every click uploads the site | The app creates a client for each click | Reuse one client per process or signed-in session. |
| A reload uploads unchanged geometry | The browser replaced the worker | Give the client a persistent `geometryUrlStore` in IndexedDB. Clear it at sign-out. |
| The map freezes during planning | An async call can still block the page | Use one [Web Worker](typescript/threads-and-workers.md). |
| Status checks get HTTP 429 | Too many calls | Queue runs and let the SDK check progress. |
| Memory peaks during a merge | Several large results arrive together | Queue large runs and limit concurrent merges. |
| A worker stops after submission | The simulation can still be active | Check accepted IDs and the [saved schedule](python/errors-and-retries.md) before a new submission. |

Preview each analysis. Check [saved results](saved-city.md#price-cache-and-repeats)
before you start a run again.

For a server app, the [FastAPI example](recipes/python-fastapi-app.md)
runs the SDK in a background thread. In a browser, a
[same-origin proxy](typescript/cloudflare-proxy.md) can check sign-in
and quota and add the API key. Protect stored geometry URLs as carefully
as the model files they open.

## After a run

Decode once. A mouse move only needs a lookup in the decoded data.
Group nearby point reads into one request.

Use the [grid and surface readers](interpretation/grid-conventions.md) and a shared scale.
Save the merged result if users will return to it. Release unused
schedules with `client.forget_schedule(schedule)` in Python or
`client.jobs.captures.forgetSchedule` in TypeScript.
Close the Python client at shutdown. End the browser worker when the
user changes.
