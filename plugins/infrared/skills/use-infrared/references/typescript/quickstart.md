# TypeScript quick start (Node)

[Install the SDK](../install.md) and set `INFRARED_API_KEY`.
API detail: [TypeScript reference](https://infrared.city/docs/sdk/api/typescript/).
Guide: [Quickstart](https://infrared.city/docs/sdk/#quick-start),
[What comes back](https://infrared.city/docs/sdk/#what-comes-back).

## Install

```bash
npm install hyparquet hyparquet-compressors   # only to read public Overture buildings
npm install -D tsx
```

## The whole flow

Save as `quickstart.ts`, set `"type": "module"` in `package.json` and run
`npx tsx quickstart.ts`. Set `RUN_BUDGET` in your environment to the number
of tokens you can spend. Leave it unset to see the estimate only. The cap
covers first submissions, so this example turns off automatic retries.

```ts
import {
  InfraredClient, initializeCore, areaGridValuesF32, legendRange, type AreaResult,
} from "@infrared-city/infrared-sdk";

// 1. Start the SDK once in each thread.
await initializeCore();

// 2. One client per process. Keep the key on the server so others cannot spend your tokens.
const client = new InfraredClient({ apiKey: process.env.INFRARED_API_KEY });

// 3. The area (GeoJSON, lon/lat) and your own buildings (metres, origin = SW corner of the area).
const lon = 16.371, lat = 48.208;
const polygon = { type: "Polygon" as const, coordinates: [[
  [lon, lat], [lon + 0.004, lat], [lon + 0.004, lat + 0.003], [lon, lat + 0.003], [lon, lat]] as [number, number][]] };
const xy = [[100, 100], [120, 100], [120, 120], [100, 120]];
const coordinates = [0, 30].flatMap((z) => xy.flatMap(([x, y]) => [x, y, z]));
const indices = [0, 2, 1, 0, 3, 2, 4, 5, 6, 4, 6, 7, 0, 1, 5, 0, 5, 4,
                 1, 2, 6, 1, 6, 5, 2, 3, 7, 2, 7, 6, 3, 0, 4, 3, 4, 7];
const buildings = { tower: { coordinates, indices } };
// No model? Public data: const buildings = await client.buildings.getBuildingsInArea(polygon);

// 4. Check the price. This starts no job.
const preview = await client.previewArea(polygon, {
  payload: { analysisType: "sky-view-factors" }, buildings, exact: true,
});
console.log(`${preview.plannedJobCount} job(s), about ${preview.estimatedCostTokens} tokens`);

// 5. Check the budget and read the warnings before you use the grid.
const budget = Number(process.env.RUN_BUDGET ?? 0);
if (budget === 0) {
  console.log("Preview only. Set RUN_BUDGET to run the simulation.");
  process.exit(0);
}
if (!Number.isSafeInteger(budget) || preview.estimatedCostTokens > budget) {
  throw new Error("Check RUN_BUDGET against the estimate.");
}
const result = (await client.runAreaAndWait({ analysisType: "sky-view-factors" }, polygon, {
  buildings, maxTokens: budget, retries: 0,
  onProgress: (s) => console.log(`${s.completedCount}/${s.totalCount} tiles done`),
})) as AreaResult;
for (const warning of result.warnings ?? []) console.warn(warning);

// 6. Read real values with the helper. NaN = no value.
const values = areaGridValuesF32(result);
const [rows, cols] = result.gridShape;           // row 0 = SOUTH edge
console.log({ rows, cols, bounds: result.bounds, range: legendRange(result, "exact") });
const finite = values.filter((v) => !Number.isNaN(v));
console.log(`mean SVF ${(finite.reduce((a, b) => a + b, 0) / finite.length).toFixed(1)} %`);
```

Tested output (1 tile): `rows: 512, cols: 512`, `bounds` = the tile in degrees,
`range: [50.5, 100]`. The grid covers the tile; cells outside the polygon are NaN.

## Rules

- **`initializeCore()` first.** Call it once in each thread. In a browser pass a URL
  (`initializeCore({ url })`), see [map-grid.md](map-grid.md).
- Progress goes to stdout by default. To silence it, pass `onProgress: () => {}`.
- Check `plannedJobCount` and `estimatedCostTokens` before you run.
  A facade or roof run can require several jobs.
- **Use the helpers.** `areaGridValuesF32(result)` and
  `surfaceValuesF32(columns)` give real values, NaN = no value.
- **Grid orientation.** `gridShape = [rows, cols]`, row 0 = south, `bounds = [w, s, e, n]`.
  Flip the rows for an image (north up).
- Use `runAreaAndWait` to wait for the result.
  For long runs, see [how to save and resume a run](../async-and-jobs.md).
- **Own data first.** Pass your meshes as `buildings` (`{ id: { coordinates, indices } }`,
  flat arrays, metres, z up). Public `getBuildingsInArea(polygon)` is the fallback;
  pass the whole returned object, so the SDK can check its frame and read margin.
- For public trees and ground, use `client.vegetation.getArea(polygon)`
  and `client.groundMaterials.getArea(polygon)`. Read `features` and `layers`, respectively.

## Weather

For a full year, set `period` from 1 January at hour 0 to 31 December at
hour 23. Use `await client.weather.filterWeatherData(uuid, { period })`.
See [energy](../analyses/12-interior-energy-balance.md#typescript-example)
and [wind comfort](../analyses/02-pedestrian-wind-comfort.md).
For a hot window, use the [same method as in Python](../python/weather-and-time.md#weather-source)
with `row.dryBulbTemperature`. Filter again with the selected period.
For solar radiation and UTCI, give `weatherData`, `latitude`, `longitude`
and `dateFilters: { period }` as in [facades-3d.md](facades-3d.md).

## Next

- Map app with a Run button: [map-grid.md](map-grid.md)
- Facades and roofs in three.js: [facades-3d.md](facades-3d.md)
- Production key handling: [cloudflare-proxy.md](cloudflare-proxy.md)
- Runnable apps: [cookbook/apps](https://github.com/Infrared-city/infrared-skills/tree/main/cookbook/apps)
