# Plan a large run

Start with a small area of the same model. Preview the intended analysis
and check the price. Area alone can give a poor estimate.

## Count the jobs

| Analysis | What sets the job count |
|---|---|
| Ground sun, sky and radiation | The SDK cuts the site into 512 m tiles and skips empty tiles. |
| Wind speed and pedestrian wind comfort | Wind tiles are 512 m wide but step 256 m, so a wind analysis plans about four times the jobs of a solar or thermal analysis on the same area. Preview with `payload=`. |
| Facades and roofs | Sensor spacing and the number of surfaces matter. |
| Interior daylight | A large building can run in parts. |

A smaller `surface_grid_size` puts more sensors on each building.
Halving the spacing can give about four times as many cells. On a fine
mesh, small facets can each need a cell. If the server refuses a large
building, increase the spacing and preview again.

## Check the price

Preview each analysis with the same polygon, geometry and settings
that you will use for the run. Preview sends no simulation job.

- Check the planned jobs and tokens. Use `exact=True` in Python or
  `exact: true` in TypeScript. The default price is an estimate.
- Set `max_tokens` or `maxTokens` within the budget. The cap applies
  to first sends. Allow for retries of failed jobs.
- Check [repeat billing](saved-city.md#price-cache-and-repeats).

## Large sites

The SDK splits or refuses oversized input and warns you. For large facade
plans, increase `surface_grid_size` and check the new price. For many
variants, preview a typical edit before you set the budget.

If you get HTTP 429, queue runs and lower `max_requests_per_second`
(`maxRequestsPerSecond`). See [ways to keep an app responsive](building-fast-apps.md).
