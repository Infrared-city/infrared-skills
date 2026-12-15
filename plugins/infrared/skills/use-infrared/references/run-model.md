# Setup and the run model

Read this page first. It tells you where the SDK sends jobs, what goes into one run, and what
comes back. Every example on the design pages uses the same shape.

![One run: request fields, call arguments, tiles, jobs, grid](images/run-model.svg)

## 1. Install, key, base URL

```bash
pip install infrared-sdk                       # Python 3.9+
npm install @infrared-city/infrared-sdk        # TypeScript, Node 18+
export INFRARED_API_KEY=...                    # load from your secret store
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

- Keep the supplied URL, including its path. A wrong URL gives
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

**`installations` in SDK 1.3:** pass as `installations=` on `run_area` / `run_area_and_wait` (TS `{ installations }`), via `layers={"installations": ...}`, **or** on the request payload. Choose one place.

What the SDK does for you:

1. It cuts the polygon into 512 m tiles and skips empty tiles.
2. For a ground grid, it submits a job for each tile and analysis. Wind tiles overlap.
   Facade jobs cover [batches of buildings](throughput-and-limits.md).
3. It polls, downloads and merges. A failed tile is sent again one time; a tile that still fails
   raises `AreaRunError`. Server-failed jobs are refunded automatically.

**Preview first.** Pass the same payload and layers as the run. Without the payload,
Python can price a wind grid. See [preview by version](throughput-and-limits.md#check-the-price)
and [when a repeat costs money](saved-city.md#price-cache-and-repeats).

## 3. What comes back

| You asked for | You get | Read it with |
|---|---|---|
| Ground grid (default) | `AreaResult`: one grid of 1 m cells for each 512 m tile, merged | `result.physical_grid()` (2-D, row 0 = south) |
| Facades and roofs (`analysis_surfaces`) | `SurfaceAnalysisResult` | `result.columns`, `columns.physical_values()` |
| PV pieces in a solar-radiation run | `result.pv_yield` | `pv_yield["entries"][id]` |
| What the server changed | `result.warnings` (list of texts, `CODE: ...`) | [warnings-and-refusals](warnings-and-refusals.md) |

- The grid covers the whole tile, not only your polygon. A small site is a 512 x 512 grid that
  is mostly NaN. NaN = no value (outside the site, or no sensor).
- Place the grid with `result.bounds` = `(west, south, east, north)` in degrees. The grid can extend past the polygon.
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
