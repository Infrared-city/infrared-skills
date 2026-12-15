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
  <a href="#what-do-you-want-to-build">Router</a> &nbsp;·&nbsp;
  <a href="#cookbook">Cookbook</a>
</p>

<p align="center">
  <a href="https://pypi.org/project/infrared-sdk/"><img alt="PyPI infrared-sdk" src="https://img.shields.io/pypi/v/infrared-sdk?label=infrared-sdk" /></a>
  <a href="https://www.npmjs.com/package/@infrared-city/infrared-sdk"><img alt="npm @infrared-city/infrared-sdk" src="https://img.shields.io/npm/v/@infrared-city/infrared-sdk?label=%40infrared-city%2Finfrared-sdk" /></a>
</p>

---

## What this is

Use the [Infrared skill](plugins/infrared/skills/use-infrared/SKILL.md) to choose
a climate analysis, prepare a site or plan an app. The [cookbook](cookbook/)
has Python notebooks, scripts and web apps. Follow the [installation guide](plugins/infrared/skills/use-infrared/references/install.md)
for this branch. See [migration](plugins/infrared/skills/use-infrared/references/migrating.md)
if you have an older SDK.

## Try it in five minutes

[Install the plugin](#install-the-plugin). Ask your coding agent to make
a sky view map for Karlsplatz in Vienna. Ask for the site plan and the
free estimate first.

To run an example, start with the [first notebook](cookbook/notebooks/README.md#run)
or the [map app](cookbook/apps/map-grid/README.md#run-it).

## Install the plugin

**Claude Code** and **Cursor**:

```text
/plugin marketplace add Infrared-city/infrared-skills
/plugin install infrared@infrared-skills
```

**Codex CLI, GitHub Copilot, Windsurf**: these read [`AGENTS.md`](AGENTS.md). Clone this repo into your workspace. Or copy `plugins/infrared/skills/use-infrared/` into your project's `.agents/skills/` folder.

## What do you want to build?

Start with the [task table](plugins/infrared/skills/use-infrared/SKILL.md#what-do-you-want-to-do).
It links to the analysis guides, host applications, recipes and examples.

## Cookbook

Choose a site or task. Open the example for the input data and run steps.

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
- [`cookbook/scripts/`](cookbook/scripts/): Python scripts and a LiDAR converter.
- [`cookbook/apps/`](cookbook/apps/): runnable web apps and a Python backend.
- [`cookbook/sample-data/`](cookbook/sample-data/): GeoJSON models for the examples.

See [`cookbook/README.md`](cookbook/README.md) for how to run them.

## Layout

```
infrared-skills/
├── plugins/infrared/skills/use-infrared/   # the SDK skill (SKILL.md + references/)
├── cookbook/                               # notebooks, scripts, apps, sample data
├── AGENTS.md                               # for Codex, Copilot, Windsurf
└── docs/assets/                            # README artwork
```

## License

Apache-2.0. See [`LICENSE`](LICENSE).

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md): how the skill is built, how to add a platform page, snippet, recipe or analysis, and the checks before a pull request.
