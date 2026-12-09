# SDK rules and traps for an integration

Levels: **MUST** (with an ID), **SHOULD**, **MAY**. This page is about integration. The calls are in the skill `use-infrared`:
[saved-city](../../use-infrared/references/saved-city.md) and [versions-and-preview](../../use-infrared/references/versions-and-preview.md).
Features marked **(preview)** exist only in 1.3 builds. Build numbers are in versions-and-preview (skill `use-infrared`).

## 1. Set-up  (**MUST M1**, **M2**, **M3**)

- Production is the default endpoint. If you need another, set `INFRARED_BASE_URL` on purpose, refuse unknown values in code, and log the endpoint at start. (**M2**)
- `await initializeCore()` once in each worker, thread or process that uses the SDK. Without it you get `CoreNotReadyError`. A test that parses a weather file needs it too. (**M3**)
- The SDK is a WebAssembly kernel: Node 18 or later, and a Node 22 or later can load the threaded core. Run it in a `worker_threads` Worker in a plugin backend. (**M1**)
- Package the worker bundle and the SDK together with its generated and threaded-core folders next to your app. Do not copy host libraries (`@itwin/*`).
- The kernel has a memory cap of about 4 GiB. An out-of-memory ends the worker. Refuse big tiles before you price ([translator](translator.md) section 6). (**M11**)

## 2. Price, cap, run  (**MUST M5**)

- Ask the EXACT price first: `price({ exact: true })` for a saved city, `previewArea(polygon, { ..., exact: true })` for an area run. The fast price is an estimate and cannot see saved results. A price sends no job and costs no token.
- Set `maxTokens` to about 1.2 x the exact price. Log every token spent.
- An identical repeat inside the job retention window is usually not billed (the use-infrared skill, reference `saved-city`, "Price, cache and repeats").
  UTCI and statistics runs send the 36 hours before the window in some builds, and then a repeat is paid again: check the notes of your build.
- A "0 tokens, 0 of N tiles" run can be kept results from an identical earlier run. Check that the layer has data before you trust it.
- Prices move with geometry and cache. Price again after ANY input change: the price can rise when the surroundings change (new job keys).
- Server failures are refunded. A failed tile throws `AreaRunError`, but the variant IS saved with a gap: `update({ variant, edits: [] })` sends the gap again. Do NOT repeat a saved call with edits: it applies them twice. Read `variants()` first.
- After a restart your app may hold a run that was only priced. The SDK forgets such a price: the run cannot start. Treat "started in the UI, still priced in the engine" as a lost start and fail it with a plain message. (**SHOULD**)
- Ask the user's yes before a paid run unless the product owner set a budget. Never start a run in a loop. (**MAY**: a policy)

## 3. Payload rules and traps  (**MUST M12**)

- A time window: `timePeriod` is FLAT (`startMonth, startDay, startHour, endMonth, endDay, endHour`). `dateFilters.period` is NESTED (`{ start: { month, day, hour }, end: { ... } }`). They are not interchangeable.
  The SDK drops an unknown top-level key WITHOUT an error. Keep a whitelist of payload keys and refuse anything else before you send.
- A window is a date span with a DAILY hour range: "1 Mar 08 to 30 Sep 18" means hours 08 to 18 of every day. One hour: start hour equals end hour. Hours are local standard time of the weather file.
  An hour range across midnight is refused for solar and thermal analyses. One run gives ONE value per cell for its window (no time series): 36 forecast hours are 36 runs.
- Sun hours counts hourly samples inclusive at both ends: a 12 to 18 h window gives up to 7, not 6. Say it on the card or use an exclusive end (send the end hour minus one). Store a flag on the run record so old runs keep their end. (**MUST M19**)
- Validate the study window and the layer before you ask the price. Pick a "hottest day" from the weather file first (highest daily maximum dry-bulb, ties to the higher daily mean, then the earlier date): it is free.
- Send an explicit `User-Agent` on every request to a 3D service and its result host. The default Node agent got HTTP 403 "error code: 1010" from edge protection, once after the job was paid.
- Do not use the npm `geotiff` package inside the SDK worker (it pulls a web-worker shim and crashed the worker). Write minimal GeoTIFF bytes and check them with the service.
- Thermal comfort `physics`: leave it unset (default `advanced` in 1.3 builds) or use `advanced-wind` (the local wind of the site; several times the price per tile; **SHOULD** where wind matters). `advanced-moist` is the old name of `standard`. Check `physics` against the closed set of tiers before the request.
  `v1` and `detail` are deprecated (they run as `standard` with a warning). Sun analyses take no `physics` (a `TypeError`). **(preview)**
