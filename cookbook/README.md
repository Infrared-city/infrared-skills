# Infrared Cookbook

Use these [Infrared SDK](https://infrared.city/docs/sdk/) examples with public data or your own model.

| Folder | What is in it |
|---|---|
| [`notebooks/`](notebooks/) | Start with the [notebook setup](notebooks/README.md#run) and run notebook 00. |
| [`scripts/`](scripts/) | Preview a run, draw a map or [save a wind result and edit a design](scripts/README.md#save-a-wind-map). |
| [`scripts/malibu/`](scripts/malibu/) | Convert a MALiBU3D LiDAR tile to LAS for a reconstruction tool. |
| [`apps/`](apps/) | Draw a map or 3D facades. Add a Cloudflare proxy or a FastAPI service. |
| [`sample-data/`](sample-data/) | [Vienna designs](sample-data/vienna-demo/) and [platform upload files](sample-data/platform-upload/). |

## Before you run an example

Follow the [preview setup](../plugins/infrared/skills/use-infrared/SKILL.md#install-and-key) for your language and the steps in the example folder.
If you have an older SDK, check the [migration guide](../plugins/infrared/skills/use-infrared/references/sdk-overview.md#migration).
For optional [estimates and limits](../plugins/infrared/skills/use-infrared/references/sdk-overview.md#estimates-and-limits),
see [Notebook 08](notebooks/08_scale_and_cost.ipynb).

## How the SDK uses the site

- Check the [site origin](../docs/assets/polygon_bbox_sw_frame_standalone.svg) and [coordinates in each tile](../docs/assets/per_tile_coordinate_transform_standalone.svg).
- See how the SDK joins [wind speed](../docs/assets/wind_tiling_diagram_standalone.svg) and [solar radiation](../docs/assets/solar_tiling_diagram_standalone.svg) grids.
- Check the [dates and daily hours](../docs/assets/time_period_filter_diagram_standalone.svg) for a weather file.

[Report a problem](https://github.com/Infrared-city/infrared-skills/issues).
