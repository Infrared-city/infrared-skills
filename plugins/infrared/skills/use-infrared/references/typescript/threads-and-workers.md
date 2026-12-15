# Choose where TypeScript runs the SDK

**Never run planning or merging on the browser main thread or a host
UI loop.** Even an async call can freeze the window. Keep SDK handles
with the worker that created them. Pass bytes between workers.

| Where | Start with | Why |
|---|---|---|
| Browser | One Web Worker per signed-in session | The page stays free to draw. |
| Node script | One process and `await initializeCore()` | Reuse one client for the site. |
| Interactive Node host | One dedicated `worker_threads` worker | The host can respond during a run. |
| Large facade job on Node 22 or later | Try the thread pool | Check planning and merge time on your model. |

## Browser

In the worker entry file, start the SDK service.

```ts
import { serveSdkWorker } from "@infrared-city/infrared-sdk/worker";
serveSdkWorker();
```

On the page, use `createWorkerClient` from the same package entry.
Pass the worker, compiled module, plain configuration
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
effect on small ground runs. Node 20 cannot start the thread pool.

A pool failure can end the process. Look for a worker failure message
on stderr. Save accepted job IDs for recovery. Split large inputs if
the worker runs out of memory. For many runs, use a [queue](../throughput-and-limits.md).
