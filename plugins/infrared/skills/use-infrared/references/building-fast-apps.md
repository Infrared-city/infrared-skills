# Keep an Infrared app responsive

Measure where the wait occurs. A slow upload, a frozen map and a long
merge have different remedies. For a small first app, choose a
[cookbook example](recipes/hackathon-tools.md).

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
| Every click uploads the site | Each client starts with an empty upload cache | Reuse one client per process or signed-in session. |
| A reload uploads unchanged geometry | The browser replaced the worker | Give the client a persistent `geometryUrlStore` in IndexedDB. Clear it at sign-out. |
| The map freezes during planning | An async call still runs CPU work on the page | Use one [Web Worker](typescript/threads-and-workers.md). |
| Status checks get HTTP 429 | Several loops poll the same account | Let the SDK batch status checks and wait before retrying. |
| Memory peaks during a merge | Several large results arrive together | Queue large runs and limit concurrent merges. |
| A worker stops after submission | A paid job may still be running | Check accepted IDs and the [saved schedule](python/errors-and-retries.md) before a new submission. |

Group analyses that use the same grid in one call. They can share an
upload. Each analysis still has its own jobs. See the difference between
[upload reuse and repeat billing](saved-city.md#price-cache-and-repeats).

For a server app, the [FastAPI example](recipes/python-fastapi-app.md)
runs the SDK in a background thread. In a browser, a
[same-origin proxy](typescript/cloudflare-proxy.md) can check sign-in
and quota and add the API key. Protect stored geometry URLs as carefully
as the model files they open.

## After a run

Decode once. A mouse move only needs a lookup in the decoded data.
Group nearby point reads into one request.

| Result | Python | TypeScript |
|---|---|---|
| Ground | `result.physical_grid()` | `areaGridValuesF32(result)` |
| Surfaces | `result.columns.render_buffers()` | `surfaceRenderBuffers(columns)` |

Keep a [fixed scale](recipes/rendering-results-well.md) for each analysis.
Save the merged result if users will return to it. Release unused
schedules with `client.forget_schedule(schedule)` in Python or
`client.jobs.captures.forgetSchedule` in TypeScript.
Close the Python client at shutdown. End the browser worker when the
user changes.
