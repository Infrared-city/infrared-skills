# Facades 3D: solar radiation on facades and roofs

three.js viewer. It runs solar radiation (June to August) with
`analysisSurfaces: "all"` and draws every facade and roof cell in its own colour.
Move the pointer over a wall to see the value of that cell.

![Solar radiation on facades and roofs in central Vienna](screenshot.png)

## Contents

- [Run it](#run-it) · [Files](#files) · [Run on surfaces](#run-on-surfaces)
- [Convert render buffers to BufferGeometry](#convert-render-buffers-to-buffergeometry) · [Scene frame](#scene-frame) · [Hover value](#hover-value)
- [Checks](#checks) · [Memory](#memory) · [Sample values](#sample-values)
- [What you need to know](#what-you-need-to-know) · [1. Pick: raycast hit → value and ids](#1-pick-raycast-hit--value-and-ids) · [2. Sample at your own 3D points](#2-sample-at-your-own-3d-points)
- [3. Statistics per building or per surface](#3-statistics-per-building-or-per-surface) · [4. Export](#4-export) · [Check the result](#check-the-result)

## Run it

Follow the [browser app setup](../README.md#run-a-browser-app).
Set the south-west corner in degrees. Set the width east (`w`), height north
(`h`) and cell size (`grid`) in metres. For example, append
`?lon=16.3712&lat=48.2078&w=300&h=250&grid=1.5` to the URL.
The default site spans 0.002° east and 0.0013° north. The default cell
size is 3 m. Use positive dimensions and a cell size of at least 0.25 m.
Check the cell size, sensor count and estimate in the panel before you run.
The app uses the nearest station within 100 km. Check the station and [time period](../../../plugins/infrared/skills/use-infrared/references/inputs.md#daily-hours) for your site.

## Files

| File | What it does |
|---|---|
| `src/main.ts` | Core start, client, buildings and weather, preview, Run, hover. |
| `src/surface-mesh.ts` | Render buffers → three.js mesh + shader. Also `cellIndex`, `cellIsValid`. |
| `src/sample.ts` | Pick a cell, sample at 3D points, stats per building or surface, CSV/JSON export ([guide](#sample-values)). |
| `src/context-mesh.ts` | All buildings as one grey mesh. |
| `src/ramp.ts` | A colour ramp and the HTML legend. |

Use [the app code](src/main.ts) to run the analysis. Use [surface-mesh.ts](src/surface-mesh.ts)
to draw the [render buffers](../../../plugins/infrared/skills/use-infrared/references/results.md#render-buffers) as one mesh.
The shader reads one value per cell.

## Run on surfaces

Solar radiation, sky view factor, direct sun hours and daylight availability can
run on surfaces. Set `analysisSurfaces` to `"facades"`, `"roofs"` or `"all"`. The
ground grid is then not computed.

```ts
const stations = await client.weather.getWeatherFileFromLocation(lat, lon, 100); // km, nearest first
if (!stations.length) throw new Error("No station within 100 km.");
const period = { start: { month: 6, day: 1, hour: 6 }, end: { month: 8, day: 31, hour: 20 } };
const weatherData = await client.weather.filterWeatherData(stations[0].uuid, { period });

const input = {
  analysisType: "solar-radiation", analysisSurfaces: "all", surfaceGridSize: 3, // cell size, m
  latitude: lat, longitude: lon, dateFilters: { period }, weatherData,
} as const;
const columns = await client.runAreaAndWait(input, polygon, { buildings, retries: 0 });
if (!("kind" in columns) || columns.kind !== "surface-columns") {
  throw new Error("Expected facade and roof values.");
}
const buffers = surfaceRenderBuffers(columns);
const values = surfaceValuesF32(columns);                // kWh/m², NaN = no value (tooltips)
const range = legendRange(values, "trimmed") ?? [buffers.valueMin, buffers.valueMax];
```

- A target building can extend outside the polygon. A bigger `surfaceGridSize` means fewer sensors.
- To draw later, [save the layout with the values](../../../plugins/infrared/skills/use-infrared/references/results.md#render-buffers).

## Convert render buffers to BufferGeometry

```ts
const b = buffers;
// One vertex per outline corner. Positions are relative to buffers.anchor.
const frames = b.dims.length / 3;
const position = new Float32Array(b.outline.length / 2 * 3);
const frame = new Float32Array(b.outline.length / 2 * 3);   // nu, nv, cellStart per vertex
for (let f = 0; f < frames; f += 1) {
  const [cx, cy, cz, ux, uy, uz, vx, vy, vz] = b.frames.subarray(9 * f, 9 * f + 9);
  for (let v = 3 * b.outlineOffsets[f]; v < 3 * b.outlineOffsets[f + 1]; v += 1) {
    const s = b.outline[2 * v], t = b.outline[2 * v + 1];  // cell units
    position.set([cx + s * ux + t * vx, cy + s * uy + t * vy, cz + s * uz + t * vz], 3 * v);
    frame.set(b.dims.subarray(3 * f, 3 * f + 3), 3 * v);
  }
}
geometry.setAttribute("position", new THREE.BufferAttribute(position, 3));
geometry.setAttribute("cell", new THREE.BufferAttribute(b.outline, 2));   // (s, t)
geometry.setAttribute("frame", new THREE.BufferAttribute(frame, 3));
mesh.position.set(b.anchor[0], b.anchor[1], b.anchor[2]);  // keep the f64 anchor in the transform
```

Fragment shader (GLSL3 `ShaderMaterial`, `side: DoubleSide`):

```glsl
int j = clamp(int(floor(vCell.x)), 0, nu - 1);
int i = clamp(int(floor(vCell.y)), 0, nv - 1);
int k = cellStart + i * nu + j;                       // the cell under this pixel
ivec2 p = ivec2(k % W, k / W);                        // 2D texture: W = 4096 texels per row
vec3 color = vec3(0.5);
if (texelFetch(uValid, p, 0).r > 0.5) {
  float t = hi > lo ? (texelFetch(uValues, p, 0).r - lo) / (hi - lo) : 0.5;
  color = texture(uRamp, vec2(clamp(t, 0.0, 1.0), 0.5)).rgb;
}
fragColor = vec4(color, 1.0);
```

- Use `surfaceValuesF32(columns)` for the values and `surfaceHasValue`
  for the mask. Zero can be valid.
- Declare `out vec4 fragColor;` in a GLSL3 shader (three.js has no `gl_FragColor` there).
- Frame data as float attributes is exact up to 16.7 million cells per mesh.
- Per-vertex colours are the wrong tool: an outline triangle spans many cells.

## Scene frame

Buildings, `anchor` and frames use one frame: metres from the south-west
corner of the polygon bounding box, x east, y north, z up. Set `camera.up.set(0, 0, 1)` before `OrbitControls`.
Draw the building meshes in grey with `polygonOffset` behind the result, so the
colours win on the same walls.

## Hover value

Raycast the mesh. `hit.faceIndex` gives the 3 vertices; mix their `cell` attribute
with `hit.barycoord` to get `(s, t)`, then `k` with the same rule as the shader.
Show `values[k]` from `surfaceValuesF32` when `surfaceHasValue` confirms the cell has a value.
The app's `src/sample.ts` does this (`cellFromHit`, `cellInfo`). It also samples
at your own points and gives statistics per building:
[sample values](#sample-values).

## Checks

- Compare buffer values with `surfaceValuesF32` and validity with `surfaceHasValue`.
- Check that `corner + anchor` is half a cell from `origin` along each axis.
- Draw the cell centres over the building and check the outline.

## Memory

Treat `buffers.outline` as read-only. It shares storage with `columns.outline`. Call
`client.jobs.captures.forgetSchedule(schedule)` for an unused schedule, and
`layout.free()` for each `FacadeLayout`.

## Sample values

Read values out of a facade and roof result: pick a cell, sample at your own
points, get statistics per building or surface, and export them.
Use [sample.ts](src/sample.ts) with [surface-mesh.ts](src/surface-mesh.ts).
The samples use the SDK `SurfaceColumns` arrays and the [mesh](#convert-render-buffers-to-buffergeometry).

## What you need to know

- A surface is one flat wall or roof part with a grid of `nu` x `nv` cells.
  Surface row `r` owns cells `cellOffsets[r]` to `cellOffsets[r + 1] - 1`.
- A surface id is `"<building id>/<n>"`. The building id is the part before the
  last `/`. Get the id with `surfaceId(columns, row)`.
- `surfaceValuesF32(columns)` gives the physical values (NaN = no value). Make it
  once and keep it. Raw `columns.values` can give plausible wrong numbers.
- Positions use the run frame: metres from the south-west corner of the polygon bounding box,
  x east, y north, z up. `origin` of a surface is the centre of its cell (0, 0).

## 1. Pick: raycast hit → value and ids

```ts
import { cellFromHit, cellInfo } from "./sample";

const values = surfaceValuesF32(columns);                 // once per result
const hit = raycaster.intersectObject(mesh)[0];
const k = hit ? cellFromHit(hit, mesh.geometry) : -1;     // -1 = no cell
if (k >= 0 && surfaceHasValue(columns, k)) {
  const { value, surfaceId, buildingId } = cellInfo(columns, values, k);
}
```

`cellFromHit` mixes the `cell` attribute of the three triangle corners with
`hit.barycoord`, then uses the same cell rule as the shader. `cellInfo` finds the
surface row with a binary search in `cellOffsets`.

## 2. Sample at your own 3D points

```ts
import { cellsAtPoints } from "./sample";

// points: x, y, z, x, y, z, ... in the run frame (for example sensors or clicked points)
const cells = cellsAtPoints(columns, points, 0.5);       // -1 = no surface within 0.5 m
const sampled = Array.from(cells, (k) => (k >= 0 && surfaceHasValue(columns, k) ? values[k] : NaN));
```

For each point, the helper finds the nearest surface plane within the distance
and the cell of that surface's grid that holds the point. `hit.point` of a
three.js raycast is already in this frame, because the mesh sits at `buffers.anchor`.

## 3. Statistics per building or per surface

```ts
import { surfaceStats } from "./sample";

const perBuilding = surfaceStats(columns, "building");   // [{ id, area, mean, min, max, p90 }]
const perSurface = surfaceStats(columns, "surface");
```

- One pass over the typed arrays, then one sort by group and value. No object per cell.
- `mean` and `p90` are area-weighted. Cells with no value do not count.
- By default every cell counts in full. Then `area` and `mean` equal the SDK's
  own `columns.area`, `columns.mean` and `columns.aggregates.buildings`.
- `surfaceStats(columns, "building", true)` weights each cell by the part of it
  that the wall covers (`columns.cellArea`, 0 to 1). Use it when you need the
  true wall area, for example kWh per m² of real facade. On small buildings the
  two ways can differ a lot.

## 4. Export

```ts
import { download, toCsv, toJson } from "./sample";

download("buildings.csv", toCsv(perBuilding));
download("buildings.json", toJson(perBuilding), "application/json");
```

`toCsv` writes a header from the keys of the first row. Both write NaN as an
empty cell or `null`. In Node, write the text with `fs.writeFileSync`.

## Check the result

Compare `surfaceStats(columns, "building")` with `aggregates.buildings`.
Check a pick against `cellsAtPoints` at the same position. At an edge,
the point can belong to two surfaces. Check both IDs.
