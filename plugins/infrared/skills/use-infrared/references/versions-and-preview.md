# SDK versions: stable and preview

1.3 is in preview and will be published on npmjs.org and PyPI; until then the preview install below needs access from Infrared.

Read this first if you use the saved city, the new physics tiers or anything marked "preview". Checked against SDK 1.3.0-next.2 (TypeScript) and 1.3.0rc2 (Python).

## What is released and what is a preview

| | TypeScript `@infrared-city/infrared-sdk` | Python `infrared-sdk` |
|---|---|---|
| Stable (public registry) | 1.0.1 and 1.1.0 on npmjs.org. No token. | 1.0.0 on PyPI. |
| Preview (test builds) | 1.3.0-next.2, tag `next`, on GitHub Packages. It needs a token with `read:packages` and an `.npmrc` line for the `@infrared-city` scope. | 1.3.0rc2, a test release. It is not on PyPI. |
| Where the skill's snippets run | Stable pages: 1.0.1. Pages that say "preview": 1.3 builds only. | Stable pages: 1.0.0. Pages that say "preview": 1.3 builds only. |

Rules:
- Use the stable version for production work. A preview build can change before the release. Pin its exact version.
- Check the installed version before you write a call: `pip show infrared-sdk`, or `npm ls @infrared-city/infrared-sdk`. If it is 1.0.x, do not use a "preview" call.
- This skill marks a feature **(preview)** when it is only in 1.3 builds. Read the SDK `UPGRADING.md` and `CHANGELOG.md` of your build for the newest facts.

## Install a preview build

TypeScript:
```bash
# .npmrc: map the scope to GitHub Packages and give a token with read:packages
npm install @infrared-city/infrared-sdk@next
```
Python (test release; keep the normal index for the dependencies):
```bash
pip install --pre --index-url https://test.pypi.org/simple/ --extra-index-url https://pypi.org/simple/ "infrared-sdk==1.3.0rc2"
```
If your `~/.npmrc` maps `@infrared-city` to GitHub Packages by accident, a stable install fails to find a version. Check `npm config get @infrared-city:registry`: the right output for a stable install is `undefined`.

## The API endpoint

The SDK reads `INFRARED_API_KEY` and, if you set it, `INFRARED_BASE_URL`. **The default endpoint is production.** Set `INFRARED_BASE_URL` only when Infrared gave you another endpoint on purpose. Never copy an endpoint from a chat or a log without checking it. A job on production is billed.

## Upgrading from 1.0 to 1.3 (preview): what to know first

Source: `UPGRADING.md` of both SDKs, "Upgrade from 1.0 to 1.3 (read this first)". Most 1.0 code runs with no change. Your old client keeps working on the new server, except energy balance.

What can break:
- Energy balance: the monthly method is gone. Energy is an hourly room model. It needs the location and one full hourly year of weather.
- A saved schedule of 1.0 (`retryFrom` in TypeScript, `retry_from` in Python) is refused with `SCHEDULE_FROM_OLDER_SDK`. Start the run again.
- `transport: "json"` is gone. The run uses the binary route and warns `TRANSPORT_JSON_REMOVED`.
- Wind always uses the height above the ground. In Python, `terrain_alignment` has no effect on wind.
- A run or an update whose price is over `maxTokens` throws a `RangeError` (TypeScript) before any job.
- Python: a wind speed of 0 or above 30 m/s, or a direction outside 0 to 360, is refused before any job.
- Saved cities of the 1.1 test builds are not read. Build them again. The old 3D Tiles export is removed: use `client.project()`.

What changes in the values:

| Analysis | Change |
|---|---|
| UTCI, thermal comfort statistics, wall surface temperature | Default physics is `advanced`. Roof and ground materials now change the result. |
| Wind speed | About 5 % lower on average (one test scene). Wind fields are computed first and blended, so tile borders do not show. |
| Pedestrian wind comfort | Uses the blended wind fields. Class mean about 6 % lower in the same scene. |
| Energy balance | Hourly. Not comparable with the monthly 1.0 results. |
| Sun, solar, sky view, daylight | Far buildings now shade each tile. Values change only where far buildings are. |

What changes in the bill:
- Pedestrian wind comfort costs 5 times the 1.0 price (test scene: 40 to 200 tokens). Check your budget.
- Job keys change once: the first run of a city that you ran on 1.0 is paid again.
- `previewArea` (`preview_area`) gives a FAST price by default. Use `exact` (`exact=True`) for the exact count.

Read the cache rules in [saved-city](saved-city.md), "Price, cache and repeats".

## Feature map

| Feature | Stable 1.0 | Preview 1.3 |
|---|---|---|
| Area runs, all analyses of [the router](../SKILL.md) | yes | yes |
| Saved city `client.project(target)`: `update`, `price`, `variants`, `promote`, `deleteVariant`, `prune`, reads, GeoTIFF export | no | yes ([saved-city](saved-city.md)) |
| Sub-areas: `addArea`, `areas`, `compare`, `areaStats`, `combine` | no | yes, in `1.3.0-next.2` and `1.3.0rc2` only |
| `physics`: `standard`, `advanced`, `advanced-wind` | `advanced` and `standard` | adds `advanced-wind`; default `advanced` |
| UTCI class-hour share layers (`utci-output: "histogram"`) | no | yes ([07](analyses/07-thermal-comfort-utci.md)) |
| Terrain fields on thermal requests (`ground_geometry`, `terrain_alignment` in the base request) | set on the built request | in the base request |
| Cloud storage `client.storage` (share links, report pages) | no | yes ([sharing-and-report-pages](sharing-and-report-pages.md)) |

Do not mix: a notebook or script that works on 1.0 stays valid. Add 1.3 calls only where you control the installed version.
