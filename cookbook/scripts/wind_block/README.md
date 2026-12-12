# Wind and wind comfort for one block (SDK 1.3)

**Status: not run yet.** The calls are checked against the SDK 1.3 code, but nobody has run this script. The token numbers below are not measured.

- **What it shows:** the wind speed at 1.5 m for the prevailing wind, and the Lawson LDDC comfort class (sitting to uncomfortable) for a typical year. The site is one block in Vienna, about 220 m x 330 m.
- **Cost:** the script prints the price of the two analyses before it runs, and asks y/N. Expect a few jobs. Pedestrian wind comfort costs about 5 times more than in SDK 1.0. Read the printed price.
- **Run:** `pip install "infrared-sdk>=1.3"`, `export INFRARED_API_KEY=...`, `python wind_block.py`.
- **Change it:** set `LON`, `LAT` and `HALF` for your site. Use `PwcCriteria.nen_8100_comfort` or another criterion.
