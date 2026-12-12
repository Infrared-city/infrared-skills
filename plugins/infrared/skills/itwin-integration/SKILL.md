---
name: itwin-integration
description: Builds Infrared climate simulations (UTCI heat stress, solar, sun hours, wind) into a BIM host application: an iTwin Studio plugin, an iTwin.js viewer on an iModel, or another host with a building model and a 3D viewport. Covers the product shape, site data, the model-to-SDK translator, result conversion and drawing in the viewport, zone statistics, SDK traps, and the checks to pass before done. Use when the user wants to integrate Infrared into iTwin, iTwin.js, an iModel, Bentley tools, or a BIM or CAD plugin backend. For plain SDK scripts, web maps, Grasshopper or Rhino, use use-infrared instead.
license: Apache-2.0
---

# Infrared inside an iTwin app

This skill is for integrators. It teaches the patterns, the traps and the checks. The SDK calls are in the skill `use-infrared` (same plugin): read its references `saved-city` and `versions-and-preview` first
([saved-city](../use-infrared/references/saved-city.md), [versions-and-preview](../use-infrared/references/versions-and-preview.md)). If that skill is not installed, install the `infrared` plugin: it ships both skills.
Bentley iTwin Studio is the main example. The patterns hold for any host that has a BIM model and a 3D viewport.

## Requirement levels

| Level | Meaning | What you do |
|---|---|---|
| **MUST** | Breaks correctness, security, money or the platform if you ignore it. It has an ID (M1 to M24), a reason and a check. | Do it. Run the check. Put the proof in your report. |
| **SHOULD** | The pattern we found best. It has a trade-off. | Use it unless you have a reason. Write the reason if you differ. |
| **MAY** | An example or a choice: our UI, colours, zone names, numbers, names of modules. | Replace it freely. |

A sentence with no label is explanation. The reference files tag each section with its level. One example integration is never the requirement: the MUST list is.

## MUSTs for every host (M1 to M12, M14, M16 to M20)

| ID | MUST | What breaks | Check |
|---|---|---|---|
| M1 | Run the SDK only where WebAssembly is allowed (a Node backend or a worker). Never in a renderer whose CSP blocks WASM (Studio). | The SDK does not load. | No SDK import in the frontend bundle. The app prices a tiny city. |
| M2 | Choose the API endpoint on purpose. Production is the default. Set `INFRARED_BASE_URL` explicitly if you need another endpoint, guard it in code and log it at start. | You bill real jobs by mistake, or hit the wrong system. | A test of the guard. The start log shows the endpoint. |
| M3 | Call `initializeCore()` once in every worker, thread or process that uses the SDK. | `CoreNotReadyError`. | A fresh worker prices a tiny city. |
| M4 | Keep heavy CPU work off the host's UI thread (in Studio, the backend main thread). No CPU work over about 20 ms in a handler, route or timer. Use workers and async APIs. | One blocking call freezes the whole window. | An event-loop delay probe. Log the maximum at start and during a run. |
| M5 | Ask the exact price first. Cap every run (about 1.2 x the exact price). Log every token. Never start a run without a price. Check the study window and the layer BEFORE the price. Start a paid run only with an explicit confirm flag. | Unplanned spend (a window the resolver refused was still billed). | A test that start refuses an unpriced or unconfirmed run. |
| M6 | Keep keys and tokens in the backend. Never in the frontend, a log, a screenshot, a URL or the package. Mask known secrets in every error that crosses to the frontend and check every reply. Read developer key files only from folders the host lists, never from a package. | Leaked credentials. | Search the package and bundles for key patterns and key files. A test: a handler that throws a key reaches the frontend masked. |
| M7 | Read the saved city by following its links. Never build store paths. Never parse a layer id. | Reads break when the format changes. | No path literals in code. |
| M8 | Choose a layer by its facts (analysis, kind, period). Choose a part layer only by its part name. Refuse an ambiguous match. | You draw the wrong layer. | Tests of the layer picker. |
| M9 | Use ONE frame: the SDK frame (metres, origin at the south-west corner of the bounding box of the city polygon). Convert once, in one place. | Results sit in the wrong place. | The inputs overlay on the model. A known building lies where it should. |
| M10 | For ground analyses, put the buildings around the site in `buildings`, not in `context`. | The SDK removes such context inside the detail zone: shadows stop at tile edges. | A tile-lattice overlay at the lowest-sun hour shows no straight shadow seam. |
| M11 | Estimate memory per tile and refuse a tile over budget BEFORE the price. | A WebAssembly out-of-memory kills the worker after you paid. | A test with an oversize tile. |
| M12 | Build payloads with the right time keys and check every payload against a key whitelist. | The SDK drops an unknown key without an error: the run uses a default window. | A whitelist test. |
| M14 | Terrain comes from a bare-earth DTM. Never a surface model (DSM) as bare earth. | Roofs and trees become ground.. | Compare the DTM with a known level. Look for pits. |
| M16 | Move result tiles to the model's heights. | Results float or sink. | A side view: tiles touch the ground. |
| M17 | Draw a ground result where the model has ground, right way up, with the corners in the right order. | A flipped or shifted picture. | The overlay on a known building. |
| M18 | Never show data you did not get. A fallback is not shown as real. A future climate needs a made weather file with its provenance on the card. | A false result. | A missing input shows a plain reason. |
| M19 | Recompute every number a card shows by a second method. It must be plausible and it must tell places apart. | A wrong or empty headline. | The numbers table is in the report. |
| M20 | LOOK at the overlay or screenshot before you claim a result. Attach it. | Confident, wrong numbers from a misaligned input. | Pictures in the report. |

