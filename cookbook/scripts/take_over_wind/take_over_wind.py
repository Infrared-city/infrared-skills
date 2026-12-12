"""Bring a wind result you paid for into a saved city, as a variant. SDK 1.3.

Run:
    pip install "infrared-sdk>=1.3"
    export INFRARED_API_KEY=...
    python take_over_wind.py      # --yes: no cost question
"""

from __future__ import annotations

import os
import sys
import time

from infrared_sdk import InfraredClient, WindModelRequest
from infrared_sdk.analyses.types import AnalysesName

LON, LAT, HALF = 4.4777, 51.9244, 0.0012  # Rotterdam centre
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


def main() -> None:
    client = InfraredClient(api_key=os.environ["INFRARED_API_KEY"])
    buildings = client.buildings.get_area(POLYGON)
    trees = client.vegetation.get_area(POLYGON)
    wind = WindModelRequest(
        analysis_type=AnalysesName.wind_speed, wind_speed=5.0, wind_direction=240.0
    )

    # 1. A plain wind run (the run you already have). Keep the schedule: take_over needs it.
    preview = client.preview_area(
        POLYGON, payload=wind, buildings=buildings, vegetation=trees.features
    )
    print(
        f"wind run: jobs {preview.would_bill_jobs}, about {preview.estimated_cost_tokens} tokens"
    )
    if "--yes" not in sys.argv and input("Run? [y/N] ").strip().lower() != "y":
        return
    schedule = client.run_area(
        wind, POLYGON, buildings=buildings, vegetation=trees.features
    )
    known: dict = {}
    while not client.check_area_state(schedule, known=known).is_complete:
        time.sleep(2)
    result = client.merge_area_jobs(schedule)  # wind: the directional blend

    # 2. Take it over into a saved city: no job, no token.
    #    Give variant=: with no variant, take_over writes "live".
    project = client.project("out/rotterdam")
    made = project.take_over(
        [{"payload": wind, "result": result, "schedule": schedule}],
        city=POLYGON,
        buildings=buildings,
        trees=trees,
        variant="imported",
    )
    print("taken over:", made.made_with_other_identity)
    print(project.stats("wind-speed", variant="imported"))  # free


if __name__ == "__main__":
    main()
