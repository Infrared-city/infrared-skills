# The result converter: saved city to the viewport

Levels: **MUST** (with an ID), **SHOULD**, **MAY**. Drawing rules are in [visualisation](visualisation.md). SDK calls are in the skill `use-infrared` (saved city).

## Choose the result source (**MUST M8**, **M18**)

Validate the manifest version and match the iTwin, iModel, changeset, profile, site pack, design option and settings.
Select the run, case, analysis, surface and period. Mark a mismatch as outdated. Show the reason for missing data.
Keep file references relative to the authorised store. Resolve them for the current session only.

- For an area result, use [areaGridValuesF32 and result bounds](../../use-infrared/references/typescript/map-grid.md). Keep the original numerical grid. For surfaces, see [facade sampling](../../use-infrared/references/typescript/facades-sampling.md).
- For a saved city (preview), use the store procedure below. Check the user's access on every read. A plugin installation does not copy results to iTwin Reality Data.

Where each part runs:
- Backend: store reads, WebP decode, facade conversion (in a worker), the loopback tile server.
- The frontend draws plain GLB files and PNG images. It has no service key. Use loopback in Studio and authenticated routes in a web app.

## 1. Follow the store links  (**MUST M7**, **M8**)

A saved city is a set of static files named by their content. Start at `project.json`, then the variant pointer, then the root, then the list of layers. Every file names the next one with a relative link.
- Resolve each link inside the store root. Refuse a path that leaves it. Never build a path from a pattern.
- A layer has a `kind` (`ground`, `facades`, `walls`, `grey`, `trees`, `terrain`, `indoor`, `jobs`) and `facts` (`role`, `part`, `parent`, `dims`, `tiles`, `legend`, `unit`, `values`, `analysis`, `height`).
  Read the facts and the kind. NEVER take apart a layer id: it is an opaque key. NEVER take "the first layer of a kind": the order is not a rank.
- Pick a layer by analysis, kind, period (and climate). A layer with `role: "part"` is an extra (for example the hours share of a UTCI class). Choose it ONLY by its part name. Refuse zero or several matches and name them.
- A layer with no `facts.tiles` has nothing to draw. Show the reason.
- A cloud store is read with a short-lived read credential from the SDK (valid about an hour). Sign each request in the backend and renew the credential before it ends. Cache immutable files by hash within the authorised account. Check access before reuse.

## 2. Ground layers: WebP tiles to one coloured picture  (decoding and sampling **MUST**; the rest **SHOULD**)

**MUST M7:** check the `format` string before you decode. Accept only the versions you tested (for example `infrared-ground-tiles/1`) and refuse any other with a plain message. Do the same for the value coding name (`value_u16_webp`, `value_u8_webp`, `value_u16_png`, `value_u8_png`).

1. Read the ONE index `facts.tiles`: `{ format: "infrared-ground-tiles/1", tiles: [[z, x, y, file, offset, length]], files, px }`.
2. For each tile of the finest zoom, read the bytes `[offset, offset + length)` of its file with an HTTP range request. Each tile is a 512 px lossless WebP of value codes. No directory file is needed.
3. Decode the WebP in the backend (**MUST M1**), for example with `@jsquash/webp` (its WebAssembly file ships as an asset).
4. Decode the codes (**MUST**): `value_u16_webp` is `R * 256 + G`, no data = 65535. `value_u8_webp` is `R`, no data = 255. Then `value = lo + step * code` with `lo` and `step` from `facts.values`.
   Check the byte order on a real tile with a known value before you trust the decoder.
   ```ts
   const code = u16 ? (rgba[i] << 8) | rgba[i + 1] : rgba[i];
   const nodata = facts.values.nodata?.code ?? (u16 ? 65535 : 255);
   const value = code === nodata ? NaN : facts.values.lo + facts.values.step * code;
   ```
5. Colour each code with the layer legend through ONE look-up table per legend and coding. Legend kinds: `ramp` (linear between stops, or `binned` = the colour of the stop below) and `classes` (`from <= v < to`).
   Truncate channels like numpy (`Math.trunc`) so colours match the SDK's own export. A cell with no value gets a neutral grey. (**SHOULD**)
6. Sample NEAREST. Keep one texel per value cell. No resampling. (**MUST**: values must stay true.)
7. Write one PNG and a JSON with the four corners (SW, SE, NE, NW in lon/lat) and the size. (**MUST M17**)
8. Show a result only inside the model footprint ([translator](translator.md) section 7). (**SHOULD**)

