# Plan a large run

Start with a small area of the same model. Preview the intended analysis
and check the price. Area alone can give a poor estimate.

## Choose the detail

For a facade study, check the sensor spacing and the number of surfaces.

A smaller `surface_grid_size` puts more sensors on each building.
Halving the spacing can give about four times as many cells. On a fine
mesh, small facets can each need a cell. If the server refuses a large
building, increase the spacing and preview again.

## Check the price

Use the same requests, polygon and layers for the preview and the run.
A preview starts no simulation. Give the payload to the preview. Without
it, the SDK can estimate a wind grid for another analysis.

| Step | Python | TypeScript |
|---|---|---|
| Preview the area | `client.preview_area(polygon, payload=request, exact=True, **layers)` | `await client.previewArea(polygon, { ...layers, payload: request, exact: true })` |
| Read the estimate | `preview.estimated_cost_tokens` | `preview.estimatedCostTokens` |
| Limit the run | `max_tokens=budget` | `maxTokens: budget` |

Omit `exact` for a quick estimate. Check the full plan before a run.
Stop if the estimate is missing or above the budget. For a strict limit,
set retries to zero and review the plan before you try again.
For a [saved city](saved-city.md#price-cache-and-repeats), use `project.price`.

## Large sites

The SDK splits or refuses oversized input and warns you. For many
variants, preview a typical edit before you set the budget.

If you get HTTP 429, queue runs and lower `max_requests_per_second`
(`maxRequestsPerSecond`). See [ways to keep an app responsive](building-fast-apps.md).
