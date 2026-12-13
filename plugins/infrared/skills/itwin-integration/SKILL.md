---
name: itwin-integration
description: Add Infrared simulation to an iTwin Studio plugin, an iTwin.js app or a BIM or CAD host. Use this skill to map an iModel, plan a study, show results in the current viewport or give an agent access to results. It applies to buildings, campuses, roads, bridges, rail, ports and utilities. For SDK scripts, web maps, Grasshopper or Rhino, use use-infrared.
license: Apache-2.0
---

# Infrared inside an iTwin app

## Start with the decision

1. Ask which decision the user must make. Identify the asset, the options and the area of interest.
2. Select the surface or height, local time, weather source and design revision. Define the reading that will change the decision.
3. Choose an analysis and statistic from the [seven examples](references/domain-examples.md) and [input matrix](../use-infrared/references/analyses-at-a-glance.md). Check that the analysis uses the required inputs.
4. Plan one complete path from the open model to a selected result. Keep the workflow in the app. Use the existing viewport.

Read [use-infrared](../use-infrared/SKILL.md), [versions and preview](../use-infrared/references/versions-and-preview.md) and [saved city](../use-infrared/references/saved-city.md) first. Both skills ship in the Infrared plugin.
Check the installed SDK types and the [public SDK guide](https://infrared.city/docs/sdk/). Use only features that the installed version supports.

## Requirement levels

| Level | Meaning | What you do |
|---|---|---|
| **MUST** | Each rule protects results, access, cost or host operation. Each has an ID (M1 to M27), a reason and a check. | Do it. Run the check. Put the proof in your report. |
| **SHOULD** | Recommended practice. | Use it unless you have a reason. Write the reason if you differ. |
| **MAY** | An example or a design choice. | Replace it freely. |

Unlabelled text explains the procedure. Apply the MUST rules to your integration. Adapt the examples to your host.

## MUSTs for every host (M1 to M12, M14, M16 to M20, M25 and M26)

| ID | MUST | What breaks | Check |
|---|---|---|---|
| M1 | Run the SDK only where WebAssembly is allowed (a Node backend or a worker). Never in a renderer whose CSP blocks WASM (Studio). | The SDK does not load. | No SDK import in the frontend bundle. The app prices a tiny city. |
| M2 | Choose the API endpoint on purpose. Production is the default. Set `INFRARED_BASE_URL` explicitly if you need another endpoint, guard it in code and log it at start. | You bill real jobs by mistake, or hit the wrong system. | Reject an unknown host. Check the service origin in the start log. |
| M3 | Call `initializeCore()` once in every worker, thread or process that uses the SDK. | `CoreNotReadyError`. | A fresh worker prices a tiny city. |
| M4 | Keep heavy CPU work off the host's UI thread (in Studio, the backend main thread). No CPU work over about 20 ms in a handler, route or timer. Use workers and async APIs. | One blocking call freezes the whole window. | An event-loop delay probe. Log the maximum at start and during a run. |
| M5 | Check the window, layer and inputs before pricing. Get an exact quote for the full request. Require explicit confirmation and an approved cap before a paid start. Record usage. | A refused case or a retry can incur a charge. | Refuse an unpriced, changed, unconfirmed or over-budget run. |
| M6 | Keep API keys and service credentials in the backend. Never in the frontend, a log, a screenshot, a URL or the package. Mask known secrets in every error that crosses to the frontend and check every reply. Read developer key files only from folders the host lists, never from a package. | Leaked credentials. | Search the package and bundles for key patterns and key files. Make a handler throw a test key. Verify that the frontend cannot see it. |
| M7 | Read the saved city by following its links. Never build store paths. Never parse a layer id. | Reads break when the format changes. | No path literals in code. |
| M8 | Choose a layer by its facts (analysis, kind, period). Choose a part layer only by its part name. Refuse an ambiguous match. | You draw the wrong layer. | Tests of the layer picker. |
| M9 | Use one SDK mesh frame in metres. Start at the southwest corner of the polygon bounding box. Convert once. | Results sit in the wrong place. | The inputs overlay on the model. A known building lies where it should. |
| M10 | For ground analyses, put the buildings around the site in `buildings`. | The SDK removes such context inside the detail zone: shadows stop at tile edges. | A tile-lattice overlay at the lowest-sun hour shows no straight shadow seam. |
| M11 | Estimate memory per tile and refuse a tile over budget BEFORE the price. | A WebAssembly out-of-memory kills the worker after you paid. | A test with an oversize tile. |
| M12 | Build payloads with the right time keys and check every payload against a key whitelist. | The SDK drops an unknown key without an error: the run uses a default window. | A whitelist test. |
| M14 | Terrain comes from a bare-earth DTM. Never a surface model (DSM) as bare earth. | Roofs and trees become ground. | Compare the DTM with a known level. Look for pits. |
| M16 | Move result tiles to the model's heights. | Results float or sink. | A side view: tiles touch the ground. |
| M17 | Draw a ground result where the model has ground, right way up, with the corners in the right order. | A flipped or shifted picture. | The overlay on a known building. |
| M18 | Never show data you did not get. Label estimates. For a future climate, show the source and method for the weather file. | A false result. | A missing input shows a plain reason. |
| M19 | Recompute every number a card shows by a second method. It must be plausible and it must tell places apart. | A wrong or empty headline. | The numbers table is in the report. |
| M20 | LOOK at the overlay or screenshot before you claim a result. Attach it. | Confident, wrong numbers from a misaligned input. | Pictures in the report. |
| M25 | Before pricing, check the final mapped ground and building inputs for each case. Stop if both are empty or a required layer is missing. | Fill or nearby buildings can hide a failed mapping. | Empty, fill-only and missing-layer tests make no price request. |
| M26 | Keep required linear features and separate elevated decks from terrain. | A path disappears or a ground value appears on a bridge. | Check a narrow path and a deck in plan and section after simplification. |

## Conditional MUSTs (M13 experimental services, M15 facade layers, M21 to M23 Studio, M24 report HTML, M27 agent tools)

| ID | MUST | What breaks | Check |
|---|---|---|---|
| M13 | For experimental [3D wind](references/experimental-3d-wind.md) and [flood](references/experimental-flood.md), send closed manifold meshes. Convert thin sheets to watertight cell solids. For facade pressure, keep the original building solids. Use the service origin. Supply a projected terrain grid in metres where required. | A roof can disappear. Added faces can cause false pressure peaks. | Check grid coverage and request acceptance. Inspect the solids overlay and record the cell count. |
| M15 | Facade tiles: decode meshopt in the backend and write plain GLBs (no meshopt extension left). Use the SDK's own tileset. Keep the shared layout once. | A host CSP can block WebAssembly, so the renderer's meshopt and Draco decoders fail. Copies of the layout exhaust memory. | A facade layer draws within the memory limit. |
| M21 | In iTwin Studio use public iTwin.js APIs only. Keep the Studio lint green. Do not use `@alpha` APIs: keep per-iTwin state in a store you own, keyed by iTwin and iModel. | The app is refused or breaks on update. | The lint command is green. |
| M22 | Serve tiles from a loopback server with a session token. Close it on deactivate. If a start step fails, undo what already started. | Other programs read your results. A half-started backend leaks handlers. | A test of the bind address. A failed start leaves nothing running. |
| M23 | Run the type check, the unit tests and the lint before any build or reload. | The Studio CLI writes a bundle even with type errors. | All three are green, then build. |
| M24 | Never render raw report or SDK HTML. Pass it through an allow-list sanitiser (drop script, iframe, object, embed, link, meta, `on*` attributes, `javascript:` URLs and style `url()`). | Script runs in the renderer with your access. | A sanitiser test with hostile input. |
| M27 | Give an agent only named tools. Validate requests and replies against closed schemas. Check access in the backend. Never expose a generic `call()`. | An agent can bypass checks or start paid work. | Reject unknown fields, wrong model IDs and starts without approval. |

## Two versioned contracts (SHOULD)

Keep the simulation code independent of the UI. Validate both JSON documents on input and output. Change the version when the fields change.

- **Translator output** (for example `translator-output/1`) records the iTwin, iModel, changeset, option, profile, units, origin, polygon, bounds, input counts, terrain source and element-to-piece map.
- **Results manifest** records the source revision, settings, run ID, status, usage and sources. List each layer by case, analysis, surface, time, unit, legend, statistics, file links and bounds. Give a reason for each missing layer.

## App choices (MAY)

A case is one set of run conditions. A zone is a named area for statistics. Choose the UI, names, colours, modules and tolerances for your app. Keep local values in a [site pack](references/site-data.md).

## How to use this skill

1. Read [platform-itwin](references/platform-itwin.md) and answer its decision table. Write the answers down.
2. Build in the order below. Do not build the viewer before the translator is proven.
3. After each step, do its check from [tests-and-checks](references/tests-and-checks.md).
4. Before you say "done", pass the list at the end.

| Step | Build | Read |
|---|---|---|
| A | App shell: backend, frontend, IPC, tile server | [platform-itwin](references/platform-itwin.md) |
| B | SDK worker: `initializeCore`, endpoint guard, quote support | [sdk-rules](references/sdk-rules.md) |
| C | Site data around the model | [site-data](references/site-data.md) |
| D | Translator: model to SDK inputs | [translator](references/translator.md) |
| E | Check inputs, price and run one case. Add a saved city if available | [sdk-rules](references/sdk-rules.md) |
| F | Result converter and drawing | [result-converter](references/result-converter.md), [visualisation](references/visualisation.md) |
| G | Cards, zone statistics, drawn areas and optional agent tools | [widget-queries](references/widget-queries.md), [agent tools](references/agent-tools.md) |
| H | Check the package, clean installation and 16 common traps | [tests-and-checks](references/tests-and-checks.md) |
| X | **Experimental:** 3D wind and flood services (access on request, not in the SDK) | [3D wind](references/experimental-3d-wind.md), [flood](references/experimental-flood.md) |

For a saved city with both surfaces, test the ground drape first. Decode WebP for ground tiles. Add meshopt for facade tiles.

## Keep the Studio main thread free (**MUST M4**)

Studio runs the backend on the Electron main thread. Use asynchronous model reads and yield between batches.
Replay geometry in element order. The export can return pieces in any order.
Use a `worker_threads` pool for heavy tasks (**SHOULD**). Transfer array buffers. Measure event-loop delay.

## Definition of done (every line is a MUST)

1. Type checks, the unit tests and the host lint pass.
2. Inspect the site data and translated inputs over the model. Check their position, orientation and height.
3. Inspect the tile boundaries over the result. Check for seams and shifts.
4. Every card number has a second computation, and each is plausible and meaningful. The table is in the report.
5. Attach the screenshots that you inspected. Show the panel, map and selected element.
6. Each paid run has a quote, confirmation, a cap and a usage record.
7. The package has no keys and no source data. A second model opens with a generic profile.
8. Report what works, what failed and what you did not test.