Ranged legends (**SHOULD**): for a sequence (forecast hours) colour with ONE range over all steps, so a scrub never changes colours. Let the tile server take the range in the URL.

## 3. Facade, roof and wall layers: 3D Tiles to plain GLB files

The SDK writes 3D Tiles 1.1 with `EXT_meshopt_compression` and `KHR_mesh_quantization`. Values are in property textures (`value` and `no_value`). There is NO colour page. The geometry layout is shared in a separate file.
A plain GLB needs both the content file and the layout file that the content names.

1. **MUST M15:** use the SDK's NATIVE tileset (`facts.tiles`). Do not wrap exported GLB files in a tileset of your own.
2. **MUST M15:** decode meshopt in the backend (`MeshoptDecoder.decodeGltfBuffer` from `meshoptimizer`). Write plain GLBs with every meshopt buffer view decoded and inlined and no `EXT_meshopt_compression`. A host CSP without `wasm-unsafe-eval` stops the renderer's meshopt and Draco decoders (so Google 3D Tiles, which use Draco, cannot draw there). Caching a decoded layout is optional. Keep the layout ONCE per level: inlining a copy into every GLB exhausted memory (up to 6 copies of about 300,000 triangles).
3. (**SHOULD**) Preserve the tile hierarchy and levels of detail. If an ancestor repeats the same geometry with a coarser texture and the viewer draws both, test a leaf-only view. Check coverage and memory.
4. (**MUST**) Colour the value page with the layer legend. The page is a PNG: `value_u16_png` (RGBA, R = high byte, G = low byte, 65535 = no data) or `value_u8_png`.
5. (**SHOULD**) The renderer ignores the glTF sampler and filters linearly, so a texture smears inside a face. Repeat each page pixel k times per side (k = 4 while the page stays under 16 M pixels, else 3 or 2) and move every UV half a texel inside its surface rectangle.
6. (**SHOULD**) Write plain GLB files: float positions and UVs, plain indices, one colour page, nearest sampling. Drop value pages, feature ids and metadata. Read numbers from the store, not from the drawn tile.
7. **MUST M16:** move the tileset root along its up axis from the SDK height (orthometric height plus geoid separation, from the root's `height` fact) to the model's height reference. Check on one known point. Without this, tiles float or sink (we measured 8 m once).
8. **MUST M4:** convert in a worker.
9. (**MAY**) Draw with `attachRealityModel` ([platform-itwin](platform-itwin.md) section 6).
10. (**SHOULD**) Hide model elements under the tiles. Keep trees visible.

Do not draw every 1 m cell as its own geometry. In one test 3.1 M cells gave 1.14 M triangles and 65 MB per layer, and the orbit frame time rose from 58 ms to 92 ms (95th percentile).

## 4. The Studio tile server (**MUST M22**)

- Listen on `127.0.0.1`, a random port, with a random session token in the path. Give this temporary address only to the local viewer. Never log or save it. Close the server on deactivate.
- Routes name a store, a variant and a layer. The server follows the store links itself (**M7**). The frontend never builds a store path. (**SHOULD**)
- Cache by content. Re-read a variant root on each tileset request (the variant can change). (**SHOULD**)
- A missing `facts.tiles` returns an error with the reason. The card shows it. (**MUST M18**)

## 5. Values and zones  (**SHOULD**)

- Read values from the same ground tiles without a new job. A point sample is one cell. A zone table is the cells inside each zone polygon. See [widget-queries](widget-queries.md).
- Facade values: the SDK reads `surfaceValues` and `buildingMeans` (no new job). Map pieces to model elements through the `elementToInput` map of the translator.
- Values are stored in steps. Check against native statistics. A resampled export can change peaks.

## 6. Known converter faults

- A layer without `facts.tiles` after a partial update: see [sdk-rules](sdk-rules.md) section 5. Show the reason.
- Cells smear at face edges when you skip the pixel repeat and the half-texel UV move.
- Memory exhaustion from inlined layouts (section 3, step 2).
- A seam at a tile border is an INPUT problem ([translator](translator.md) section 8), not a converter problem. Check the inputs first.

## Newer rules from field use

- **MUST M8:** find result layers by their facts across ALL parts of a saved city. The facade layers of a variant can sit in another part than the one of the base variant. Never choose by city or part name.
- **SHOULD:** one result index serves every view (see `widget-queries.md`, newer rules).
