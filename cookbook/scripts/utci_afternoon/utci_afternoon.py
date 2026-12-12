"""UTCI (felt temperature) on a hot afternoon, with the weather path. SDK 1.3.

Run:
    pip install "infrared-sdk>=1.3"
    export INFRARED_API_KEY=...
    python utci_afternoon.py      # --yes: no cost question
"""

from __future__ import annotations

import os
import sys

import numpy as np
from infrared_sdk import InfraredClient
from infrared_sdk.analyses.types import (
    AnalysesName,
    UtciModelBaseRequest,
    UtciModelRequest,
)
from infrared_sdk.models import Location, TimePeriod

LON, LAT, HALF = 2.1700, 41.3930, 0.0012  # Barcelona, Eixample, about 200 m x 270 m
POLYGON = {
    "type": "Polygon",
    "coordinates": [
        [
            [LON - HALF, LAT - HALF],
            [LON + HALF, LAT - HALF],
            [LON + HALF, LAT + HALF],
            [LON - HALF, LAT + HALF],
            [LON - HALF, LAT - HALF],
        ]
    ],
}
# 20 July, 13:00 to 17:00 (local solar time of the weather file).
WINDOW = TimePeriod(
    start_month=7, start_day=20, start_hour=13, end_month=7, end_day=20, end_hour=17
)


def main() -> None:
    client = InfraredClient(api_key=os.environ["INFRARED_API_KEY"])
    layers = {
        "buildings": client.buildings.get_area(POLYGON),
        "vegetation": client.vegetation.get_area(POLYGON).features,
        "ground_materials": client.ground_materials.get_area(POLYGON).layers,
    }

    # The weather path: nearest station -> the hours of the window -> the request.
    # The SDK also sends the 36 hours before the window, when the weather has them.
    station = client.weather.get_weather_file_from_location(lat=LAT, lon=LON)[0]
    hours = client.weather.filter_weather_data(
        identifier=station["uuid"], time_period=WINDOW
    )
    request = UtciModelRequest.from_weatherfile_payload(
        payload=UtciModelBaseRequest(analysis_type=AnalysesName.thermal_comfort_index),
        location=Location(latitude=LAT, longitude=LON),
        time_period=WINDOW,
        weather_data=hours,
    )

    preview = client.preview_area(POLYGON, payload=request, **layers)
    print(
        f"{len(hours)} hours, jobs {preview.would_bill_jobs}, "
        f"about {preview.estimated_cost_tokens} tokens"
    )
    if "--yes" not in sys.argv and input("Run? [y/N] ").strip().lower() != "y":
        return

    result = client.run_area_and_wait(request, POLYGON, **layers)
    utci = result.physical_grid()  # degrees C; NaN inside buildings
    v = utci[np.isfinite(utci)]
    print(f"UTCI min {v.min():.1f}, mean {v.mean():.1f}, max {v.max():.1f} °C")
    print(
        f"strong heat stress or worse (>= 32 °C): {np.mean(v >= 32):.0%} of open ground"
    )


if __name__ == "__main__":
    main()
