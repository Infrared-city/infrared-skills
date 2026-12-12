# Scripts

Short Python scripts. Each one prints the price first and asks y/N (`--yes` skips the question).
Run them with `export INFRARED_API_KEY=...` and `python <script>.py`.
Before the 1.3.0 release, install the test build: `pip install --pre "infrared-sdk>=1.3.0rc3"`.

| Script | What it shows | Tokens |
|---|---|---|
| [`quickstart.py`](quickstart.py) | Sky view factor of a small area, saved as a PNG. | about 40 (SDK 1.0 preview) |
| [`own_geometry.py`](own_geometry.py) | Sun hours on your own GeoJSON buildings. | printed by the script |
| [`comfort.py`](comfort.py) | UTCI on a summer afternoon with your own trees and ground (Vienna). | printed by the script |
| [`wind_block/`](wind_block/) | Wind speed and Lawson wind comfort for one block. **Not run yet.** | printed by the script |
| [`utci_afternoon/`](utci_afternoon/) | UTCI on a hot afternoon, with the weather path. **Not run yet.** | printed by the script |
| [`saved_city_variant/`](saved_city_variant/) | Save a city, edit it as a variant, compare, promote. **Not run yet.** | printed by `project.price` |
| [`take_over_wind/`](take_over_wind/) | Put a paid wind run into a saved city, with no new job. **Not run yet.** | only the wind run |

[`blender/`](blender/) shows facade results in Blender (no API call).
