# Platform: the iTwin host and the product shape

Levels: **MUST** (with an ID from `SKILL.md`), **SHOULD**, **MAY**. A line with no label is explanation.
Facts about Bentley iTwin Studio were checked on one Studio version (name yours when you check). Check them again on yours: Bentley's own documentation wins.

## 1. Decisions to write down before you code

| # | Question | Default answer | Level |
|---|---|---|---|
| 1 | Where does the SDK run? | In a Node backend or worker. It is WebAssembly only. | **MUST M1** |
| 2 | May the SDK run in the frontend? | Not if the host's CSP blocks WebAssembly. Studio's renderer does (see section 3). | **MUST M1** |
| 3 | A plugin, a web viewer or a service? | One plugin with a frontend and a backend. A hosted viewer that is not an iTwin viewport needs a grid (`AreaResult` values and bounds), not tiles. | **SHOULD** |
| 4 | Where does the geometry come from? | The open model, read live in the backend (ECSQL and the geometry export). An offline export also works. | **SHOULD** |
| 5 | Where do results live? | In the Infrared saved city, one project per model and profile. | **SHOULD**; the key format is **MAY** |
| 6 | Who owns design versions? | The iTwin: a changeset or a named version. SDK variants are storage. | **MAY** (a product choice) |
| 7 | Which endpoint? | Production is the default. Set `INFRARED_BASE_URL` on purpose if you need another one. | **MUST M2** |
| 8 | Where do keys live? | In the backend only. Use the host's secure store if it has one. Else keep keys in memory for the session and say so in the UI. | **MUST M6** |
| 9 | Which iTwin.js APIs? | Public ones only. Keep the host lint green. | **MUST M21** (Studio) |
| 10 | Who runs heavy work? | A worker pool and the SDK worker. Never the UI thread. | **MUST M4** |

Read the installed host documentation before design. Check for `@public` in the installed iTwin.js declarations.
For Studio, prefer one plugin with an in-process backend. Read the active briefcase on demand. Keep the existing viewport.
For an iTwin.js web app, use its authorised model backend. Replace Studio IPC with typed service requests.
Serve results through an authenticated route. Use the same model, user and revision checks in both hosts.
A saved city requires SDK support (preview). Otherwise keep the area result and its metadata in your own storage.

### One backend session (**SHOULD**)

Use one configuration for service addresses, storage, worker bundles and decoder assets. Give concurrent writers separate data folders.
Use one credential provider. Renew clients after a key change. Verify worker readiness before you enable a run.
On a model change, stop reads and discard old results from the view. Keep saved results tied to their source revision.
If a restore fails, leave autosave off until recovery. Never overwrite the previous state with an empty one.

## 2. The shape of an iTwin Studio plugin  (**MAY**: an example of one working shape)

- One plugin has a backend entry (`activateBackend` and `deactivateBackend`; Node, on the Electron main side, no browser CSP) and a frontend entry (`activateFrontend` and `deactivateFrontend`).
- Studio starts the backend first and the frontend second. It stops the frontend first. Sign-out deactivates both. Sign-in activates them again in the same process: iTwin.js does not restart.
  So release EVERY handler, timer, listener, server and cache in the deactivate hooks. A guard such as "frontstage already added" avoids a second registration.
- In `activateBackend`, call the host's "finalize frontend init data" function FIRST. The frontend waits for it and times out otherwise.
- Studio provides iTwin.js (frontend and backend), AppUI, iTwinUI and React. Do not bundle a private copy. The Studio API packages exist only inside Studio; tests use fakes.
- `worker_threads` work in the plugin backend. `child_process.fork` of the Electron binary did not (it failed with a helper-app error in the version we tested). Use workers.
- Electron's `safeStorage` was not available to the plugin backend in the version we tested. Our keys were session-only there. Check on your version. (**SHOULD**: use a secure store when you have one.)

## 3. Content security policy and WebAssembly  (**MUST M1**)

- In the Studio version we tested, the renderer CSP had no `wasm-unsafe-eval`, so `WebAssembly.instantiate` failed. `connect-src *` allowed any host. The full policy is not documented, so TEST it.
- The Studio build lint (`studio-apps-cli apps lint`) reports `iframe`, `object`, runtime `script`, inline `style`, direct DOM access, data URLs and `@internal`, `@alpha` and `@beta` iTwin.js APIs.
- Therefore: the SDK kernel, the meshopt decoder, the WebP decoder and value colouring run in the BACKEND. The frontend gets plain GLB files and PNG images over loopback HTTP.
- Check: build the frontend and search it for the SDK package name and for `.wasm` files.

## 4. Frontend and backend talk over IPC  (**SHOULD**; the method names are **MAY**)

