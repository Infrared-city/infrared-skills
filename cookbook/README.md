# Infrared Cookbook

Case studies for the [Infrared SDK](https://infrared.city/docs/sdk/). Each one answers one question about a real site.

| Folder | What is in it |
|---|---|
| [`notebooks/`](notebooks/) | Ten Python notebooks, 00 to 09. Start here. |
| [`scripts/`](scripts/) | Preview a run, draw a map or [save a wind result and edit a design](scripts/README.md#save-a-wind-map). |
| [`scripts/malibu/`](scripts/malibu/) | Convert a MALiBU3D LiDAR tile to LAS for a reconstruction tool. |
| [`apps/`](apps/) | Runnable apps: map grid, 3D facades, Cloudflare key proxy (TypeScript), FastAPI backend (Python). |
| [`sample-data/`](sample-data/) | GeoJSON models (Vienna scenarios, platform upload) used by the examples. |

## Run

```bash
git clone https://github.com/Infrared-city/infrared-skills.git
cd infrared-skills/cookbook/notebooks   # run from here: the notebooks import helpers in this folder
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
export INFRARED_API_KEY=...        # get a key at https://infrared.city
jupyter lab
```

On a headless server, run `xvfb-run -a jupyter lab` for the 3D views. Requirements: [`notebooks/requirements.txt`](notebooks/requirements.txt).

The apps have their own README with run steps.

## Cost

A preview reads the price list from the API and starts no job.
Give `client.preview_area` the same requests and layers as the run.
For the full plan, set `exact=True`. Read `estimated_cost_tokens`
before you run. See [notebook 08](notebooks/08_scale_and_cost.ipynb).
For a saved city, use `project.price` and read `tokens`.

Feedback: <https://github.com/Infrared-city/infrared-skills/issues>
