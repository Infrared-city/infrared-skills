# Setup and the run model

Read this page first. It tells you where the SDK sends jobs, what goes into one run, and what
comes back. Every example on the design pages uses the same shape.

![One run: request fields, call arguments, tiles, jobs, grid](images/run-model.svg)

## 1. Install, key, base URL

[Install the SDK](install.md) and load `INFRARED_API_KEY` from your secret store.

The default endpoint is production. Set `INFRARED_BASE_URL` only if
Infrared gave you another endpoint. Check the endpoint and key before
the first run. Keep credentials out of URLs and logs.

## 2. One run

```python
result = client.run_area_and_wait(request, polygon, buildings=..., vegetation=..., ground_materials=...)
```

| Goes in | What | Where |
|---|---|---|
| The request (payload) | `analysis_type`, weather and `time_period`, `physics`, `analysis_surfaces`, `ground_geometry`, `context_geometry`, comfort materials | Fields of the request object |
| The call | `polygon` (lon/lat), `buildings`, `vegetation`, `ground_materials`, `installations` | Arguments of `run_area_and_wait` (TS options object) |

**`installations`:** pass as `installations=` on `run_area` / `run_area_and_wait` (TS `{ installations }`), via `layers={"installations": ...}`, **or** on the request payload. Choose one place.

What the SDK does for you:

1. It cuts the polygon into 512 m tiles and skips empty tiles.
2. For a ground grid, it submits a job for each tile and analysis.
   Facade runs can need [more jobs](throughput-and-limits.md).
3. It joins the results. A tile that still fails after a retry raises
   `AreaRunError`. Infrared refunds jobs that fail in the service.

**Preview first.** Pass the same payload and layers as the run. Without the payload,
Python can price a wind grid. See [price check](throughput-and-limits.md#check-the-price)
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
- **Mask cells outside the polygon** before you calculate statistics. Keep the full grid
  for `result.bounds`. Use the helper `cell_mask(result, polygon)` in [recipes/compare-and-derive](recipes/compare-and-derive.md).
- Two runs on the same polygon give the same grid: compare cell by cell. Check that
  `result_a.bounds == result_b.bounds`.

## 4. Cost

Use the billable job count and token estimate from an exact preview.
A facade tile can require several jobs. Tile count alone cannot give the cost.

| Preview field | Python | TypeScript |
|---|---|---|
| Tiles | `preview.tile_count` | `preview.tileCount` |
| Billable jobs | `preview.would_bill_jobs` | `preview.plannedJobCount` |
| Estimated tokens | `preview.estimated_cost_tokens` | `preview.estimatedCostTokens` |

Next: [analyses-at-a-glance](analyses-at-a-glance.md), [design-variants](design-variants.md),
[recipes/compare-and-derive](recipes/compare-and-derive.md), [agent-workflow](agent-workflow.md).
