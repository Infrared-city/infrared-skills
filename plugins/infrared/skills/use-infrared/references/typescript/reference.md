# Code reference

## Contents

- [Coordinates and geometry](#coordinates-and-geometry) · [Public layers](#public-layers) · [Design variants](#design-variants)
- [Weather and time](#weather-and-time) · [Wind](#wind) · [Sun and solar](#sun-and-solar)
- [Surfaces terrain and sensors](#surfaces-terrain-and-sensors) · [View out](#view-out) · [Heat](#heat)
- [Interior rooms](#interior-rooms) · [Jobs and recovery](#jobs-and-recovery) · [Webhooks](#webhooks)
- [Results and export](#results-and-export) · [Saved city](#saved-city)
- [Sharing](#sharing) · [Runtime and workers](#runtime-and-workers)

## Coordinates and geometry

```ts
// Copy one task at a time. Start with Client and Site inputs from the quick start.
// Copy point and origin from this section for Design variants.
// Use Public layers for area, trees, ground and layers. Design variants gives alternatives.
// Copy Weather and time for year, yearRows and weather. Use Sun and solar for solar and sun.
// Supply your app's storage, credentials, data and UI. A run spends tokens.
// The default API root is https://api.infrared.city/v2. For a custom baseUrl, use
// the supplied root as given. Do not append /v2.
import { localToLonLat, lonLatToLocal, polygonOrigin } from "@infrared-city/infrared-sdk";
const origin = polygonOrigin(polygon);
const point = localToLonLat(origin, 80, 90);
const [east, north] = lonLatToLocal(origin, ...point);
```

## Public layers

```ts
// Install hyparquet and hyparquet-compressors to read public Parquet files.
const area = await client.buildings.getBuildingsInArea(polygon); // Widest margin for reuse
// To select the read margin by analysis, use this form:
// const area = await client.buildings.getBuildingsInArea(polygon, { analysisType: "sky-view-factors" });
const trees = (await client.vegetation.getArea(polygon)).features;
const ground = (await client.groundMaterials.getArea(polygon)).layers;
const layers = { buildings: area, vegetation: trees, groundMaterials: ground };
```

## Design variants

```ts
const trees = { tree: {
  type: "Feature", geometry: { type: "Point", coordinates: point },
  properties: { genus: "Platanus", height: 10, crownDiameter: 8 },
} } as const;
const tower = { ...buildings.tower, material: { version: 1, preset: "brick" },
  roofMaterial: { version: 1, preset: "green-roof-extensive" } };
const lawn = [[70,80],[90,80],[90,100],[70,100],[70,80]].map(
  ([x,y]) => localToLonLat(origin, x, y));
const ground = { vegetation: { type: "FeatureCollection", features: [{
  type: "Feature", geometry: { type: "Polygon", coordinates: [lawn] },
  properties: { irrigated: true },
}] } };
const installations = { sail: {
  coordinates: [70,80,4, 76,80,4, 76,85,4, 70,85,4],
  indices: [0,1,2, 0,2,3, 0,2,1, 0,3,2],
  material: { version: 1, preset: "shade-sail-light", transmittance: 0.2 },
} };
```

## Weather and time

```ts
const stations = await client.weather.getWeatherFileFromLocation(lat, lon, 100);
const uuid = stations[0].uuid;
console.log(uuid);
const year = { start: { month: 1, day: 1, hour: 0 }, end: { month: 12, day: 31, hour: 23 } };
const yearRows = await client.weather.filterWeatherData(uuid, { period: year });
const period = { start: { month: 7, day: 15, hour: 12 }, end: { month: 7, day: 15, hour: 16 } };
const weatherData = await client.weather.filterWeatherData(uuid, { period });
const weather = { latitude: lat, longitude: lon, dateFilters: { period }, weatherData };
// For an EPW replace weatherData with weather: client.weather.parseEpw(text).
// For a hot day group yearRows by 24, then filter again for the highest daily mean.
const temps = yearRows.map(row => row.dryBulbTemperature);
```

## Wind

```ts
import { safetyLayerToGeoTiff } from "@infrared-city/infrared-sdk";
const wind = { analysisType: "wind-speed", windSpeed: 4.5, windDirection: 270 } as const;
const pwc = { analysisType: "pedestrian-wind-comfort", criteria: "lawson-lddc",
  windSpeed: yearRows.map(r => r.windSpeed), windDirection: yearRows.map(r => r.windDirection) } as const;
const result = await client.runAreaAndWait(pwc, polygon, { buildings: area, vegetation: trees });
if (!("gridShape" in result)) throw new Error("Expected a grid");
const { legend, safety } = result;
if (safety) {
  console.log(safety.classes, safety.thresholdsMs, safety.classCodes, safety.ratio);
  await safetyLayerToGeoTiff(safety, { path: "pwc_safety.tif" });
}
```

## Sun and solar

```ts
const timePeriod = { startMonth: 7, startDay: 15, startHour: 12, endMonth: 7, endDay: 15, endHour: 16 };
const sun = { analysisType: "direct-sun-hours", latitude: lat, longitude: lon, timePeriod } as const;
const daylight = { ...sun, analysisType: "daylight-availability", accuracy: "standard" } as const;
const solar = { analysisType: "solar-radiation", ...weather } as const;
// Supply one face for PV. The model samples both sides. The sail uses triangles that face in both directions.
const installations = { panel: {
  coordinates: [102,102,30.5, 118,102,30.5, 118,118,30.5, 102,118,30.5],
  indices: [0,1,2, 0,2,3], material: { version: 1, preset: "pv", "pv-efficiency": 0.20 },
} };
const result = await client.runAreaAndWait(solar, polygon, { buildings, installations });
if (!("gridShape" in result)) throw new Error("Expected a solar ground grid");
console.log(result.warnings, result.pvYield);
```

## Surfaces terrain and sensors

```ts
import { surfaceId, surfaceRenderBuffers, surfaceValuesF32, surfaceHasValue } from "@infrared-city/infrared-sdk";
const input = { ...solar, analysisSurfaces: "all", surfaceGridSize: 3 } as const;
const columns = await client.runAreaAndWait(input, polygon, { buildings });
if (!("kind" in columns) || columns.kind !== "surface-columns") throw new Error("Expected surfaces");
for (let row = 0; row < columns.surfaceCount; row++) console.log(surfaceId(columns, row));
const buffers = surfaceRenderBuffers(columns);
const values = surfaceValuesF32(columns);
const range = legendRange(values, "trimmed") ?? [buffers.valueMin, buffers.valueMax];
// Example slope for the quick start polygon. Use your own terrain mesh in site metres.
const terrain = { coordinates: [0,0,0, 400,0,5, 400,400,5, 0,400,0], indices: [0,1,2, 0,2,3] };
const terrainRun = { analysisType: "sky-view-factors", groundGeometry: { terrain },
  terrainAlignment: "auto-align" } as const;
const points = await client.runAndWait({ analysisType: "sky-view-factors", geometries: buildings,
  sensorPoints: [[110,90,1.5],[110,130,15]], sensorNormals: [[0,-1,0],[0,1,0]] });
```

## View out

```ts
const view = { analysisType: "view-out", outputs: ["composition", "areas"] } as const;
// Output "areas" requires an areas layer. Use the lawn ring from Design variants.
const park = { type: "Feature", id: "park", properties: {},
  geometry: { type: "Polygon", coordinates: [lawn] } } as const;
const areas = { type: "FeatureCollection", features: [park] } as const;
const viewResult = await client.runAreaAndWait(view, polygon, { buildings, vegetation: trees, layers: { areas } });
console.log(viewResult.warnings);
```

## Heat

```ts
const utci = { analysisType: "thermal-comfort-index", physics: "advanced", ...weather } as const;
const tcs = { ...utci, analysisType: "thermal-comfort-statistics", subtype: "heat-stress" } as const;
const wall = { ...utci, analysisType: "wall-surface-temperature" } as const;
// Use installations from Design variants or Sun and solar.
const result = await client.runAreaAndWait(wall, polygon, { ...layers, installations });
if ("wallSurfaceTemperature" in result) {
  const walls = result.wallSurfaceTemperature;
  console.log(walls?.summaryColumns(), walls?.dailyProfile(), walls?.topBuildings("max-c", 10));
}
```

## Interior rooms

```ts
// Supply wallMesh, windowMesh, the other barriers and sensorPoints in room metres.
// Nest every barrier and opening in geometry.payload. The server rejects a flat barrier.
const barriers = { south: { category: "wall", geometry: { payload: wallMesh } },
  ...otherBarriers };
const windowS = { category: "window", geometry: { payload: windowMesh }, glazingTransmittance: 0.7 };
const room = await client.runAndWait({ analysisType: "daylight-factor", barriers,
  openings: { windowS }, sensorPoints, windowArea: 4 });
const payload = { analysisType: "energy-balance", latitude: lat, longitude: lon, weatherData: yearRows,
  dateFilters: { period: year }, zoning: { mode: "storeys" }, heatWave: {} } as const;
const result = await client.runAreaAndWait(payload, polygon, { buildings });
console.log(result.warnings);
const wave = result.heatWave;
if (!wave) throw new Error("No heat-wave result");
const hourly = wave.hourly;
wave.zoneIds.forEach((id, z) => {
  const air = hourly?.airTemperature.subarray(z * wave.hours, (z + 1) * wave.hours);
  console.log(id, wave.peakAirTemperature[z], air?.filter(t => t > 26).length);
});
```

## Jobs and recovery

```ts
import { areaScheduleFromJSON, areaScheduleToJSON } from "@infrared-city/infrared-sdk";
// Use the Sky view payload from the quick start. Supply db and runKey.
let schedule = await client.runArea(payload, polygon, { buildings,
  onAccepted: (jobId, tile) => db.addJob(runKey, jobId, tile) });
await db.save(runKey, JSON.stringify(areaScheduleToJSON(schedule)));
schedule = areaScheduleFromJSON(JSON.parse(await db.load(runKey)));
let state = await client.checkAreaState(schedule);
while (!state.isComplete) {
  await new Promise(resolve => setTimeout(resolve, 5000));
  state = await client.checkAreaState(schedule);
}
if (schedule.uncertainSubmissions?.length) throw new Error("Check job history before retry");
if (!state.failedCount && !schedule.failedSubmissions.length) {
  const merged = await client.mergeAreaJobs(schedule);
  await db.saveResult(runKey, merged);
} else { // After the retry, poll the saved schedule again.
  schedule = await client.runArea(payload, polygon, { buildings, retryFrom: schedule });
  await db.save(runKey, JSON.stringify(areaScheduleToJSON(schedule)));
}
```

## Webhooks

```ts
import { WEBHOOK_EVENT_SUCCEEDED, WEBHOOK_EVENT_FAILED, verifyWebhookSignature } from "@infrared-city/infrared-sdk";
// Use the Sky view payload. Supply your receiver URL, rawBody, headers and signing secret.
const webhookUrl = "https://your-app.example/hooks/infrared";
await client.webhooks.register(webhookUrl, "production"); // Once
const schedule = await client.runArea(payload, polygon, { buildings, webhookUrl,
  webhookEvents: [WEBHOOK_EVENT_SUCCEEDED, WEBHOOK_EVENT_FAILED] });
// In the receiver, before parsing JSON:
if (!await verifyWebhookSignature(rawBody, headers, secret)) throw new Error("Bad signature");
```

## Results and export

```ts
import { areaGridHasValue, areaResultToGeoTiff, sharedLegendRange, registryFixedRange } from "@infrared-city/infrared-sdk";
// Supply two ground results, baseline and variant. Supply a grid result and a cell index for the validity check.
const limits = sharedLegendRange([baseline, variant]);
const windLimits = await registryFixedRange("wind-speed");
const valid = areaGridHasValue(result, cell);
await areaResultToGeoTiff(result, { path: "result.tif" });
// Use columns and values from Surfaces terrain and sensors. Supply a ray hit, mesh and xyz.
// Copy cookbook/apps/facades-3d/src/sample.ts next to this file.
import { cellFromHit, cellInfo, cellsAtPoints, surfaceStats } from "./sample";
const k = cellFromHit(hit, mesh.geometry);
if (k >= 0 && surfaceHasValue(columns, k)) console.log(cellInfo(columns, values, k));
const cells = cellsAtPoints(columns, xyz, 0.5);
const perBuilding = surfaceStats(columns, "building", true);
```

## Saved city

```ts
// Use point from Coordinates and geometry and utci from Heat.
// Supply h, the height of model z = 0 above sea level in metres.
const project = client.project({ site: "city", project: "block" });
const build = { city: polygon, buildings, trees, ground, height: { h0_orthometric_m: h }, payloads: [utci, sun] };
const saved = await project.update(build);
console.log(saved.variant, saved.gaps, saved.warnings);
await project.addArea("block", polygon);
const edits = [{ op: "add", layer: "trees", points: [point], height_m: 10, crown_m: 6 }] as const;
const change = { variant: "park", base: "live", area: "block", edits };
const update = await project.update(change);
console.log(update.added, update.gaps, update.warnings);
if (update.gaps.length) throw new Error("Check missing results before you compare");
const table = await project.compare("block", ["thermal-comfort-index", "direct-sun-hours"]);
// Optional estimate: await project.price({ ...change, exact: true });
// Use Python to call project.protect. TypeScript has no public protect method.
// Alternative import from Jobs and recovery with the original payload, merged result and schedule:
// await project.takeOver({ city: polygon, buildings, results: [{ payload, result: merged, schedule }] });
```

## Sharing

```ts
// Supply reportPassword from server storage.
const report = await client.storage.reportFromTemplate("city-block", "twin-viewer", ["city/block"], {
  page: { title: "City block", subtitle: "Solar radiation" }, access: "private", password: reportPassword,
});
const link = await client.storage.share("city", { project: "block", kind: "long", ttlSeconds: 7 * 86400, label: "review" });
```

## Runtime and workers

```ts
// vite.config.ts
import { defineConfig } from "vite";
export default defineConfig({
  optimizeDeps: { exclude: ["@infrared-city/infrared-sdk"] },
  build: { target: "es2022" },
});
```

```ts
// Browser entry. Use a server proxy for requests that need an API key.
import coreUrl from "@infrared-city/infrared-sdk/core.wasm?url";
import { initializeCore } from "@infrared-city/infrared-sdk";
await initializeCore({ url: new URL(coreUrl, location.href) });
```

```ts
// Worker file. In the page: import { createWorkerClient } from "@infrared-city/infrared-sdk/worker";
import { serveSdkWorker } from "@infrared-city/infrared-sdk/worker";
serveSdkWorker();
```

```ts
// Alternative Node entry. Use a fresh process on Node 22 or later.
import { initializeCore } from "@infrared-city/infrared-sdk";
import { createHash } from "node:crypto";
await initializeCore({ threads: 4 });
// For a stable cache key, supply the same JSON encoding and key order on every call.
function inputHash(canonicalJson: string): string {
  return createHash("sha256").update(canonicalJson).digest("hex");
}
```
