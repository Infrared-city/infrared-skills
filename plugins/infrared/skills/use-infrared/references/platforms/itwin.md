# Infrared in a Bentley iTwin app

Use this page to add Infrared results to an iTwin Studio plugin or an
iTwin.js viewer on an iModel. The same rules hold for most BIM or CAD hosts
with a building model and a 3D viewport. Plan the app first with
[app-design](../app-design.md). The SDK calls are in the rest of this skill.

## How the pieces fit

```
iModel (live model) ─► translator ─► SDK inputs (metres, SDK frame) ─► price ─► run
                                                                         │
viewport ◄─ ground drape + facade tiles ◄─ result converter ◄─ saved city / result
panel    ◄─ cards, zone statistics, charts ◄────────────────────────────┘
```

Keep the core headless (no UI, no host API). Let the UI read two versioned
JSON shapes: a **translator output** (iTwin, iModel and changeset; units;
frame; input counts; element id → SDK input) and a **results manifest**
(run, tokens, provenance, layers with analysis, case, unit, legend, stats,
tiles and bounds, or the reason a layer is missing).

## Rules that break correctness, money or the platform

| Rule | What breaks if you ignore it | Check |
|---|---|---|
| Run the SDK in the plugin backend (Node) or a worker. Studio's renderer blocks WebAssembly and `eval`. | The SDK does not load. | No SDK import in the frontend bundle. |
| Never block the backend main thread: in Studio it is the UI process. Keep each synchronous step under about 20 ms; use `worker_threads` for decode, geometry and statistics. | The whole Studio window freezes. | An event-loop delay probe in the log. |
| Call `initializeCore()` once per worker or process that uses the SDK. | `CoreNotReadyError`. | A fresh worker prices a tiny city. |
| Choose the endpoint on purpose and log it. Keep keys in the backend only; mask them in every error sent to the frontend. | Wrong system billed; leaked keys. | Search the package for key patterns. |
| Price exactly before every run, cap at about 1.2 × the price, start only on an explicit confirmation. | Unplanned spend. | A test that an unpriced run is refused. |
| Use one frame: the SDK frame (metres from the south-west corner of the polygon's bounding box). Convert once, in one place. Check grade and datum. | Results in the wrong place, floating or sunk. | Overlay the inputs on the model and LOOK. |
| For ground analyses put neighbouring buildings in `buildings`, not `context` (see [terrain and context](../analyses/11-terrain-and-context.md)). | Shadows stop at tile edges. | No straight shadow seam at low sun. |
| Check every payload's time keys against the SDK fields ([time period](../03-time-period.md)). | A dropped key silently runs a default window. | A whitelist test. |
| Terrain from a bare-earth model (DTM), never a surface model. | Roofs and trees become ground. | Compare with a known level. |
| Decode facade tiles (meshopt) in the backend; write plain GLB. Attach them as a reality model. | The renderer cannot decode them under the CSP. | A facade layer draws. |
| Read the saved city by following its links; pick layers by their facts (analysis, kind, period), never by parsing ids. | Reads break on format changes; wrong layer drawn. | Layer-picker tests. |
| Public iTwin.js APIs only; keep the Studio lint green. Serve tiles from a loopback server with a session token. | App refused or broken on update; other programs read results. | Lint green; bind-address test. |
| Never show data you did not get. A future climate needs a generated weather file with its provenance on the card. | A false result. | A missing input shows a plain reason. |

## Host facts that cost time

- **View depth.** The viewport fits its depth range to the iModel's project
  extents and ignores decorations. Terrain or context drawn as decorations
  can clip. Widen the session's project extents to cover them; keep the
  original box for camera framing.
- **Texture filtering.** Reality-model textures ignore the glTF nearest
  filter, so classed facade colours blur. Split class borders into
  geometry or upsample the texture.
- **No recolouring of a reality model.** To change hour or analysis,
  attach another tileset (or draw your own graphics).
- **Rooms.** Many iModels have no room elements; spatial elements can be
  lights or drawings. Derive rooms from the building geometry and check
  them on the model before an indoor run.
- **No geolocation.** An iModel without an ECEF location needs an assumed
  placement (latitude, longitude, north). Label it in the UI.
- **Restore order.** On reopen, profile and run records can arrive in any
  order. Treat an unknown pin as "checking", not as "not run".
- **One shared window.** Studio is one GUI; automate screenshots through
  its debugging port and let only one agent drive it at a time.

## Build order

1. Shell: backend, frontend widget, typed IPC, loopback tile server.
2. SDK worker: `initializeCore`, endpoint guard, exact price of a tiny city.
3. Site data around the model (terrain, buildings, trees); overlay and look.
4. Translator: iModel elements → SDK inputs, element map kept; overlay and look.
5. One run, then the saved city with variants for design options.
6. Result converter: ground drape first, then facade tiles.
7. Panel: cards with one number and a chart, zone statistics, picks, legend.
8. Package; clean install on a second iModel.

## Done means

- Type check, tests and lint pass; a second, unrelated iModel opens.
- Input and site overlays were made and looked at; results sit on the model.
- Every promised case ran on the real model; the app reopens with the same
  values. No test data in the app.
- Every card number checked by a second computation.
- Screenshots of each mode at a narrow and a wide panel were looked at.
- The report says what does not work and what was not tested.
