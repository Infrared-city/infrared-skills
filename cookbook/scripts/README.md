# Python scripts

Use Python 3.11 or later. Follow the [SDK installation guide](../../plugins/infrared/skills/use-infrared/references/install.md)
and set `INFRARED_API_KEY` in your environment. Install Matplotlib for the maps
and Shapely 2.1 or later for the geometry examples.

| Script | What you can do |
|---|---|
| [Quick start](quickstart.py) | Draw sky view factor from public buildings. |
| [Your geometry](own_geometry.py) | Read GeoJSON and draw direct sun hours. |
| [Thermal comfort](comfort.py) | Use local weather, trees and ground materials for UTCI. |
| [Save a wind map](take_over_wind.py) | Import a completed run and try a tree variant. |
| [Blender](blender/) | Show facade results in Blender. |

For the first three scripts, answer `n` at the prompt to stop after the
free preview. The Vienna sun and comfort examples use flat ground.
If you see `FAR_SHADING_NOT_APPLIED`, check [terrain and distant shade](../../plugins/infrared/skills/use-infrared/references/analyses/11-terrain-and-context.md)
before you use the map.

## Save a wind map

From this folder, run `python take_over_wind.py` for a free preview.
The example uses two buildings with a street between them.

To save the result, run `python take_over_wind.py --run out/wind`.
Choose a new folder. The script asks before it starts each simulation.

1. Check the estimate for the wind map. If you accept, the script runs
   the analysis and saves the result as `imported`.
2. Check the plan for a row of trees. If you accept, the script saves
   the new design as `park`. You can still read the original map.

If you already have the result, start at `project.take_over` with the original
schedule, request and layers. The import starts no simulation. See
[Import a finished run](../../plugins/infrared/skills/use-infrared/references/saved-city.md#import-a-finished-run).
