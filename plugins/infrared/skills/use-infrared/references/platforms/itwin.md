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
- **Never start a paid run without an exact price, a cap and explicit
  confirmation.** We saw a charge for a window our app refused. Check
  inputs first, call `price({ ...inputs, exact: true })` and set
  `maxTokens` near 1.2 times that price within the approved budget.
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

See [the frame and tile guide](itwin-tiles-and-frame.md) for the element
query, coordinate conversion and result placement.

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