## MUSTs when they apply (M13 external 3D services, M15 facade layers, M21 to M23 iTwin Studio, M24 rendering report HTML)

| ID | MUST | What breaks | Check |
|---|---|---|---|
| M13 | Requests to the experimental 3D wind and flood services ([wind](references/experimental-3d-wind.md), [flood](references/experimental-flood.md)): send closed manifold meshes; for wind and flood make thin sheets into watertight cell solids, but for facade pressure send the building solids unchanged (cell solids gave a false peak); a projected terrain grid in metres that covers the domain. Follow that service's origin rule. | The service refuses the request or the roof vanishes. | The service accepts it. A picture and a cell count. |
| M15 | Facade tiles: decode meshopt in the backend and write plain GLBs (no meshopt extension left). Use the SDK's own tileset. Keep the shared layout once. | A host CSP can block WebAssembly, so the renderer's meshopt and Draco decoders fail. Copies of the layout exhaust memory. | A facade layer draws within the memory limit. |
| M21 | In iTwin Studio use public iTwin.js APIs only. Keep the Studio lint green. Do not use `@alpha` APIs: keep per-iTwin state in a store you own, keyed by iTwin and iModel. | The app is refused or breaks on update. | The lint command is green. |
| M22 | Serve tiles from a loopback server with a session token. Close it on deactivate. If a start step fails, undo what already started. | Other programs read your results. A half-started backend leaks handlers. | A test of the bind address. A failed start leaves nothing running. |
| M23 | Run the type check, the unit tests and the lint before any build or reload. | The Studio CLI writes a bundle even with type errors. | All three are green, then build. |
| M24 | Never render raw report or SDK HTML. Pass it through an allow-list sanitiser (drop script, iframe, object, embed, link, meta, `on*` attributes, `javascript:` URLs and style `url()`). | Script runs in the renderer with your access. | A sanitiser test with hostile input. |

## Two versioned contracts (SHOULD)

Keep the core headless. Let any UI read two versioned JSON shapes only: a translator output (source iTwin, iModel and changeset; profile; units; frame with centre, city polygon and site box; input counts; terrain provenance; element map from model id to SDK input piece) and a results manifest (run id, status, tokens; provenance; layers with analysis, case, unit, legend, stats, tile paths and bounds, or the reason a layer is missing). Put a version string in each (for example `translator-output/1`). A new field means a new version. Validate both at the boundary.

## What is only an example (MAY)

The Studio plugin shape, the panel and card design, the colours, zone names, IPC method names, module names and file layout, the numbers in the examples (size limits, tolerances, ramps),
and product choices such as "read the live model" are examples. Replace them.

**Example app terms** (words from our example app, not SDK terms): a "case" is one set of run settings; "Scenarios" and "Live" are two app modes (what-if studies, and forecast hours); a "zone" is a named area with statistics; "stand", "station" and "dome" are element kinds of one venue. Use your own names. The MUST list is the definition of a correct integration.

## How to use this skill

1. Read [platform-itwin](references/platform-itwin.md) and answer its decision table. Write the answers down.
2. Build in the order below. Do not build the viewer before the translator is proven.
3. After each step, do its check from [tests-and-checks](references/tests-and-checks.md).
4. Before you say "done", pass the list at the end.

| Step | Build | Read |
|---|---|---|
| A | App shell: backend, frontend, IPC, tile server | [platform-itwin](references/platform-itwin.md) |
| B | SDK worker: `initializeCore`, endpoint guard, price | [sdk-rules](references/sdk-rules.md) |
| C | Site data around the model | [site-data](references/site-data.md) |
| D | Translator: model to SDK inputs | [translator](references/translator.md) |
| E | One run, then the saved city | [sdk-rules](references/sdk-rules.md) |
| F | Result converter and drawing | [result-converter](references/result-converter.md), [visualisation](references/visualisation.md) |
| G | Cards, zone statistics, drawn areas | [widget-queries](references/widget-queries.md) |
| H | Package and clean-install test | [tests-and-checks](references/tests-and-checks.md) |
| X | **Experimental:** 3D wind and flood services (access on request, not in the SDK) | [3D wind](references/experimental-3d-wind.md), [flood](references/experimental-flood.md) |

Do the ground drape before facades. Ground needs one WebP decoder. Facades need a decoder and meshopt.

## The backend main thread (the Studio UI process): never block it

In Studio the plugin backend is the UI process. In our tests, work on its main thread froze the whole window: model post-steps took 13 s, one facade conversion 8 s per layer, result processing 1 s.
Move the work to a `worker_threads` pool and keep main to send and await. Use the async export of the model's geometry and replay the pieces in element order (the async call can return them in any order).
Send typed arrays as transferable objects. Measure with an event-loop probe. (**MUST M4**; the pool design is **SHOULD**.)

## Definition of done (every line is a MUST)

1. Type checks, the unit tests and the host lint pass.
2. The site-data overlay and the inputs overlay were made, LOOKED AT, and match the model.
3. The tile-lattice overlay was made over a result and LOOKED AT: no seam, no shift.
4. Every card number has a second computation, and each is plausible and meaningful. The table is in the report.
5. A screenshot of the user path (panel to map) was LOOKED AT.
6. Every run had an exact price and a cap. Tokens are logged.
7. The package has no keys and no source data. A second model opens with a generic profile.
8. The report says what does NOT work as plainly as what works, and what you did not test.
