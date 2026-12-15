# Run an area analysis with FastAPI

Use the [cookbook app](https://github.com/Infrared-city/infrared-skills/tree/main/cookbook/apps/python-fastapi/README.md)
when a map, mobile app or CAD tool needs a Python service. The service
keeps the key in `INFRARED_API_KEY`. It returns a run ID while the SDK
works in a background thread.

## Try one site

Follow the app's install steps. Start one worker and use
[sample-site.json](https://github.com/Infrared-city/infrared-skills/tree/main/cookbook/apps/python-fastapi/sample-site.json).
The sample contains three buildings. Choose sky view factor, wind speed
or direct sun hours.

1. Send the site to `POST /preview`. Read the tiles, jobs and estimated
   price. Check the budget before you start the run.
2. Send the same body to `POST /runs`. Keep the returned `run_id`.
   A response with `cached: true` can refer to a run still in progress.
3. Read `GET /runs/{id}` until the status is `done` or `failed`.
   Show `jobs_done` and `jobs_total` while the run is in progress.
4. Open `/runs/{id}/result.png`. Check north and the building positions.
   Read `result.json` under the same run for the values and bounds.
   Check the [grid orientation](../interpretation/grid-conventions.md#the-grid). The PNG has north at the top.

For your own site, send GeoJSON footprints with `properties.height` in
metres. The [geometry helper](https://github.com/Infrared-city/infrared-skills/tree/main/cookbook/apps/python-fastapi/geometry.py)
makes the meshes. If you have no model, the optional public data path
needs the geodata extra. It fetches buildings at run time.

## Diagnose a problem

| Symptom | Likely cause | What helps |
|---|---|---|
| HTTP 422 | Invalid polygon, missing dependency | Read the detail. Check the closed ring and longitude first. |
| HTTP 409 on a result | The run is incomplete | Read the run status and error before requesting the map. |
| HTTP 404 after a restart | Run state was in process memory | Use persistent storage for results that users need later. |
| The first map loads slowly | Full JSON can contain millions of values | Show the PNG first. Use `result.json?step=4` for a sample. |
| A grid average looks low | Missing values entered the calculation | Exclude `null` and mask building footprints. |
| A second submission starts more work | Another retry loop submitted a new run | Let the SDK retry a lost submission. Check [recovery](../python/errors-and-retries.md) after a crash. |

## Adapt the app

[main.py](https://github.com/Infrared-city/infrared-skills/tree/main/cookbook/apps/python-fastapi/main.py) shares a
client and limits concurrent runs. [store.py](https://github.com/Infrared-city/infrared-skills/tree/main/cookbook/apps/python-fastapi/store.py)
checks and reserves the input hash under one lock. Two clicks can share
one run in the same process. This app cache is separate from
[repeat billing](../saved-city.md#price-cache-and-repeats).

Add request builders in [analyses.py](https://github.com/Infrared-city/infrared-skills/tree/main/cookbook/apps/python-fastapi/analyses.py).
Use the same inputs for the price check, the run and the cache key.
See [limits](../throughput-and-limits.md)
before you change its tile cap.

Before you serve several users, add sign-in, a quota and access checks
on each run. For more than one process, share the queue and store.
See [persistence and users](persistence-and-users.md) and the cookbook
[deployment steps](https://github.com/Infrared-city/infrared-skills/tree/main/cookbook/apps/python-fastapi/README.md#deploy).
