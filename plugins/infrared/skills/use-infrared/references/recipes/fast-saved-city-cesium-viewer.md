# Fast saved-city viewer in CesiumJS

**Contents**

- [Example](#example) · [Settings](#settings) · [Do not](#do-not) · [Check it](#check-it)

Use this to show the results of a [saved city](../saved-city.md#build-your-own-viewer)
in CesiumJS and keep it fast. Cesium 1.146.0 is tested. The tileset is
standard 3D Tiles with REPLACE refinement. Cesium picks the level from the
screen-space error (SSE). Write no code that switches levels by distance.
Coarse levels show averages per building or block. Fine levels show the
cell values.

Serve the city folder with `Range` support (see [3D viewer](https://infrared.city/docs/guide/3d-viewer/)).
Read the layer list and the [legend](../saved-city.md#read-the-legend) as shown there.

## Example

Save as `out/index.html`. Put the city in `out/vienna/`.

```html
<!doctype html><meta charset="utf-8">
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/cesium@1.146.0/Build/Cesium/Widgets/widgets.css">
<script src="https://cdn.jsdelivr.net/npm/cesium@1.146.0/Build/Cesium/Cesium.js"></script>
<style>html,body,#view{margin:0;width:100%;height:100%}</style>
<div id="view"></div>
<script type="module">
const project = "vienna/", analysis = "sky-view-factors";
const phone = matchMedia("(pointer: coarse)").matches;
const viewer = new Cesium.Viewer("view", {
  baseLayer: false, baseLayerPicker: false, geocoder: false, animation: false,
  timeline: false, navigationHelpButton: false,
  requestRenderMode: true, maximumRenderTimeChange: Infinity,   // draw only on request
});
const scene = viewer.scene;
scene.skyAtmosphere.show = false; scene.fog.enabled = false;
scene.globe.enableLighting = false; scene.skyBox.show = false;
Cesium.RequestScheduler.maximumRequestsPerServer = 18;

// One Resource per URL. Retry a failed tile once, only on HTTP 503.
const res = (url) => new Cesium.Resource({ url: url.href, retryAttempts: 1,
  retryCallback: (_r, err) => err?.statusCode === 503 });
const json = async (url) => (await fetch(url)).json();
const pointer = new URL(`${project}v/live.json`, document.baseURI);
const rootUrl = new URL((await json(pointer)).root, pointer);
const root = await json(rootUrl);
const layer = root.layers.find((l) => l.kind === "facades" && l.facts.analysis === analysis);

const common = {
  maximumScreenSpaceError: phone ? 24 : 16,
  dynamicScreenSpaceError: true, dynamicScreenSpaceErrorDensity: 0.0002,
  dynamicScreenSpaceErrorFactor: 24, dynamicScreenSpaceErrorHeightFalloff: 0.25,
  foveatedScreenSpaceError: true, foveatedConeSize: 0.1,
  foveatedMinimumScreenSpaceErrorRelaxation: 0, foveatedTimeDelay: 0.2,
  skipLevelOfDetail: false, preferLeaves: false,
  cacheBytes: 256 * 2**20, maximumCacheOverflowBytes: 512 * 2**20,
  cullRequestsWhileMoving: true, cullRequestsWhileMovingMultiplier: 60,
  preloadWhenHidden: false, preloadFlightDestinations: true,
  // customShader: the colour shader of the 3D viewer guide (no lights needed)
};
const tiles = await Cesium.Cesium3DTileset.fromUrl(res(new URL(layer.facts.tiles, rootUrl)), common);
scene.primitives.add(tiles);

// Trees: a second tileset, shown only when the camera is near.
const t = root.layers.find((l) => l.kind === "trees");
const treeUrl = t && (t.facts.tiles ?? t.facts.trees?.tiles?.tileset);
if (treeUrl) {
  const trees = await Cesium.Cesium3DTileset.fromUrl(res(new URL(treeUrl, rootUrl)),
    { ...common, show: false });
  scene.primitives.add(trees);
  viewer.camera.changed.addEventListener(() => {
    const h = viewer.camera.positionCartographic.height;
    trees.show = trees.show ? h < 4000 : h < 2500;     // two limits: no flicker
    scene.requestRender();
  });
}

// Phone: light canvas while a finger moves the map, sharp at rest.
const dpr = devicePixelRatio, rest = Math.min(dpr, 1.5) / dpr, move = 1 / dpr;
viewer.resolutionScale = rest;
if (phone && move < rest) {
  let timer, down = false;
  const set = (s) => { if (viewer.resolutionScale !== s) { viewer.resolutionScale = s; scene.requestRender(); } };
  const c = viewer.canvas, o = { capture: true, passive: true };
  c.addEventListener("pointerdown", () => { down = true; }, o);
  c.addEventListener("pointermove", () => { if (down) { clearTimeout(timer); set(move); } }, o);
  addEventListener("pointerup", () => { down = false; timer = setTimeout(() => set(rest), 400); }, o);
}

// Draw again while tiles load and for 3 s after motion; else draw nothing.
let until = 0; const kick = () => { until = performance.now() + 3000; };
viewer.camera.moveEnd.addEventListener(kick); viewer.camera.changed.addEventListener(kick);
setInterval(() => { if (performance.now() < until || tiles.statistics.numberOfPendingRequests
  || tiles.statistics.numberOfTilesProcessing) scene.requestRender(); }, 250);

await viewer.zoomTo(tiles);   // opens at the overview, from the bounds of the layer
kick();
</script>
```

## Settings

| Setting | Why |
|---|---|
| `maximumScreenSpaceError` 16 desktop, 24 phone | Fewer, coarser tiles. A phone cannot draw more. |
| `dynamicScreenSpaceError` on | Far tiles at a low angle get coarser. |
| `foveatedScreenSpaceError` on | Tiles at the screen edge load later. |
| `skipLevelOfDetail: false` | Keeps REPLACE correct: a parent shows until its children are ready. |
| `cacheBytes` 256 MiB, overflow 512 MiB | A set of tiles stays in memory. Heap stays low on a phone. |
| `cullRequestsWhileMoving` on | No request for a tile that the camera has already left. |
| `preloadFlightDestinations` on | A `flyTo` loads the target while it flies. |
| `preloadWhenHidden` off | A hidden layer (trees) requests nothing. |
| `requestRenderMode` on, explicit `requestRender()` | No frames when nothing changes. The phone stays cool. |
| `maximumRequestsPerServer` 18 | Stays inside the limit of the browser. |
| Unlit tiles, no sky, fog or lighting | The tiles carry their colour. Less work per frame. |
| Phone `resolutionScale` 1.5 at rest, 1 while moving | Cesium reads the depth buffer on each touch move. Fewer pixels, less lag. |
| Trees only when near | Trees add hundreds of draw commands at the overview. |
| Retry once on 503 | One failed tile must not leave the view unsettled. |

## Do not

- **Do not** load the full-detail layer at the overview. Use a tileset with coarse levels, and let SSE choose. Check that the root has a coarse level. Without it, the overview loads every cell.
- **Do not** `fetch` tile or `.bin` files yourself to "warm" them. Cesium then asks for the same file again. One URL, one request.
- **Do not** wait for a service worker without a time limit. A worker that blocks the first request freezes the page. If you use one, cache only files that never change, set a time limit, and test a return visit after five minutes.
- **Do not** write your own distance switch between levels. REPLACE refinement does it.
- **Do not** set `skipLevelOfDetail` or `preferLeaves` on a saved city. The viewer then draws levels that overlap.
- **Do not** draw a no-value cell as a result. Grey, or the building average as a drawing only. Show no number on click.
- **Do not** build a path from file names. Follow the links from `v/live.json`.
- **Do not** add a Cesium ion token or an API key to the page. Tiles are static files.

## Check it

Open the page at the overview, with an empty browser cache. In the console:

```js
const r = performance.getEntriesByType("resource").filter((e) => /\.(glb|json|bin)/.test(e.name));
const n = {}; r.forEach((e) => { n[e.name] = (n[e.name] || 0) + 1; });
console.log("requests", r.length, "repeated URLs", Object.values(n).filter((c) => c > 1).length,
  "MB", (r.reduce((s, e) => s + e.transferSize, 0) / 1e6).toFixed(1),
  "heap MB", Math.round(performance.memory?.usedJSHeapSize / 1e6));   // Chrome only
```

| Check | Pass |
|---|---|
| Repeated URLs | 0 |
| Time to settle (no pending request, `tiles.tilesLoaded`) | Seconds, not tens of seconds |
| Data at the overview | Far less than the whole city |
| JS heap after a flight to 200 m and back | Under about 0.5 GB (1 GB is a risk on a phone) |
| Tiles in view (`tiles.statistics.numberOfTilesWithContentReady`) | Few at the overview, more when you zoom |
| One tile fails (block it in the dev tools) | The view still settles |

Measure the same camera, the same window size and the same cache state
for each run. Compare with a reference viewer of the same city: time to settle, MB and
heap. Run the zoom from 16 km to 200 m too. A fast overview that
loads everything at the first zoom step is not fast.
