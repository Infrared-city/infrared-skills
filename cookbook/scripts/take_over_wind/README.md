# Take over a wind result into a saved city (SDK 1.3)

**Status: not run yet.** The calls are checked against the SDK 1.3 code, but nobody has run this script. The token numbers below are not measured.

- **What it shows:** you ran wind speed with `run_area` and paid for it. `project.take_over(...)` puts that result into a saved city as the variant `imported`. It sends no job and uses no token. Later edits of the variant pay only for the tiles near the change.
- **Give `variant=`.** With no `variant`, `take_over` writes `live`.
- **Keep the schedule** of the run: `take_over` refuses a result with no schedule.
- **Cost:** only the wind run costs tokens; the script prints its price first and asks y/N. The take-over and the stats cost 0 tokens.
- **Run:** `pip install "infrared-sdk>=1.3"`, `export INFRARED_API_KEY=...`, `python take_over_wind.py`. The city is saved in `out/rotterdam`.
