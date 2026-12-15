# Bentley iTwin and other BIM hosts

How to bring Infrared results into an iTwin Studio plugin or an iTwin.js
viewer on an iModel. Most of it also holds for other BIM or CAD hosts with
a building model and a 3D viewport. Plan the app itself with
[app-design](../app-design.md); the SDK calls are in the rest of this skill.

## The shape that worked

```
iModel ─► translator ─► SDK inputs (metres, SDK frame) ─► price ─► run
                                                              │
viewport ◄─ ground drape + facade tiles ◄─ result converter ◄─┤
panel    ◄─ cards, zone statistics, charts ◄──────────────────┘
```

A headless core (no UI, no host API) with two small versioned JSON shapes
between it and the UI kept the app easy to change: a **translator output**
(iTwin, iModel and changeset, units, frame, element id → SDK input) and a
**results manifest** (run, cost, provenance, layers with analysis, unit,
legend, tiles and bounds, or why a layer is missing).

A useful build order: shell and IPC → SDK worker that prices a tiny city →
site data around the model → translator → one run → result converter
(ground first, then facades) → panel → package and try a second iModel.

## Hard facts

In the Studio builds we used, the SDK did not start in the renderer.
We used a Node worker in the backend. Geometry conversion still froze
Studio because the backend main thread also served the UI.

- **Never block the backend main thread.** One slow handler can freeze
  the window. Keep synchronous work below about 20 ms. Use an event-loop
  delay probe at startup and during a run. Move planning, polygon work
  and conversion to [workers](../typescript/threads-and-workers.md).
  Call `await initializeCore()` once in each SDK worker before its first call.
- **Check the endpoint.** The default is production. Accept a different
  `INFRARED_BASE_URL` only if Infrared supplied it. A mistake can cost money.
- **Check the heaviest tile first.** A worker can run out of memory after
  you pay. Simplify heavy installation meshes before you ask for a price.
- **Check the layer, window and keys.** Use an allow-list for each TypeScript
  payload. The SDK can silently drop unknown top-level keys and use a
  default. The analysis payload uses a flat `timePeriod` (`startMonth`,
  `startDay`, `startHour`, `endMonth`, `endDay`, `endHour`). For weather selection,
  `dateFilters.period` has nested `start` and `end` objects with `month`,
  `day` and `hour`. See [time windows](../03-time-period.md).
- **Check the inputs before you start a paid run.** For a saved city,
  call `project.price({ ...inputs, exact: true })` for the job count.
  Set `maxTokens` within the approved budget. A wrong time window can
  still cost tokens.
- **API keys never go to the frontend, logs, URLs or package.** Anyone
  who gets a key can use it. Mask secrets in every error before you log
  it or return it to the frontend. Test with a dummy key.
- **Sanitise report and SDK HTML with an allow-list.** Scripts can run
  with the viewer's access. Exclude embedded content, event attributes,
  script URLs and CSS `url()`.
- **Use a bare-earth terrain model (DTM).** A surface model (DSM) makes
  roofs and trees part of the ground.
- **Undo a partial start.** Serve tiles on loopback with a session token.
  On startup failure or deactivation, close the server, remove handlers
  and stop workers. Otherwise they can keep serving data.
- **Run the type check, tests and lint before every Studio build.** We
  saw the CLI write a bundle even with type errors.

## Placing the model

