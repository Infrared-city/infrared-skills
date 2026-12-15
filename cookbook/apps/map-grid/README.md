# Map grid: sky view factor on a map

MapLibre (light basemap) + deck.gl `BitmapLayer`. Draw an area or use the default
one in central Vienna. The panel shows the tile count and token estimate before you run.
Press **Run** to get the sky view factor of each 1 m ground cell.

![Sky view factor over central Vienna](screenshot.png)

## Contents

- [Run it](#run-it) · [Files](#files) · [Setup in the browser](#setup-in-the-browser)
- [Run a site](#run-a-site) · [Draw the grid with BitmapLayer](#draw-the-grid-with-bitmaplayer) · [Legend and units](#legend-and-units)
- [Other analyses](#other-analyses)

## Run it

Follow the [browser app setup](../README.md#run-a-browser-app).

## Files

| File | What it does |
|---|---|
| `src/main.ts` | Core start, client, map, draw tool, preview, Run. |
| `src/grid-image.ts` | `areaGridValuesF32` → coloured canvas. Flips the rows (row 0 = south). |
| `src/ramp.ts` | A viridis ramp and the HTML legend. |
| `vite.config.ts` | Dev server + the proxy from `../cloudflare-proxy/src/proxy.ts`. |

Runnable app: [cookbook/apps/map-grid](https://github.com/Infrared-city/infrared-skills/tree/main/cookbook/apps/map-grid)
(Vite + TypeScript, no framework). Copy it, then change the analysis and the area.
See [Results](https://infrared.city/docs/sdk/#what-comes-back) and
[Tiling and runs](https://infrared.city/docs/sdk/#run).

What it does: light basemap, draw a polygon (or a default one), site and cost
preview, **Run**, the result as a `BitmapLayer`, a legend with units, progress text.

## Setup in the browser

```ts
import coreUrl from "@infrared-city/infrared-sdk/core.wasm?url";
import { initializeCore } from "@infrared-city/infrared-sdk";

await initializeCore({ url: new URL(coreUrl, location.href) });
```

- Use the `client` setup from the cookbook map app. The
  [proxy](../cloudflare-proxy/README.md) adds the API key on the server.
- Vite: `optimizeDeps.exclude: ["@infrared-city/infrared-sdk"]` and `build.target: "es2022"`.

## Run a site

```ts
const polygon = { type: "Polygon" as const, coordinates: [ring] };     // ring: [lon, lat][] , closed
// Use your meshes if available. This example fetches public buildings.
const buildings = await client.buildings.getBuildingsInArea(polygon, { analysisType: "sky-view-factors" });
const p = await client.previewArea(polygon, { payload: { analysisType: "sky-view-factors" }, buildings, exact: true });
status(`${p.tileCount} tile(s), about ${p.estimatedCostTokens} tokens`);           // optional estimate

// Continue when the user selects Run.
const result = await client.runAreaAndWait({ analysisType: "sky-view-factors" }, polygon, {
  buildings,
  retries: 0,
  onProgress: (s) => status(`${s.completedCount} of ${s.totalCount} tiles done`),
});
if (!("gridShape" in result)) throw new Error("Expected a ground grid.");
```

The full app sets `maxTokens` to the estimate. The example above omits this optional limit.

## Draw the grid with BitmapLayer

```ts
const [rows, cols] = result.gridShape;
const values = areaGridValuesF32(result);               // real units, NaN = no value
const range = legendRange(result, "exact") ?? [0, 100]; // or "trimmed" (2nd to 98th percentile)
const image = ctx.createImageData(cols, rows);
for (let y = 0; y < rows; y += 1) {
  const src = rows - 1 - y;                              // row 0 is SOUTH: flip for north-up
  for (let x = 0; x < cols; x += 1) {
    const v = values[src * cols + x];
    if (Number.isNaN(v)) continue;                       // transparent (buildings, outside the area)
    image.data.set([...colour(v, range), 255], (y * cols + x) * 4);
  }
}
ctx.putImageData(image, 0, 0);
new BitmapLayer({
  id: "grid", image: canvas, opacity: 0.85,
  bounds: result.bounds as [number, number, number, number],     // [west, south, east, north]
  textureParameters: { minFilter: "nearest", magFilter: "nearest" },
});
```

- Pass the bounds as a flat `[w, s, e, n]` array.
- Check alignment: the NaN holes must sit on the basemap's buildings.
- `colour` is your own ramp between the legend bounds (the app has a viridis
  table in `src/ramp.ts`). The SDK has no value-to-colour function.
- No canvas code? `await renderGridPng(grid2d, { analysisType, reverseRows: true })` gives a PNG
  (a `Uint8Array`) coloured with the Infrared registry; `grid2d` is `rows` arrays of `cols` values.
  `reverseRows: true` puts north at the top. Missing cells are transparent.
  Use `URL.createObjectURL(new Blob([png]))` as the layer `image`.

## Legend and units

Title with units, a gradient bar, min / mid / max. Units: SVF in %, solar radiation
in kWh/m² over the period, UTCI in °C, wind speed in m/s, sun hours in h.
Pedestrian wind comfort is classes: use `result.legend`, not a ramp. See
[grid conventions](../../../plugins/infrared/skills/use-infrared/references/results.md#ground-grids).

## Other analyses

Change `analysisType`.
For an estimate, use the same `payload` and buildings as the run.
Use `runAreaAndWait` for the wind map. The SDK automatically blends
wind speed across overlapping tiles along the wind direction.

Weather analyses also need `weatherData`,
`latitude`, `longitude` and `dateFilters` (see [facades](../facades-3d/README.md)).
