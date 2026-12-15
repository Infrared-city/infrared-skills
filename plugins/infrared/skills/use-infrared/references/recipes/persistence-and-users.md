# Give users access to stored runs

Use a verified session to identify the user. Check access before you
start a run or return a result. A run ID alone gives no proof of access.

## Choose where to run the SDK

| Where | Example | What to keep |
|---|---|---|
| Browser | [Server proxy](../typescript/cloudflare-proxy.md) | Keep the key and access checks on the server. Clear stored geometry URLs at sign-out. |
| Server | [FastAPI service](python-fastapi-app.md) | Save the run status and result location in a shared database. |

## Store a run

1. Read the user ID from the session. Check the user's quota against
   the [preview](../throughput-and-limits.md#check-the-price).
2. Make an input hash. Reserve the pair `(user_id, input_hash)` in a
   transaction. A unique constraint prevents two clicks from starting
   two runs. If the row exists, return its status.
3. Save the [schedule](../async-and-jobs.md#run-ids-and-resume) so another
   worker can continue after a restart. Check an incomplete run before
   you start it again.
4. Save the merged result in private storage. Save its location with
   the run. Mark the run complete only after the write succeeds.
5. Check ownership before you issue a short-lived download link.
   Keep the link out of logs. Anyone with the link can read the file.

## The cache key

Include the SDK version, analysis settings, weather, site, all geometry
and layers. Include a revision or snapshot ID for public data that can
change. Use a stable JSON representation. For an input that already
contains only JSON values, use this example.

```python
import hashlib
import json

def input_hash(inputs: dict) -> str:
    data = json.dumps(inputs, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(data.encode("utf-8")).hexdigest()
```

For a [saved city](../saved-city.md), include the project, variant and
revision. A variant name alone can refer to an edited design.

## Check access and recovery

- Submit the same inputs twice. Check that the app returns one run ID.
- Use another account. Check that it cannot read the first user's result.
- Restart a worker. Check that it finds the saved schedule and can
  open a completed result without another simulation.
