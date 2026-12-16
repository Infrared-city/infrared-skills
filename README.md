# [Infrared](https://infrared.city/) · Climate simulation for cities and buildings

With this [agent skill](plugins/infrared/skills/use-infrared/SKILL.md) and [cookbook](cookbook/), you or your AI agent can use the [Infrared SDK](https://infrared.city/docs/sdk/) in Python or TypeScript to simulate heat stress, wind, sun, daylight, solar radiation, energy use and the view out of a window.

[Saved city](#save-a-city-once-and-keep-working-on-it) · [Try it](#try-it-in-five-minutes) · [Install the plugin](#install-the-plugin) · [Skill map](#skill-map) · [Cookbook](#cookbook) · [Coming from 1.1?](#coming-from-11)

[![Eight maps of the same 1.5 km × 1.5 km area around the canals of Amsterdam](docs/assets/amsterdam-8-analyses.webp)](cookbook/notebooks/09_all_analyses.ipynb)

<a href="cookbook/notebooks/10_view_out.ipynb"><img align="right" width="38%" src="docs/assets/freiburg-view-out.png" alt="A 3D model in Freiburg with windows coloured by the share of sky in the view" /></a>

**[Amsterdam](cookbook/notebooks/09_all_analyses.ipynb) · A district**<br>
Where can people sit out of the wind? Which streets get the most sun?
One call gives you all eight maps for the same 1.5 km square.

**[Freiburg](cookbook/notebooks/10_view_out.ipynb) · A single building**<br>
How much sky can you see from each window?
The yellow windows have the most open view of the sky.

<br clear="right" />

## Save a city once and keep working on it

With SDK 1.3, you can save your site, settings and results online as one **[saved city](plugins/infrared/skills/use-infrared/references/saved-city.md)**.
Choose Infrared storage when you build the project. Online storage and reports need preview access.

Would a row of trees make a square more comfortable on a hot day?
Save a thermal comfort map in Python. Open the same project in your TypeScript app and add the trees as a new design, called a *variant*.

**You can switch tools without uploading the site again.** The SDK reuses results where the inputs stay the same.
Compare the two maps to see where the trees make a difference.

![Python, TypeScript and an AI agent can edit one saved city. A viewer and a report page read the results.](docs/assets/saved-city.svg)

With the Infrared MCP server preview (0.1.0rc2), your AI agent can [open and edit a named area](plugins/infrared/skills/use-infrared/references/saved-city.md#compare-sub-areas), compare variants and create a report.
You can also use the Python SDK in [Rhino](plugins/infrared/skills/use-infrared/references/platforms/rhino.md) or [Grasshopper](plugins/infrared/skills/use-infrared/references/platforms/grasshopper.md).

Show the results in [your own 3D viewer](plugins/infrared/skills/use-infrared/references/saved-city.md#build-your-own-viewer) or [Bentley iTwin](plugins/infrared/skills/use-infrared/references/platforms/itwin.md#draw-results).
Share a [report page](plugins/infrared/skills/use-infrared/references/saved-city.md#create-a-report-page) or a [read-only link](plugins/infrared/skills/use-infrared/references/saved-city.md#give-read-access).
Opening the map starts no new simulation.

## Try it in five minutes

How much sky can you see from the streets of Vienna? The [first script](cookbook/scripts/quickstart.py) uses public buildings.
Start with Python 3.11 or later and an Infrared account.

**1. Install the SDK.** Open Bash or Zsh in your copy of this repository. Run these commands in your Python environment.

```bash
python -m pip install --pre \
  -i https://test.pypi.org/simple/ \
  --extra-index-url \
  https://pypi.org/simple/ \
  "infrared-sdk[geodata]==1.3.0rc4"
python -m pip install matplotlib
```

**2. Get an [API key](https://platform.infrared.city/dashboard?tab=subscription).** [Set the key](plugins/infrared/skills/use-infrared/SKILL.md#install-and-key) in the same terminal.
Run the commands below. Then paste the key and press Enter. The key stays hidden.

```bash
export INFRARED_API_KEY
read -rs INFRARED_API_KEY
```

**3. Run the example.** Type `y` at the prompt to start one simulation. This uses tokens.

```bash
python cookbook/scripts/quickstart.py
```

Open **`quickstart_svf.png`** in the repository folder. The sky view factor tells you how much sky is visible at each point. Yellow means open sky. Purple means little sky. Grey marks buildings.

To write your own code, follow the [Python quick start](plugins/infrared/skills/use-infrared/references/python/quickstart.md) or the [TypeScript quick start](plugins/infrared/skills/use-infrared/references/typescript/quickstart.md).

> Until SDK 1.3 ships, use the [preview packages](plugins/infrared/skills/use-infrared/SKILL.md#preview-install) for these examples.
> Python uses TestPyPI `1.3.0rc4`. TypeScript uses `1.3.0-next.4` from GitHub Packages.

## What’s inside

### Install the plugin

For **Claude Code** or **Cursor**, run these commands.

```text
/plugin marketplace add Infrared-city/infrared-skills
/plugin install infrared@infrared-skills
```

For **Codex CLI**, **GitHub Copilot** or **Windsurf**, clone this repository into your workspace and start with [AGENTS.md](AGENTS.md).
You can also copy [`use-infrared/`](plugins/infrared/skills/use-infrared/) into your project’s `.agents/skills/` folder.

Try this prompt.

> Make a sky view factor map for Karlsplatz in Vienna. Show the site plan and a map with a legend.

### Skill map

The [task table](plugins/infrared/skills/use-infrared/SKILL.md#what-do-you-want-to-do) helps you find the right guide.

| I want to… | Start here |
|---|---|
| Choose a simulation | [Analysis index](plugins/infrared/skills/use-infrared/SKILL.md#simulations) · [Heat waves indoors](plugins/infrared/skills/use-infrared/references/analyses/interior.md#energy-balance) · Experimental [view out](plugins/infrared/skills/use-infrared/references/analyses/sun-and-solar.md#view-out) and [wall temperature](plugins/infrared/skills/use-infrared/references/analyses/heat.md#wall-surface-temperature) |
| Run a model | [Inputs](plugins/infrared/skills/use-infrared/references/inputs.md) · [SDK overview](plugins/infrared/skills/use-infrared/references/sdk-overview.md) · [Optional estimates and limits](plugins/infrared/skills/use-infrared/references/sdk-overview.md#estimates-and-limits) · [Results](plugins/infrared/skills/use-infrared/references/results.md) |
| Find code | [Python reference](plugins/infrared/skills/use-infrared/references/python/reference.md) · [TypeScript reference](plugins/infrared/skills/use-infrared/references/typescript/reference.md) · [Import a finished run](plugins/infrared/skills/use-infrared/references/saved-city.md#import-a-finished-run) |
| Build an app | [App architecture](plugins/infrared/skills/use-infrared/references/architecture-patterns.md) · [Coordinates](plugins/infrared/skills/use-infrared/references/inputs.md#the-sdk-projection) · [3D Tiles](plugins/infrared/skills/use-infrared/references/saved-city.md#build-your-own-viewer) |

### Cookbook

[Run a notebook](cookbook/notebooks/README.md#run) or select a picture to see how the example works.

| [![Sky view in Hamburg](docs/assets/cookbook/hafencity-svf.jpg)](cookbook/notebooks/00_quickstart.ipynb) | [![Heat stress for four designs in Vienna](docs/assets/cookbook/vienna-variants-utci.jpg)](cookbook/notebooks/01_design_variants.ipynb) |
|---|---|
| **Hamburg** · How much sky can you see? | **Vienna** · Which design stays coolest? |
| [![Pedestrian wind comfort in Manhattan](docs/assets/cookbook/midtown-wind-comfort.jpg)](cookbook/notebooks/03_wind_comfort.ipynb) | [![Summer solar radiation on facades in Vienna](docs/assets/cookbook/karlsplatz-facades-3d.jpg)](cookbook/notebooks/04_solar_facades_3d.ipynb) |
| **New York** · Where is it too windy to sit? | **Vienna** · Which walls get the most sun? |
| [![Map app](docs/assets/cookbook/app-map-grid.jpg)](cookbook/apps/map-grid) | [![3D facade app](docs/assets/cookbook/app-facades-3d.jpg)](cookbook/apps/facades-3d) |
| **[Map app](cookbook/apps/map-grid/README.md#run-it)** · Draw a site and run a simulation. | **[3D app](cookbook/apps/facades-3d)** · Explore facades and roofs. |

Use the [Python scripts](cookbook/scripts/) to [save a wind map and try a row of trees](cookbook/scripts/README.md#save-a-wind-map).
The [sample data](cookbook/sample-data/) includes designs you can use in your own tests.

### Platforms

The [platform guides](plugins/infrared/skills/use-infrared/references/platforms/) cover Rhino, Grasshopper, Bentley iTwin, Revit with Dynamo, SketchUp and Blender.

[Contributing](CONTRIBUTING.md) · [Apache-2.0 license](LICENSE)

## Coming from 1.1?

Follow the [migration guide](plugins/infrared/skills/use-infrared/references/sdk-overview.md#migration) before you reuse saved work.
Remove `transport="json"` from area runs. For TypeScript facades, remove `emitCellTris` and draw with [`surfaceRenderBuffers(columns)`](plugins/infrared/skills/use-infrared/references/results.md#render-buffers).
An edit now creates a variant by default. Set `variant` to `"live"` only to change the live design.
