# Bentley iTwin and other BIM hosts

How to bring Infrared results into an iTwin Studio plugin or an iTwin.js
viewer on an iModel. Most of it also holds for other BIM or CAD hosts with
a building model and a 3D viewport. Plan the app itself with
[app design](../app-design.md).

## Contents

- [App structure](#app-structure) · [Protect the host](#protect-the-host) · [Model location](#placing-the-model)
- [Drawing](#drawing-results) · [Reopen a run](#runs-cost-and-reopening) · [Checks](#signs-you-are-done)
- [Elements](#read-the-elements) · [Frame](#set-the-frame) · [Ground values](#read-ground-values)
- [Facades and roofs](#place-facades-and-roofs)

## App structure

```
iModel ─► translator ─► SDK inputs (metres, SDK frame) ─► price ─► run
                                                              │
viewport ◄─ ground drape + facade tiles ◄─ result converter ◄─┤
panel    ◄─ cards, zone statistics, charts ◄──────────────────┘
```

Keep the simulation code separate from the host interface. Save the
element IDs, units, coordinate frame and changeset with the inputs.
For each result, store the analysis, cost, unit, legend, tiles and
bounds. Record why a layer is missing.

## Protect the host

Use a Node worker in the backend if the SDK cannot start in the renderer.

- **Never block the backend main thread.** One slow handler can freeze
  the window. Move planning, polygon work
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
  read `tokens` from `await project.price({ ...inputs, exact: true })`.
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
- **Run the type check, tests and lint before every Studio build.**
  The CLI can write a bundle with type errors.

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
  requires a visual check before you run an indoor study.

Start with a building you can recognise in plan and a point whose height
you know. [Read the elements](#read-the-elements) and [set the frame](#set-the-frame).
Then check the [ground values](#read-ground-values) and the position of
[facades and roofs](#place-facades-and-roofs).

## Drawing results

- **Ground** results drape on the terrain as an image or tiles. Check the
  orientation on a known building. See [grid orientation](../interpretation/grid-conventions.md#the-grid).
- **Facades and roofs** come from the [saved city](../saved-city.md).
  Check that the renderer supports the tiles. Attach them as a reality model.
- **View depth.** The viewport fits its depth range to the iModel's
  project extents and ignores decorations, so terrain and context drawn
  as decorations can clip. Widening the session's project extents (and
  keeping the original box for camera framing) can prevent this.
- **Texture filtering.** Reality-model textures ignore the glTF nearest
  filter, so classed colours blur at class borders. Splitting borders
  into geometry or upsampling the texture keeps them sharp.
- **Changing hour or analysis** means attaching another tileset; a
  reality model cannot be recoloured in place.
- Select layers by analysis, kind and period. Follow the
  [layer links](../sharing-and-report-pages.md#build-your-own-viewer).

## Runs, cost and reopening

- Results belong to the iTwin and iModel; storing the changeset, design
  revision and settings with each run lets the app mark results outdated.
- On reopen, Studio can deliver the project's settings and the stored
  runs in any order. Treat an unknown pin as "checking", not "not run".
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
2. Set the site box around the selected elements. Check for distant points
   that stretch the box. Draw it over the model.
3. Export geometry in batches with the async API. Pieces can arrive in
   any order. Collect them by element ID and replay them in the original
   element order. This keeps the inputs stable between runs.
4. Look up the render material, then the category. **Never invent a
   material.** A guess can change the heat map. Leave `material` out
   and mark the entry as unmapped. Keep the element ID for picking.
5. Clip to the box. Inspect broken ground polygons before you repair them.

## Set the frame

Transform project coordinates to Earth-centred, Earth-fixed (ECEF)
coordinates with the iModel's `ecefLocation` transform. Use
`Cartographic.fromEcef` to get longitude and latitude. Convert the angles from
radians to degrees. After `await initializeCore()`, use
`lonLatToLocal(polygonOrigin(polygon), lon, lat)` for each vertex.
Keep z in metres above the model datum. See [SDK coordinates](../geospatial-crs.md#the-sdk-projection).

Keep the `origin` of fetched buildings. A bare mesh can move if its
origin differs from the run origin. Overlay the inputs on the
iModel before you pay. Look for duplicate neighbours and floating roofs.

## Read ground values

Use the [grid readers](../interpretation/grid-conventions.md) or
[the saved layer](../sharing-and-report-pages.md#build-your-own-viewer).
XYZ tile rows start in the north. For a drape,
keep the corners in SW, SE, NE, NW order and check the known building.
The SDK can compute the whole city box. Mask the picture to the actual
ground footprint. Exclude the fill plane from the mask.

## Place facades and roofs

1. Start with the SDK tileset at `facts.tiles`. If the viewer draws
   the same building twice, check for both parent and child tiles.
2. Check that the renderer supports the exported GLB files. Load
   each shared layout once to limit memory use.
3. Colour the value texture with the layer legend. Use nearest sampling.
   For a pick, read the stored value. Display colours can blur.
4. Read the root `height`. Use `base_m` if supplied. Otherwise add
   `h0_orthometric_m` and the geoid separation `geoid_n_m`. Shift the
   tileset root along local up by the model base height minus this SDK
   base height, both relative to the same ellipsoid. Check the known
   point in side view.
