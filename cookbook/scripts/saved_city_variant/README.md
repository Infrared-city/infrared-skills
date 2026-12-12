# Save a city, make a variant, compare, promote (SDK 1.3)

**Status: not run yet.** The calls are checked against the SDK 1.3 code, but nobody has run this script. The token numbers below are not measured.

- **What it shows:** the saved city. It saves a small square in Vienna with the sky view factor (variant `live`). Then it adds five trees as the variant `park`, compares the two variants and promotes `park` to `live`.
- **Always give `variant=`** for an edit. With no `variant`, today an edit changes `live` in place.
- **Cost:** `project.price(...)` prints the price of each step before it runs (free). The first build pays for every tile. The edit pays only for the tiles near the trees. Stats, compare and promote cost 0 tokens.
- **Run:** `pip install "infrared-sdk>=1.3"`, `export INFRARED_API_KEY=...`, `python saved_city_variant.py`. The city is saved in `out/vienna-square`.
