# Plan a large run

Start with a small area of the same model. Preview the intended analysis
and check the price. Area alone can give a poor estimate.

## Count the jobs

| Analysis | What sets the job count |
|---|---|
| Ground sun, sky and radiation | The SDK cuts the site into 512 m tiles and skips empty tiles. |
| Wind speed and pedestrian wind comfort | Tiles step 256 m. On a large site, overlap can give about four times as many jobs. |
| Facades and roofs | The SDK groups buildings into batches. Sensor spacing and the number of surfaces matter. |
| Interior daylight | A large building can run in parts. |

A smaller `surface_grid_size` puts more sensors on each building.
Halving the spacing can give about four times as many cells. On a fine
mesh, small facets can each need a cell. If the server refuses a large
building, increase the spacing and preview again.

## Check the price

Preview each analysis with the same polygon, geometry and settings
that you will use for the run. Preview sends no simulation job.
As a rough guide, 6 km² can take about 25 solar tiles or about 100
wind tiles. Pedestrian wind comfort (PWC) and `advanced-wind` jobs cost
about 5 times as much as a grid job. The supporting wind windows are
free. The exact preview for your inputs sets the budget.

- In SDK 1.0, check `would_bill_jobs` and `estimated_cost_tokens`.
  Over 100 tiles, use `max_tiles_override` or `maxTilesOverride`.
- In SDK 1.3, the fast preview is an estimate. Use `exact=True` in
  Python or `exact: true` in TypeScript for an exact plan. Set
  `max_tokens` or `maxTokens` to cap spend. The old tile override
  is deprecated.
- For repeated runs, check [job retention](saved-city.md#price-cache-and-repeats).
  Sharing geometry across analyses reduces uploads. Each analysis
  still has its own jobs.

## Find the slow step

An SDK 1.3 area run defaults to about 100 paid jobs per second per API
key. This limit applies to area runs. Saved city runs have no such cap.
Use `max_requests_per_second` in Python or `maxRequestsPerSecond` in
TypeScript to change the rate. Zero removes the SDK limit.
Account limits can still apply.

| Symptom | Check | Next step |
|---|---|---|
| The first run takes longer | Time spent uploading geometry | Reuse a client. Group analyses on the same grid. |
| Large facade plans take time | Local CPU use | Try the [threaded Node core](typescript/threads-and-workers.md). |
| The server often returns HTTP 429 | Status traffic from all clients | Queue runs and let the SDK batch status checks. |
| Memory peaks after download | Several grids merge together | Limit concurrent merges or split a large site. |

For a district, time the first upload and a second run separately.
For a city, check the size of the merged grid before you increase the
limit. For many variants, preview a representative edit. A change to
a building can require another upload.

See [measured examples in the SDK guide](https://infrared.city/docs/sdk/)
and [ways to keep an app responsive](building-fast-apps.md).