- Wind speed: use the directional blend merge (`strategy="directional_blend"`; the default in 1.3 builds). A wind-speed run takes ONE speed and ONE direction, and each pair is its own paid layer. The speed is a linear scalar on a wind-factor field.
  For a forecast hour you can scale the nearest of several direction layers (your own logic: test the linearity).
- Weather: a station lookup, or your own EPW file (`parseEpw(text).filterHours({ period })`). A gap in the weather inside the window stops the run before billing. Hours in a typical-year EPW run 1 to 24.
- Fetched public buildings without `origin` sit about 25 m off. Always give the origin.
- Trees: give height and crown. A tree edit can cost several hundred tokens. No terrain in a valley gives flat full sun.
- Free checks (**SHOULD**), no job and no token: `validatePolygon`, `prepareAnalysisPayload`, `polygonOrigin`, `lonLatToLocalPoints`, `previewArea` (fast and `exact: true`). Run them first on any hand-off.

## 4. Choose a statistic that tells places apart  (**MUST M19**)

- `thermal-comfort-statistics` has NO threshold setting. In a hot climate "heat stress" (UTCI of 26 C or more) can be 100 % in every cell for a week. That map says nothing.
- Use the UTCI model with `utciOutput: "histogram"` **(preview)**. A saved city then keeps one ground share layer per edge (find each by its facts: `role` `part` and `facts.part` `hours-share-utci-ge-<edge>`; never parse the layer id) (edges -40, -27, -13, 0, 9, 26, 32, 38, 46 degrees C): the percent of the window hours at or above the edge. The share inside one class is the difference of two layers.
- Measure the spread on your site and pick the edge that tells places apart. In a hot climate the middle 90 % of cells spanned 100 % at 26 C, 65 to 70 % at 32 C and 10 to 39 % at 38 C. (**MAY**: the choice of edge)
- A part layer has its own `tiles` and `stats` only when the server wrote them. List the layers and verify that `tiles` exists before you build a card on it. We saw part layers with no cells for the statistics model.

## 5. Saved city: updates and refresh  (**SHOULD**) **(preview)**

- Build the city once. A change is a variant that pays only the tiles near the change.
- After a change of the ground INPUTS (model edit, surroundings, installations), update all analyses of the variant in ONE call. In our runs a single-analysis update left the other analyses of the same variant without a tile pointer ("layer has no tiles"),
  and one combined update rebuilt them from the stored raw results for a small price. This is the best fit to our evidence, not a statement from the SDK source. Offer a "refresh all results" action with its exact price first.
- `update` and `price` of a saved city refuse `contextBufferM`.
- View-out needs `layers: { areas, landmarks }` in every call that carries it.
- Sub-areas (`addArea`, `areaStats`, `compare`, `combine`) are **(preview)**.
- Store precision: ground values are stored in steps (for example 0.1 for UTCI and wind; solar 0.1 kWh/m2). A short evening window can show only two colours: choose windows with enough sun. For checks use the exact float grid (`exportGeoTiff`).

## 6. Experimental 3D wind and flood services  (**MUST M13**)

These services are experimental and not part of the SDK. Read [experimental-3d-wind](experimental-3d-wind.md) and [experimental-flood](experimental-flood.md). The rules below are the short form:
- Every building is ONE closed manifold mesh: every edge in exactly two triangles. An open mesh is refused. Overlapping boxes in ONE entry were refused, the same boxes as two entries gave their union.
- A thin sheet (a roof, a deck, a plate) is not solid for such a model. Thousands of overlapping per-triangle slabs vanished. Sample the sheet into cells of the model's own cell size, make it a few cells thick, and turn each face-connected group of cells into ONE closed mesh.
- The service has its own cell size and its output slices can be coarser than the cells above the ground layer: a thin object can show at one height and not at another.
- Origin: the service may place its window around a CENTRE, while the SDK frame uses the south-west corner. Read the origin rule of each and never mix them. A wrong origin put results half a window away. (**M9**)
- Terrain grid for flooding: bare earth, a projected CRS in metres (a geographic CRS such as EPSG 4326 was refused), covering the whole domain plus a margin (a grid that did not cover the domain was refused). (**M14**)
- Do not quote a result as validated because the request was accepted. "It ran" means cell counts and a picture, not a validation.
- A facade pressure coefficient needs its reference speed and height. Do not headline an outlier: report a high percentile and drop thin slab faces.
- Send no trees if the model has none, and say so on the card.

## Newer rules from field use

- A design edit can reprice the WHOLE city when it changes the change box. Always ask the exact price first, even for a small edit.
