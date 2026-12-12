# Setup and the run model

Read this page first. It tells you where the SDK sends jobs, what goes into one run, and what
comes back. Every example on the design pages uses the same shape.

![One run: request fields, call arguments, tiles, jobs, grid](images/run-model.svg)

## 1. Install, key, base URL

```bash
pip install infrared-sdk                       # Python 3.9+
npm install @infrared-city/infrared-sdk        # TypeScript, Node 18+
export INFRARED_API_KEY=...                    # never in code, never in a repo, never in a log
```

The default base URL is **production**: `https://api.infrared.city/v2`. It bills your account.
To use another base URL, set it in one of three places. The order is: constructor argument, then the
environment variable `INFRARED_BASE_URL`, then the default. Use only a URL that Infrared gave you.

```python
client = InfraredClient(base_url=os.environ["MY_BASE_URL"])    # or: export INFRARED_BASE_URL=...
```

```ts
const client = new InfraredClient({ apiKey: process.env.INFRARED_API_KEY, baseUrl: process.env.MY_BASE_URL });
```

- Use the exact URL you were given. Do not add or remove a path such as `/v2`. A wrong URL gives
  an HTTP 404 or "does not advertise binary transport"; the error names the URL that failed.
- Before the first run, print the base URL of the client and say it to the user. A run on the
  wrong environment can drop or refuse inputs, for example installations.
- Keys are per environment. Ask the user which key and which base URL to use.

## 2. One run

```python
result = client.run_area_and_wait(request, polygon, buildings=..., vegetation=..., ground_materials=...)
```

| Goes in | What | Where |
|---|---|---|
| The request (payload) | `analysis_type`, weather and `time_period`, `physics`, `analysis_surfaces`, `ground_geometry`, `context_geometry`, comfort materials | Fields of the request object |
| The call | `polygon` (lon/lat), `buildings`, `vegetation`, `ground_materials`, `installations` | Arguments of `run_area_and_wait` (TS options object) |

**`installations` in SDK 1.3:** pass as `installations=` on `run_area` / `run_area_and_wait` (TS `{ installations }`), via `layers={"installations": ...}`, **or** on the request payload — never both at once.

What the SDK does for you:

1. It cuts the polygon into 512 m tiles and skips empty tiles.
2. It uploads the geometry one time and sends one job for each tile and analysis.
   **One job = one tile x one analysis = one billed job.**
3. It polls, downloads and merges. A failed tile is sent again one time; a tile that still fails
   raises `AreaRunError` (never a map with holes). Server-failed jobs are refunded automatically.

**Cache.** The server keeps results for ~24 hours for most models, and within the current **12-hour
UTC window (`00:00–12:00` / `12:00–24:00`)** for PWC and `advanced-wind` thermal runs. The same
request body within that window is a cache hit (no charge, same numbers). To test a change, change
the body.

**Preview first.** `client.preview_area(polygon, payload=request, buildings=buildings)` (TypeScript:
`await client.previewArea(...)`) sends no job, reads the public price list over HTTP, and validates
your inputs. It returns a fast rough estimate by default; pass `exact=True` (`exact: true`) for the
exact plan (`would_bill_jobs` and `estimated_cost_tokens`). Always pass `payload=`: without it the
preview prices a wind run.

## 3. What comes back

| You asked for | You get | Read it with |
|---|---|---|
| Ground grid (default) | `AreaResult`: one grid of 1 m cells for each 512 m tile, merged | `result.physical_grid()` (2-D, row 0 = south) |
| Facades and roofs (`analysis_surfaces`) | `SurfaceAnalysisResult` | `result.columns`, `columns.physical_values()` |
| PV pieces in a solar-radiation run | `result.pv_yield` | `pv_yield["entries"][id]` |
| What the server changed | `result.warnings` (list of texts, `CODE: ...`) | [warnings-and-refusals](warnings-and-refusals.md) |

- The grid covers the whole tile, not only your polygon. A small site is a 512 x 512 grid that
  is mostly NaN. NaN = no value (outside the site, or no sensor).
- Place the grid with `result.bounds` = `(west, south, east, north)` in degrees. Do not compute
  the extent yourself.
- Ground cells under buildings can be NaN or 0. Mask them before a mean or a minimum.
- **Crop to a polygon** (the court, the street) before you report a number. The helper
  `cell_mask(result, polygon)` is in [recipes/compare-and-derive](recipes/compare-and-derive.md).
- Two runs on the same polygon give the same grid: compare cell by cell. Check that
  `result_a.bounds == result_b.bounds`.

## 4. Time and cost hints

Typical wall time for one tile:

| Run | Wall time |
|---|---|
| UTCI, 5 hours, 4 buildings, trees, ground, 9 installations | 1.5 to 5.5 s |
| Sky view factor, ground | 1.4 s |
| Solar radiation, one year, ground + facades + roofs | 1.6 to 2.3 s |

The price comes from the job count (`would_bill_jobs`). A larger polygon gives more tiles, so
more jobs. Facade runs can split into more jobs: preview with
`buildings=`.

Next: [analyses-at-a-glance](analyses-at-a-glance.md), [design-variants](design-variants.md),
[recipes/compare-and-derive](recipes/compare-and-derive.md), [agent-workflow](agent-workflow.md).