- Name channels with the host's `appChannel(name)` helper (an app-unique prefix).
- Backend: `IpcHost.handle(channel, handler)`. Frontend: `IpcApp.invoke(channel, ...args)`. Backend to frontend: `IpcHost.send` and `IpcApp.addListener`. `handle` and `addListener` return a remove function: call it in deactivate.
- Arguments and results are structured clone: primitives, plain objects, `ArrayBuffer`, `Uint8Array`. No class instances. Do not plan on RPC interfaces (deprecated).
- Return a typed result `{ ok } | { error: { code, message } }`. Give each failure a code and a plain message. The frontend shows the message.
- Never send a key over IPC. Send only "present" and where it comes from.
- Define one typed method map for arguments and replies. Use one handler per allowed command. Drop the Electron event before validation.
- Keep tile access separate. The local session URL is for the viewport only. Never save it or send it to an agent. See [agent tools](agent-tools.md).

## 5. What the backend gets from the host

- `getActiveBriefcase()` returns the open iModel in the backend (`BriefcaseDb`). Use it for ECSQL and the geometry export. It needs `ecefLocation` and `projectExtents`: refuse a model that has none, with a plain message. (**SHOULD**)
- Settings APIs that were `@alpha` are refused by the lint. Do not rely on them.
- The host gives no data folder to a plugin in the version we tested (log folders and the install folder only). Use the OS application-data folder for your own files, per user, and say that it is not owned by the iTwin.
- Frontend: a sign-out hook can block the close. Use it to guard a paid run that is in flight.
- Calling the Infrared API with the user's identity is not solved by the host API. Use an API key held in the backend (**MUST M6**), or ask your Infrared contact about a token exchange.

## 6. Drawing in the viewport  (public APIs; **SHOULD**)

- Results as tiles: `style.attachRealityModel({ tilesetUrl, name })` on the display style. The URL points to your loopback server.
- Hide a reality model without removing it: set `appearanceOverrides` to transparency 1 (`FeatureAppearance.fromJSON({ transparency: 1, nonLocatable: true })`). The `invisible` flag of a context reality model is `@beta`.
- Hide model elements that lie under result tiles with a feature-override provider (`FeatureOverrideProvider`, `FeatureSymbology.Overrides`). Keep trees visible.
- Ground results: draw a textured mesh decoration draped on the terrain (a `Decorator` that builds a graphic with `createGraphic` and a texture). A map overlay layer (tile URL) draws over the whole model and cannot be hidden by it.
- 3D annotations: `Marker` and `MarkerSet` place anchors at 3D points and cluster them. Draw the text as HTML over the viewport if you need rich chips.
- Lines and arrows: a `Decorator` with a `GraphicBuilder` (`addLineString`, `setSymbology`). Build the static part once and keep it in a graphic owner.
- The glTF sampler is ignored by the renderer (it filters linearly). See [result-converter](result-converter.md) for crisp cells.

## 6b. A minimal backend entry (example with app functions)

```ts
import { IpcHost } from "@itwin/core-backend";
import { StudioHost } from "@itwin/studio-apps-backend-api";

const removers: (() => void)[] = [];
export async function activateBackend() {
  StudioHost.finalizeFrontendInitData({ ipc: 1 });
  try {
    const server = await startLoopbackServer();
    removers.push(IpcHost.handle(StudioHost.appChannel("server"), async () => ({ base: server.base })));
    removers.push(IpcHost.handle(StudioHost.appChannel("ask"), async (_event, input: unknown) => {
      try {
        const query = parseQuestion(input);
        return { ok: parseAnswer(await askInActiveModel(query)) };
      } catch {
        return { error: { code: "query_failed", message: "Cannot read this result." } };
      }
    }));
  } catch {
    await deactivateBackend();
    throw new Error("Cannot start the result service.");
  }
}
export async function deactivateBackend() {
  try {
    await Promise.allSettled(removers.splice(0).map(async (remove) => remove()));
  } finally {
    await stopLoopbackServer();
  }
}
```
Supply the server lifecycle, schema parsers and model access checks in your backend.
Make cleanup safe to repeat. Release workers, timers, handlers and session credentials even if one step fails.
Check imports against your installed Studio version.

## 7. Pattern: where each job runs

| Job | Where | Why |
|---|---|---|
| Read the model (ECSQL, geometry export) | Backend, in batches with a yield | Public API; keeps main free (**M4**). |
| Simplify meshes, post-processing, statistics | Worker pool | CPU work (**M4**). |
| The SDK kernel | SDK worker (`initializeCore` there) | WebAssembly (**M1**, **M3**). |
| Decode meshopt and WebP, colour values | Backend or worker | The renderer has no WASM (**M1**, **M15**). |
| Tile server | Backend, loopback | The renderer fetches plain files (**M22**). |
| Draw | Frontend | Public iTwin.js APIs (**M21**). |
