# Agent tools for an iTwin app

## Limit access (**MUST M27**, **M6**)

Register a small allowlist of tools in the authorised host. Use the same backend session, result index and checks as the panel.
These are app tools. The public SDK does not supply these names.

| Tool (example) | Input | Result |
|---|---|---|
| `inspect_site` | Empty object | Model revision, mapped counts, zone IDs, supported analyses and missing inputs |
| `ask` | Analysis, target, case and optional time window | A reading, a reason or a quote. Never starts a job. |
| `quote_run` | Case ID and design option ID | Validated quote ID, scope and status of each case |
| `start_run` | Quote ID and cap | Run ID or the reason the backend refused to start |
| `run_status` | Run ID | Progress, warnings, layer IDs or failure reason |

- Publish only the tools the user can use. Omit `start_run` for read-only access. Never expose a generic `call()`, arbitrary SDK methods, SQL, file paths or URLs.
- Check requests and replies at runtime. Use a closed schema per tool. Reject extra fields at every level. Limit string lengths, list sizes, coordinates and dates. Reject non-finite numbers.
- Derive the user and active model from the session. Check every ID against that user's model, revision and permissions. Do this on each call.
- Return only the declared fields. Exclude credentials, local server addresses, raw errors and stack traces.
- Remove registrations on model change, sign-out, failed activation and shutdown. Refuse late replies from the previous session.

## Answer a question (**SHOULD**)

For example, the user asks which courtyard needs shade in the afternoon.
The app can use this `ask()` request for one courtyard. The case specifies the local study date and weather source.

```json
{
  "analysis": "thermal-comfort-index",
  "caseId": "summer-afternoon",
  "area": { "zone": "court-west" },
  "window": { "hours": [12, 18] }
}
```

1. Resolve the analysis from a registry. Require exactly one target, such as a zone, a point or an element ID. Check that the analysis can sample that surface.
2. In this example the end hour is exclusive. Convert it once to the [SDK window](sdk-rules.md). Check the case, weather, site, option and profile.
3. Find the matching completed run and select one layer by its facts (**M8**). Use the same [numerical query](widget-queries.md) as the card.
4. Return the target, statistic, value, unit, case, local period, source, model revision, run ID and layer ID. For this question, show the zone p90 of UTCI. Include a group label for a shared piece.
5. For a missing cell, return the reason without a number. For an outdated run, identify the changed input. If no run matches, return a reason or offer a quote after all input checks. Never substitute another window, surface or option.

### Example answer format (**MAY**)

Use this template only when the query returns a reading.

> In the west courtyard, the p90 UTCI was {value} °C for {date}, from noon to 18:00 local time, excluding 18:00.
> The result uses {weather source} and {design option}. See {case ID}, {revision}, {run ID} and {layer ID}.

For a comparison, repeat the query for each courtyard with the same case.
Check the overlays before you rank the results. Report a tie if the values do not support a ranking.
If the ground mask is empty in the zone, say "The west courtyard has no mapped ground cells. Check the path and courtyard rules."

## Protect paid work (**MUST M5**, **M25**, **M27**)

Only `start_run` can start paid work through these tools. Bind the quote to the exact inputs, settings, user and revision.
Check the user's explicit confirmation in the backend. An agent cannot grant approval or increase the authorised cap.
Reject stale quotes and caps below the required limit or above the approved limit. Check each case and the total.
Reserve the run ID once before submission. A repeated request returns the existing status.
After a lost reply, check that run. Never start a second job to find the first one.
Keep experimental 3D wind and flood behind separate per-case approval in the host.
