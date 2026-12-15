# Choose where TypeScript runs the SDK

The cloud runs the simulation. Your device plans the tiles, prepares
geometry and merges results. **Never run planning or merging on the
browser main thread or a host UI loop.** Even an async call can freeze
the window. **SDK handles never cross a thread boundary.** They refer to
memory in the worker that made them. Send bytes instead.

| Where | Start with | Why |
|---|---|---|
| Browser | One Web Worker per signed-in session | The page stays free to draw. |
| Node script | One process and `await initializeCore()` | One core can reuse the site and uploads. |
| Interactive Node host | One dedicated `worker_threads` worker | CPU work leaves the host event loop free. |
| Large facade job on Node 22 or later | Try the threaded core | Planning and merging can use several cores. |

## Browser

In the worker entry file, start the SDK service.

```ts
import { serveSdkWorker } from "@infrared-city/infrared-sdk/worker";
serveSdkWorker();
```

On the page, use `createWorkerClient` from the same package entry.
Pass the worker, compiled WebAssembly module, plain configuration
and a `getToken` callback. The callback runs on the page.
Keep the Infrared key behind a [proxy](cloudflare-proxy.md).

For a split run, call `runArea` in the worker. Use a plain page client
to check status. When the jobs finish, call `mergeAreaJobs` in the worker.
A transferred result buffer belongs to the receiver. Reading it again
on the sender can fail.

The browser and worker entries refuse `threads` above one. Changing
cross-origin isolation headers cannot enable this option.

## Node

Choose the thread count before the first SDK call. For a large facade
job on Node 22 or later, try this in a fresh process.

```ts
import { initializeCore } from "@infrared-city/infrared-sdk";
await initializeCore({ threads: 4 });
```

Measure planning and merge time on your site. Extra threads have little
effect on small ground runs or time in the cloud. Node 20 cannot start
the threaded pool.

A pool failure can end the process. Look for
`infrared_core_worker_failed` on stderr. Save accepted job IDs for
recovery. Split large inputs if memory approaches the WASM limit.
The serial core reports an error instead of ending the process.

Each additional process or independent worker has its own core and
upload cache. A pool of clients can repeat uploads and increase
[status traffic](../throughput-and-limits.md). Queue jobs in one place
first. Pass bytes between workers and keep SDK handles with their owner.
