# UTCI on a hot afternoon (SDK 1.3)

**Status: not run yet.** The calls are checked against the SDK 1.3 code, but nobody has run this script. The token numbers below are not measured.

- **What it shows:** the felt temperature (UTCI, °C) for 20 July, 13:00 to 17:00, on one block in Barcelona. It uses public buildings, trees and ground, and the nearest public weather station.
- **The weather path:** `get_weather_file_from_location` -> `filter_weather_data` -> `UtciModelRequest.from_weatherfile_payload`. The SDK fills the weather columns for you.
- **Cost:** the script prints the price before it runs, and asks y/N. Expect a few jobs, one for each tile. Read the printed price.
- **Run:** `pip install "infrared-sdk>=1.3"`, `export INFRARED_API_KEY=...`, `python utci_afternoon.py`.
