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

## Where the SDK runs

In the Studio builds we used, the renderer's content security policy
blocked WebAssembly and `eval`, so the SDK moved to the plugin backend
(Node) or a worker, with `initializeCore()` once per worker
([threads-and-workers](../typescript/threads-and-workers.md)). In Studio the backend main thread is
also the UI process: in our builds a 13 s geometry step and an 8 s facade
conversion froze the whole window. Moving heavy work to `worker_threads`
and keeping each synchronous step short fixed it. API keys stay in the
backend; errors that cross to the frontend are worth masking.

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
- **Terrain** from a bare-earth model (DTM). A surface model turns roofs
  and trees into ground.
- **Rooms.** Many iModels have no room elements; spatial elements can be
  lights or section drawings. Deriving rooms from the building geometry
  and checking them on the model saved a wasted indoor run.

## Drawing results

- **Ground** results drape on the terrain as an image or tiles. Check the
  orientation on a known building (row 0 is south).
- **Facades and roofs** come from the saved city (1.3 preview; see
  [versions-and-preview](../versions-and-preview.md)) as meshopt-compressed tiles. Decoding them
  in the backend and writing plain GLB lets the renderer show them under
  the CSP. Attach them as a reality model.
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

- An exact price before each run, a cap near 1.2 × that price and an
  explicit confirmation kept spend predictable.
- Results belong to the iTwin and iModel; storing the changeset, design
  revision and settings with each run lets the app mark results outdated.
- On reopen, Studio can deliver the project's settings and the stored
  runs in any order. Treat an unknown pin as "checking", not "not run".
- Studio is one shared window. Screenshots for checks can be automated
  through its debugging port; one agent at a time should drive it.
- Public iTwin.js APIs only and a green Studio lint avoid surprises on
  host updates. Serving tiles from a loopback server with a session token
  keeps other programs out.

## Signs you are done

The input overlays match the model. Every promised case ran on the real
model and the app reopens with the same values. Card numbers agree with a
second computation. Screenshots of every mode at a narrow and a wide panel
look right. A second, unrelated iModel opens. The report says what was not
tested.