- **One frame.** Converting once into the SDK frame (metres from the
  south-west corner of the polygon's bounding box) avoids most "result in
  the wrong place" bugs. Overlaying the inputs on the model before the
  first paid run catches the rest. See [essentials](../essentials.md).
- **Grade and datum.** iModels often sit at an arbitrary height. Check
  the ground level against the terrain, or the house floats or sinks.
- **No geolocation.** Many iModels have no location. An assumed placement
  (latitude, longitude, north) works; label it as assumed in the UI.
- **Neighbours.** For ground analyses, neighbouring buildings go in
  `buildings`, not `context`, or shadows stop at tile edges
  ([terrain and context](../analyses/11-terrain-and-context.md)).
- **Rooms.** Many iModels have no room elements; spatial elements can be
  lights or section drawings. Deriving rooms from the building geometry
  and checking them on the model saved a wasted indoor run.

Start with a building you can recognise in plan and a point whose height
you know. [Read the elements](#read-the-elements) and [set the frame](#set-the-frame).
Then check the [ground values](#read-ground-values) and the position of
[facades and roofs](#place-facades-and-roofs).

## Drawing results

- **Ground** results drape on the terrain as an image or tiles. Check the
  orientation on a known building. Grid row 0 is south. XYZ tiles
  count from the north.
- **Facades and roofs** come from the [saved city](../saved-city.md).
  Check that the renderer supports the tiles. Attach them as a reality model.
- **View depth.** The viewport fits its depth range to the iModel's
  project extents and ignores decorations, so terrain and context drawn
  as decorations can clip. Widening the session's project extents (and
  keeping the original box for camera framing) fixed it.
- **Texture filtering.** Reality-model textures ignore the glTF nearest
  filter, so classed colours blur at class borders. Splitting borders
  into geometry or upsampling the texture keeps them sharp.
- **Changing hour or analysis** means attaching another tileset; a
  reality model cannot be recoloured in place.
- Picking layers by their facts (analysis, kind, period) and following the
  saved city's links held up better than parsing layer ids
  ([saved-city](../saved-city.md)).

## Runs, cost and reopening

- Results belong to the iTwin and iModel; storing the changeset, design
  revision and settings with each run lets the app mark results outdated.
- On reopen, Studio can deliver the project's settings and the stored
  runs in any order. Treat an unknown pin as "checking", not "not run".
- Studio is one shared window. Screenshots for checks can be automated
  through its debugging port; one agent at a time should drive it.
- Use public iTwin.js APIs to reduce the risk of a break on a host update.

## Signs you are done

The input overlays match the model. Every promised case ran on the real
model and the app reopens with the same values. Card numbers agree with a
second computation. Screenshots of every mode at a narrow and a wide panel
look right. A second, unrelated iModel opens. The report says what was not
tested.

## Read the elements

Read the open iModel through the backend API. Page this ECSQL query
and yield between pages so that Studio can respond.

```sql
SELECT g.ECInstanceId id, c.CodeValue cat, p.CodeValue model,
       g.UserLabel label, g.Origin.X ox, g.Origin.Y oy, g.Origin.Z oz,
       g.BBoxLow.X lx, g.BBoxLow.Y ly, g.BBoxLow.Z lz,
       g.BBoxHigh.X hx, g.BBoxHigh.Y hy, g.BBoxHigh.Z hz, g.Yaw yaw
FROM bis.GeometricElement3d g
JOIN bis.Category c ON c.ECInstanceId = g.Category.Id
JOIN bis.Element p ON p.ECInstanceId = g.Model.Id
ORDER BY g.ECInstanceId
```

1. Map categories to buildings, installations, trees and ground. List
   unmapped elements so the user can check what is missing.
2. Set the site box around the selected elements. Without a selection,
   we used the 2nd to 98th percentile of the origins on each horizontal
   axis, plus a margin. One stray point can stretch the site for kilometres.
   Draw the box and check that all important buildings fit.
3. Export geometry in batches with the async API. Pieces can arrive in
   any order. Collect them by element ID and replay them in the original
   element order. This keeps the inputs stable between runs.
4. Look up the render material, then the category. **Never invent a
   material.** A guess can change the heat map. Leave `material` out
   and mark the entry as unmapped. Keep the element ID for picking.
5. Clip to the box. For ground polygons we snapped vertices to a 1 cm
   grid. When a polygon operation failed, we tried again at 1 mm.

## Set the frame

Transform project coordinates to Earth-centred, Earth-fixed (ECEF)
coordinates with the iModel's `ecefLocation` transform. Use
`Cartographic.fromEcef` to get longitude and latitude. Use radians
throughout the calculation. Convert GeoJSON degrees to radians first.

The SDK uses a sphere of radius 6,371,000 m. Web Mercator gives the
wrong scale. Take `lon0` and `lat0` at the south-west corner of the
city polygon's bounding box. Keep the cosine at that latitude.

```text
x east  = 6371000 * (lon - lon0) * cos(lat0)
y north = 6371000 * (lat - lat0)
z up    = height in metres relative to the model datum
```

Pass fetched buildings with their `origin` intact. The SDK can then
move them into the run frame. When we passed bare meshes without the
origin, the buildings sat about 25 m off. Overlay the inputs on the
iModel before you pay. Look for duplicate neighbours and floating roofs.

## Read ground values

Use the SDK's readers. For an area run, use `physical_grid()` or
`areaGridValuesF32`. For a [saved city](../sharing-and-report-pages.md#build-your-own-viewer),
export the ground layer with `export_geotiff` or `exportGeoTiff`.
Check the unit and legend of each layer. Keep missing cells separate
from zero.

XYZ tile rows start in the north. SDK grid row 0 is south. For a drape,
keep the corners in SW, SE, NE, NW order and check the known building.
The SDK can compute the whole city box. Mask the picture to the actual
ground footprint. Exclude the fill plane from the mask.

## Place facades and roofs

1. Start with the SDK tileset at `facts.tiles`. In Studio we kept only
   leaf contents. The parent tiles repeated the geometry with coarser
   textures, so the viewer drew the model several times.
2. Check that the renderer supports the exported GLB files. Load
   each shared layout once. A copy for every tile exhausted memory.
3. Colour the value texture with the layer legend. Use nearest sampling.
   For a pick, read the stored value. Display colours can blur.
4. Read the root `height`. Use `base_m` if supplied. Otherwise add
   `h0_orthometric_m` and the geoid separation `geoid_n_m`. Shift the
   tileset root along local up by the model base height minus this SDK
   base height, both relative to the same ellipsoid. Check the known
   point in side view. We once saw an 8 m gap.
