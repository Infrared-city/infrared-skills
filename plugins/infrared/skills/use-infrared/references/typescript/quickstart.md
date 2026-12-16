# Quick start

## Client

```ts
// Install from SKILL.md. Set INFRARED_API_KEY on the server.
// Use "type": "module" in package.json. Run npm install -D tsx.
// Save as quickstart.ts and run npx tsx quickstart.ts. Run spends tokens.
// Public Overture data only: npm install hyparquet hyparquet-compressors
import {
  InfraredClient, initializeCore, areaGridValuesF32, legendRange,
} from "@infrared-city/infrared-sdk";

// 1. Start the SDK once in each thread.
await initializeCore();

// 2. One client per process. Keep the key on the server so others cannot spend your tokens.
const client = new InfraredClient({ apiKey: process.env.INFRARED_API_KEY });
```

## Site inputs

```ts
// 3. The area (GeoJSON, lon/lat) and your own buildings (metres, origin = SW corner of the area).
const lon = 16.371, lat = 48.208;
const polygon = { type: "Polygon" as const, coordinates: [[
  [lon, lat], [lon + 0.004, lat], [lon + 0.004, lat + 0.003], [lon, lat + 0.003], [lon, lat]] as [number, number][]] };
const xy = [[100, 100], [120, 100], [120, 120], [100, 120]];
const coordinates = [0, 30].flatMap((z) => xy.flatMap(([x, y]) => [x, y, z]));
const indices = [0, 2, 1, 0, 3, 2, 4, 5, 6, 4, 6, 7, 0, 1, 5, 0, 5, 4,
                 1, 2, 6, 1, 6, 5, 2, 3, 7, 2, 7, 6, 3, 0, 4, 3, 4, 7];
const buildings = { tower: { coordinates, indices } };
```

## Sky view

```ts
const payload = { analysisType: "sky-view-factors" } as const;
```

## Optional estimate and limit

```ts
// const plan = await client.previewArea(polygon, { payload, buildings, exact: true });
// console.log(plan.estimatedCostTokens);
const options = {
  buildings,
  // maxTokens: limit, retries: 0,  // Optional cap on initial submissions
  onProgress: (s: { completedCount: number; totalCount: number }) =>
    console.log(s.completedCount, s.totalCount), // Use () => {} for silence
};
```

## Run

```ts
const result = await client.runAreaAndWait(payload, polygon, options);
if (!("gridShape" in result)) throw new Error("Expected a ground grid.");
for (const warning of result.warnings ?? []) console.warn(warning);
```

## Read grid

```ts
const values = areaGridValuesF32(result);
const [rows, cols] = result.gridShape;           // row 0 = SOUTH edge
console.log({ rows, cols, bounds: result.bounds, range: legendRange(result, "exact") });
```

## Draw map

```ts
import { renderGridPng } from "@infrared-city/infrared-sdk";
import { writeFile } from "node:fs/promises";
const grid = Array.from({ length: rows }, (_, r) =>
  Array.from(values.subarray(r * cols, (r + 1) * cols)));
const png = await renderGridPng(grid, { analysisType: payload.analysisType, reverseRows: true });
await writeFile("svf.png", png);
```
