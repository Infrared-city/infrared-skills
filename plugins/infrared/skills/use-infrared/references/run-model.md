# Setup and the run model

[Install the SDK](install.md) in the environment that runs your code.

![One run with inputs, tiles and a ground grid](images/run-model.svg)

## 1. Inputs

```python
result = client.run_area_and_wait(request, polygon, buildings=..., vegetation=..., ground_materials=...)
```

| Goes in | What | Where |
|---|---|---|
| The request (payload) | `analysis_type`, weather and `time_period`, `physics`, `analysis_surfaces`, `ground_geometry`, `context_geometry`, comfort materials | Fields of the request object |
| The call | `polygon` (lon/lat), `buildings`, `vegetation`, `ground_materials`, `installations` | Arguments of `run_area_and_wait` (TS options object) |

**`installations`:** pass as `installations=` on `run_area` / `run_area_and_wait` (TS `{ installations }`), via `layers={"installations": ...}`, **or** on the request payload. Choose one place.

## 2. Area run

The SDK splits the site into tiles and joins the results. If a tile
fails after a retry, check [area errors](python/errors-and-retries.md).

## 3. What comes back

| You asked for | You get | Read it with |
|---|---|---|
| Ground grid (default) | `AreaResult`: one grid of 1 m cells for each 512 m tile, merged | `result.physical_grid()` |
| Facades and roofs (`analysis_surfaces`) | `SurfaceAnalysisResult` | `result.columns`, `columns.physical_values()` |
| PV pieces in a solar-radiation run | `result.pv_yield` | `pv_yield["entries"][id]` |
| What the server changed | `result.warnings` (list of texts, `CODE: ...`) | [warnings-and-refusals](warnings-and-refusals.md) |

Check [grid bounds and masks](interpretation/grid-conventions.md)
before you [compare grids](recipes/compare-and-derive.md).

## 4. Cost

[Preview the area and check the budget](throughput-and-limits.md#check-the-price).
For a design change, use the [saved city estimate](saved-city.md#price-cache-and-repeats).

Next: [analyses-at-a-glance](analyses-at-a-glance.md), [design-variants](design-variants.md),
[recipes/compare-and-derive](recipes/compare-and-derive.md), [agent-workflow](agent-workflow.md).
