# Notebooks

Open a notebook on GitHub to see the saved maps and 3D views. You can read the results without an API key.

- [Amsterdam](09_all_analyses.ipynb) shows eight analyses of the same 1.5 km × 1.5 km district.
- [Rotterdam](08_scale_and_cost.ipynb) shows how the SDK joins 16 tiles into one 2 km × 2 km map.
- [Vienna](04_solar_facades_3d.ipynb) shows summer solar radiation on roofs and facades in 3D.

Run the notebooks in any order. The map helpers are in [`ir_plot.py`](ir_plot.py).

| # | Notebook | Question | Analyses | City |
|---|---|---|---|---|
| 00 | [`00_quickstart`](00_quickstart.ipynb) | How much open sky do people see in the streets? | Sky view factor | Hamburg |
| 01 | [`01_design_variants`](01_design_variants.ipynb) | Which of four designs stays coolest on a hot afternoon? (your own GeoJSON model) | UTCI | Vienna |
| 02 | [`02_summer_heat`](02_summer_heat.ipynb) | How do street trees and light paving change heat stress? | UTCI, thermal comfort statistics | Barcelona |
| 03 | [`03_wind_comfort`](03_wind_comfort.ipynb) | Where is it too windy to sit, stand or walk? | Wind speed, pedestrian wind comfort | New York |
| 04 | [`04_solar_facades_3d`](04_solar_facades_3d.ipynb) | Which facades and roofs of a dense block get the most sun in summer? (3D) | Solar radiation on facades and roofs | Vienna |
| 05 | [`05_sensors_3d`](05_sensors_3d.ipynb) | How much daylight reaches facades and a park, at points you choose? (3D) | Daylight availability on own sensor points | Vienna |
| 06 | [`06_interior`](06_interior.ipynb) | How much daylight reaches the rooms? How much heating and cooling do they need? (Beta) | Daylight factor, energy balance | example building |
| 07 | [`07_terrain_and_context`](07_terrain_and_context.ipynb) | How many winter sun hours does a hillside get, and what does a ridge take away? | Direct sun hours with terrain and a nearby ridge | example slope near Innsbruck |
| 08 | [`08_scale_and_cost`](08_scale_and_cost.ipynb) | What does a run cost? How do I run several analyses fast? | Preview, several analyses on one geometry | Rotterdam |
| 09 | [`09_all_analyses`](09_all_analyses.ipynb) | What do eight area analyses show for one district? How do I run them in one call? | Eight area analyses, one call, overview map | Amsterdam |
| 10 | [`10_view_out`](10_view_out.ipynb) | Which windows give people the widest view of the sky? (3D) | View-out (experimental) | Freiburg |

Notebooks 04 to 07 and 10 draw 3D views with [`ir_view3d.py`](ir_view3d.py). Site helpers are in [`ir_site.py`](ir_site.py).

## Run

The [requirements](requirements.txt) select the Python preview from TestPyPI. [Set your key](../../plugins/infrared/skills/use-infrared/SKILL.md#install-and-key) in the same environment. You can also copy [.env.example](.env.example) to `.env` and set the key there. Keep `.env` private.
Start Jupyter in this folder (`cookbook/notebooks`). The notebooks import `ir_plot`, `ir_site` and `ir_view3d` from here.

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt     # SDK with [geodata], maps, Jupyter
jupyter lab
```

Python 3.11 or newer. On a headless server, start Jupyter with `xvfb-run -a jupyter lab` so the 3D views can render. The client reads `INFRARED_API_KEY` from the environment.

## Estimates and results

Run one cell at a time. For an optional estimate, read `estimated_cost_tokens` from `preview_area` or `client.analyses.preview_parts`.

Check the [warnings](../../plugins/infrared/skills/use-infrared/references/sdk-overview.md#warnings). If you see `FAR_SHADING_NOT_APPLIED`, distant buildings
can be missing from the shade calculation. Supply terrain if that shade matters.
If you change the site, layers or time window, change the cache name too.
Otherwise the notebook can show an earlier result.

The `geodata` extra gives access to [public layers](../../plugins/infrared/skills/use-infrared/references/inputs.md#data-sources). Sources and building heights vary by region.
