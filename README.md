<p align="center">
  <a href="https://infrared.city/">
    <img src="docs/assets/header.svg" alt="Infrared Skills: agent skill and cookbook for the Infrared SDK" />
  </a>
</p>

<p align="center">
  <a href="https://infrared.city/"><b>infrared.city</b></a> &nbsp;·&nbsp;
  <a href="https://infrared.city/docs/sdk/">SDK docs</a> &nbsp;·&nbsp;
  <a href="#try-it-in-five-minutes">Try it</a> &nbsp;·&nbsp;
  <a href="#install-the-plugin">Install</a> &nbsp;·&nbsp;
  <a href="#the-saved-city">Saved city</a> &nbsp;·&nbsp;
  <a href="#what-do-you-want-to-build">Router</a> &nbsp;·&nbsp;
  <a href="#cookbook">Cookbook</a>
</p>

<p align="center">
  <img alt="plugin 1.1.0" src="https://img.shields.io/badge/plugin-1.1.0-0b7285" />
  <a href="https://pypi.org/project/infrared-sdk/"><img alt="PyPI infrared-sdk" src="https://img.shields.io/pypi/v/infrared-sdk?label=infrared-sdk" /></a>
  <a href="https://www.npmjs.com/package/@infrared-city/infrared-sdk"><img alt="npm @infrared-city/infrared-sdk" src="https://img.shields.io/npm/v/@infrared-city/infrared-sdk?label=%40infrared-city%2Finfrared-sdk" /></a>
</p>

---

## What this is

Infrared shows how wind, sun, heat and daylight act on a city. You give an area and its buildings. You get the results on a map.

