<p align="center">
  <a href="https://infrared.city/">
    <img src="docs/assets/header.svg" alt="Infrared Skills: agent skill and cookbook for the Infrared SDK" />
  </a>
</p>

<p align="center">
  <a href="https://infrared.city/"><b>infrared.city</b></a> &nbsp;·&nbsp;
  <a href="https://infrared.city/docs/sdk/">SDK docs</a> &nbsp;·&nbsp;
  <a href="#whats-new-in-13">What's new</a> &nbsp;·&nbsp;
  <a href="#try-it">Try it</a> &nbsp;·&nbsp;
  <a href="#install-the-plugin">Install</a> &nbsp;·&nbsp;
  <a href="#skill-map">Skill map</a> &nbsp;·&nbsp;
  <a href="#cookbook">Cookbook</a>
</p>

Use the [Infrared skill](plugins/infrared/skills/use-infrared/SKILL.md) to run climate simulations in Python or TypeScript.
Start with a site model or public data. Draw a ground map, inspect a facade or compare room temperatures.

**SDK 1.3 preview — until release**

Use TestPyPI `1.3.0rc4` for Python or npm `1.3.0-next.4` from GitHub Packages for TypeScript.
Follow the [preview install steps](plugins/infrared/skills/use-infrared/SKILL.md#preview-install) and [set your API key](plugins/infrared/skills/use-infrared/SKILL.md#install-and-key).

## What's new in 1.3

- **From 1.1 to 1.2** — Large runs start sooner. The SDK reads terrain once per run.
  An optional [cost estimate](plugins/infrared/skills/use-infrared/references/sdk-overview.md#estimates-and-limits) now skips the full job plan by default. Set `exact=True` in Python or `exact: true` in TypeScript for the plan.
- **In 1.3** — Name areas in a [saved city](plugins/infrared/skills/use-infrared/references/saved-city.md#compare-sub-areas), compare designs in each area and combine variants.
  [Import a finished wind speed map](plugins/infrared/skills/use-infrared/references/saved-city.md#import-a-finished-run) with `take_over` in Python or `takeOver` in TypeScript.
  An edit with no variant creates a new one. Set `variant` to `"live"` to change the live design.
- **TypeScript SDK** — Use [3D Tiles](plugins/infrared/skills/use-infrared/references/saved-city.md#build-your-own-viewer) to show a saved city.
  Use the [coordinate helpers](plugins/infrared/skills/use-infrared/references/inputs.md#the-sdk-projection) to convert longitude and latitude to metres in your viewer.
- **Analyses** — Try [view-out](plugins/infrared/skills/use-infrared/references/analyses/sun-and-solar.md#view-out) and [wall surface temperature](plugins/infrared/skills/use-infrared/references/analyses/heat.md#wall-surface-temperature). Both are experimental.
  Use [heat-wave mode](plugins/infrared/skills/use-infrared/references/analyses/interior.md#energy-balance) for hourly room temperatures.

**Breaking changes** — Area runs use binary data. Remove `transport="json"`.
For TypeScript facades, remove `emitCellTris` and draw with [`surfaceRenderBuffers(columns)`](plugins/infrared/skills/use-infrared/references/results.md#render-buffers).
Start a new run if the SDK rejects an old schedule. Rebuild saved cities that use an unsupported storage format from the original inputs.
Run indoor analyses again if the SDK rejects results from an older sampler.
See the [migration guide](plugins/infrared/skills/use-infrared/references/sdk-overview.md#migration) for code and data changes.

## Try it

[Install the plugin](#install-the-plugin) and give your agent this task.

> Make a sky view factor map for Karlsplatz in Vienna. Show the site plan and a map with a legend.

To run the example code yourself, open the [first notebook](cookbook/notebooks/README.md#run)
or the [map app](cookbook/apps/map-grid/README.md#run-it).

## Install the plugin

For **Claude Code** or **Cursor**, run these commands.

```text
/plugin marketplace add Infrared-city/infrared-skills
/plugin install infrared@infrared-skills
```

For **Codex CLI**, **GitHub Copilot** or **Windsurf**, clone this repo into your workspace and start with [AGENTS.md](AGENTS.md).
You can also copy [`use-infrared/`](plugins/infrared/skills/use-infrared/) into your project's `.agents/skills/` folder.

## Skill map

Start at [SKILL.md](plugins/infrared/skills/use-infrared/SKILL.md). Its [task table](plugins/infrared/skills/use-infrared/SKILL.md#what-do-you-want-to-do) links to the guides.

| Task | Where to look |
|---|---|
| Prepare a site, run a simulation and draw the result | [Inputs](plugins/infrared/skills/use-infrared/references/inputs.md) · [SDK overview](plugins/infrared/skills/use-infrared/references/sdk-overview.md) · [Results](plugins/infrared/skills/use-infrared/references/results.md) · [Saved city](plugins/infrared/skills/use-infrared/references/saved-city.md) |
| Choose an analysis | [Analysis index](plugins/infrared/skills/use-infrared/SKILL.md#simulations) with guides for wind, sun and solar, heat and interiors |
| Find code | [Python quick start](plugins/infrared/skills/use-infrared/references/python/quickstart.md) and [reference](plugins/infrared/skills/use-infrared/references/python/reference.md) · [TypeScript quick start](plugins/infrared/skills/use-infrared/references/typescript/quickstart.md) and [reference](plugins/infrared/skills/use-infrared/references/typescript/reference.md) |
| Build an app or plugin | [App architecture](plugins/infrared/skills/use-infrared/references/architecture-patterns.md) · [Host guides and snippets](plugins/infrared/skills/use-infrared/references/platforms/) |

## Cookbook

Choose a site or task. Open the example for the input data and run steps.

| | |
|---|---|
| [![Sky view factor in HafenCity, Hamburg](docs/assets/cookbook/hafencity-svf.jpg)](cookbook/notebooks/00_quickstart.ipynb) | [![Four design variants compared on thermal comfort, Vienna](docs/assets/cookbook/vienna-variants-utci.jpg)](cookbook/notebooks/01_design_variants.ipynb) |
| **00 quick start** — sky view factor on a basemap | **01 design variants** — four scenarios compared on thermal comfort |
| [![Pedestrian wind comfort in Midtown Manhattan](docs/assets/cookbook/midtown-wind-comfort.jpg)](cookbook/notebooks/03_wind_comfort.ipynb) | [![Summer sun on facades in 3D, Vienna](docs/assets/cookbook/karlsplatz-facades-3d.jpg)](cookbook/notebooks/04_solar_facades_3d.ipynb) |
| **03 wind comfort** — Lawson classes for a dense area | **04 solar facades 3D** — summer sun on every wall |
| [![Web app: result grid on a map](docs/assets/cookbook/app-map-grid.jpg)](cookbook/apps/map-grid) | [![Web app: facades in 3D with three.js](docs/assets/cookbook/app-facades-3d.jpg)](cookbook/apps/facades-3d) |
| **apps/map-grid** — draw an area, press Run, see the map | **apps/facades-3d** — facades and roofs in 3D in the browser |

[![Eight analyses on 1.5 km by 1.5 km of central Amsterdam](docs/assets/cookbook/all-analyses.jpg)](cookbook/notebooks/09_all_analyses.ipynb)

**09 multiple analyses** — eight area analyses on 1.5 km × 1.5 km of Amsterdam, sent in one call

See the [cookbook](cookbook/) for notebooks, scripts, apps and sample data.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for the page structure and checks before a pull request.

[Apache-2.0 license](LICENSE).