This repo helps you build with the [Infrared SDK](https://infrared.city/docs/sdk/) (Python and TypeScript):

1. An **agent skill** (`use-infrared`). It teaches your coding agent the SDK, for scripts, web apps and Grasshopper.
2. A **cookbook**. Notebooks, scripts and small apps. Each one answers one question about a real site.

## The saved city

**The saved city is a smart way to keep your city: its inputs, its results and every version, in your storage or in ours.**

- **Where:** your own storage (a folder, or your own S3-type bucket), or your Infrared storage in our cloud.
- **What you do with it:** manage large sites, edit sub-areas, make design variants. You pay only for what changed. Compare the variants, then promote the best one.
- **Share:** your own 3D viewer (CesiumJS, deck.gl), a hosted report page from a template that you can redesign, or your own web app. Reading costs nothing.
- **AI agent first:** the SDK and this skill ([`AGENTS.md`](AGENTS.md)) are made so that an AI agent drives the whole flow: build, edit, compare, share.

<p align="center">
  <img src="docs/assets/saved-city.svg" alt="One city in storage, with its base and the variants of a site. The platform, a web app, CAD tools, an AI assistant and a headless agent read and write it." width="720" />
</p>

```python
project = client.project("out/vienna")            # a folder, or your storage
project.update(payloads=[svf], city=polygon, buildings=buildings, trees=trees)
park = [{"op": "add", "layer": "trees", "points": [[16.3705, 48.2098]], "height_m": 10}]
project.update(variant="park", base="live", edits=park)   # only the changed area runs
project.promote("park")                           # "park" becomes live
```

Read more in the [SDK docs](https://infrared.city/docs/sdk/): "The saved city".

## What is new in SDK 1.3

| New | What it gives you |
|---|---|
| **The saved city** | Keep a large site in your storage or ours, edit sub-areas, make design variants, pay only for what changed, share them in your own views |
| **A viewer and report pages** | The city as 3D Tiles for CesiumJS or deck.gl, and a hosted page for a client or a council |
| **Building models** | Energy balance (validated against EnergyPlus) with heat wave and design loads; daylight factor in rooms (Beta) |
| **View-out** (Beta) | What each facade sees: water, parks, landmarks |
| **Speed** | An edit runs only the changed area. The first jobs go out while the rest of the city is still planned |

The skill (plugin 1.1) uses SDK 1.3. The cookbook still pins SDK 1.0.0.

## Try it in five minutes

You need an API key from <https://infrared.city>. Set it once: `export INFRARED_API_KEY=...`

**Ask your coding agent.** Install the plugin (next section). Then ask, for example:

- "Make a map of the sky view factor around Karlsplatz, Vienna."
- "Save this district as a project. Add 40 trees as the variant park and compare it with live."
- "Build me a small web app: I draw an area, press Run, and see thermal comfort on a map."

**Run a notebook.**

```bash
git clone https://github.com/Infrared-city/infrared-skills && cd infrared-skills/cookbook/notebooks
pip install -r requirements.txt
jupyter lab 00_quickstart.ipynb
```

**Run a web app.**

```bash
cd infrared-skills/cookbook/apps/map-grid   # from the folder where you cloned the repo
npm install && npm run dev
```

Each run shows its cost first (a free preview). One small area is about 10 tokens.

## Install the plugin

**Claude Code** and **Cursor**:

```text
/plugin marketplace add Infrared-city/infrared-skills
/plugin install infrared@infrared-skills
```

**Codex CLI, GitHub Copilot, Windsurf**: these read [`AGENTS.md`](AGENTS.md). Clone this repo into your workspace. Or copy `plugins/infrared/skills/use-infrared/` into your project's `.agents/skills/` folder.

Get an API key at <https://infrared.city>. Set it as `INFRARED_API_KEY`. Never put it in code.

## What do you want to build?

| Goal | SDK | Go to |
|---|---|---|
| Grasshopper or Rhino component | Python in Rhino 8 | [grasshopper](plugins/infrared/skills/use-infrared/references/recipes/grasshopper.md), [geometry and drawing](plugins/infrared/skills/use-infrared/references/recipes/grasshopper-geometry-and-drawing.md), [pitfalls](plugins/infrared/skills/use-infrared/references/recipes/grasshopper-pitfalls.md) |
| Analysis, study or notebook for yourself | Python | [python/quickstart](plugins/infrared/skills/use-infrared/references/python/quickstart.md), [00_quickstart](cookbook/notebooks/00_quickstart.ipynb) |
| Web app for yourself (browser, map, 3D facades) | TypeScript in the browser | [typescript/quickstart](plugins/infrared/skills/use-infrared/references/typescript/quickstart.md), [map-grid](plugins/infrared/skills/use-infrared/references/typescript/map-grid.md), [facades-3d](plugins/infrared/skills/use-infrared/references/typescript/facades-3d.md), [apps/map-grid](cookbook/apps/map-grid), [apps/facades-3d](cookbook/apps/facades-3d) |
| Web app for many users (sign-in, secret key) | TypeScript front end + Cloudflare Worker proxy | [cloudflare-proxy](plugins/infrared/skills/use-infrared/references/typescript/cloudflare-proxy.md), [apps/cloudflare-proxy](cookbook/apps/cloudflare-proxy), [persistence-and-users](plugins/infrared/skills/use-infrared/references/recipes/persistence-and-users.md) |
| High-throughput backend (many sites, queue, cache) | Python service | [python-fastapi-app](plugins/infrared/skills/use-infrared/references/recipes/python-fastapi-app.md), [apps/python-fastapi](cookbook/apps/python-fastapi) |
| SketchUp or other CAD plugin | Ruby or Python, same API | [sketchup-plugin](plugins/infrared/skills/use-infrared/references/recipes/sketchup-plugin.md) |
| Upload your own data to the platform (no code) | none | [platform-byo-upload](plugins/infrared/skills/use-infrared/references/platform-byo-upload.md) |

## Cookbook

Each notebook uses your own model first. Public data is the fallback.

| | |
|---|---|
| [![Sky view factor in HafenCity, Hamburg](docs/assets/cookbook/hafencity-svf.jpg)](cookbook/notebooks/00_quickstart.ipynb) | [![Four design variants compared on thermal comfort, Vienna](docs/assets/cookbook/vienna-variants-utci.jpg)](cookbook/notebooks/01_design_variants.ipynb) |
| **00 quickstart**: sky view factor on a basemap | **01 design variants**: four scenarios compared on thermal comfort |
| [![Pedestrian wind comfort in Midtown Manhattan](docs/assets/cookbook/midtown-wind-comfort.jpg)](cookbook/notebooks/03_wind_comfort.ipynb) | [![Summer sun on facades in 3D, Vienna](docs/assets/cookbook/karlsplatz-facades-3d.jpg)](cookbook/notebooks/04_solar_facades_3d.ipynb) |
| **03 wind comfort**: Lawson classes for a dense area | **04 solar facades 3D**: summer sun on every wall |
| [![Web app: result grid on a map](docs/assets/cookbook/app-map-grid.jpg)](cookbook/apps/map-grid) | [![Web app: facades in 3D with three.js](docs/assets/cookbook/app-facades-3d.jpg)](cookbook/apps/facades-3d) |
| **apps/map-grid**: draw an area, press Run, see the map | **apps/facades-3d**: facades and roofs in 3D in the browser |

[![Eight analyses on 1.5 km by 1.5 km of central Amsterdam](docs/assets/cookbook/all-analyses.jpg)](cookbook/notebooks/09_all_analyses.ipynb)

**09 all analyses**: eight area analyses on 1.5 km × 1.5 km of Amsterdam, sent in one call

- [`cookbook/notebooks/`](cookbook/notebooks/): ten case studies, 00 to 09.
- [`cookbook/scripts/`](cookbook/scripts/): three short Python scripts.
- [`cookbook/apps/`](cookbook/apps/): runnable web apps and a Python backend.
- [`cookbook/sample-data/`](cookbook/sample-data/): GeoJSON models for the examples.

See [`cookbook/README.md`](cookbook/README.md) for how to run them.

## Docs for agents

- Guide: <https://infrared.city/docs/sdk/>
- The whole guide as one Markdown file: <https://infrared.city/docs/sdk/sdk.md>
- Page index: <https://infrared.city/docs/sdk/llms.txt>
- Each page also exists as Markdown: add `index.md` to its URL.

## Compatibility

Energy balance from SDK 1.0 or 1.1 gets HTTP 422: upgrade to 1.3. Using SDK 0.5.x? Use branch [`sdk-0.5.x`](https://github.com/Infrared-city/infrared-skills/tree/sdk-0.5.x).

| Plugin | Python SDK | TypeScript SDK | Branch |
|---|---|---|---|
| 1.1.x | `infrared-sdk` 1.3.x | `@infrared-city/infrared-sdk` 1.3.x | `main` |
| 1.0.x | `infrared-sdk` 1.0.x | `@infrared-city/infrared-sdk` 1.0.1+ | `main` |
| 0.3.x | `infrared-sdk` 0.5.x | none | `sdk-0.5.x` (tag `sdk-0.5.x-final`, frozen) |

## License

Apache-2.0. See [`LICENSE`](LICENSE).
