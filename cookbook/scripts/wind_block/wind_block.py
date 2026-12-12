"""Wind speed and pedestrian wind comfort (Lawson LDDC) for one city block. SDK 1.3.

Run:
    pip install "infrared-sdk>=1.3"
    export INFRARED_API_KEY=...
    python wind_block.py          # --yes: no cost question
"""

from __future__ import annotations

import os
import sys

import numpy as np
from infrared_sdk import InfraredClient, PwcModelRequest, WindModelRequest
from infrared_sdk.analyses.types import AnalysesName, PwcCriteria
from infrared_sdk.models import TimePeriod

LON, LAT, HALF = 16.3700, 48.2005, 0.0015  # Vienna, about 220 m x 330 m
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
LDDC = {
    "A": "sitting",
    "B": "standing",
    "C": "strolling",
    "D": "walking",
    "E": "uncomfortable",
}


def main() -> None:
    client = InfraredClient(api_key=os.environ["INFRARED_API_KEY"])
    buildings = client.buildings.get_area(POLYGON)  # public buildings, free
    trees = client.vegetation.get_area(POLYGON)

    # A typical year of hourly wind from the nearest public weather station.
    station = client.weather.get_weather_file_from_location(lat=LAT, lon=LON)[0]
    year = TimePeriod(
        start_month=1, start_day=1, start_hour=0, end_month=12, end_day=31, end_hour=23
    )
    hours = client.weather.filter_weather_data(
        identifier=station["uuid"], time_period=year
    )
    speed = [float(h.windSpeed) for h in hours]
    direction = [float(h.windDirection) for h in hours]

    # Wind speed for one direction (the prevailing one), comfort for every hour.
    sector = (np.round(np.array(direction) / 22.5).astype(int) % 16)[
        np.array(speed) > 0
    ]
    prevailing = float(np.bincount(sector, minlength=16).argmax() * 22.5)
    mean_speed = float(np.mean([s for s in speed if s > 0]))
    wind = WindModelRequest(
        analysis_type=AnalysesName.wind_speed,
        wind_speed=mean_speed,
        wind_direction=prevailing,
    )
    comfort = PwcModelRequest(
        analysis_type=AnalysesName.pedestrian_wind_comfort,
        criteria=PwcCriteria.lawson_lddc,
        wind_speed=speed,
        wind_direction=direction,
    )

    layers = {"buildings": buildings, "vegetation": trees.features}
    preview = client.preview_area(POLYGON, payload=[wind, comfort], **layers)
    print(
        f"jobs {preview.would_bill_jobs}, about {preview.estimated_cost_tokens} tokens"
    )
    if "--yes" not in sys.argv and input("Run? [y/N] ").strip().lower() != "y":
        return

    speed_map, comfort_map = client.run_area_and_wait(
        [wind, comfort], POLYGON, **layers
    )
    grid = speed_map.physical_grid()  # m/s; NaN inside buildings
    print(
        f"wind from {prevailing:.0f} deg at {mean_speed:.1f} m/s: "
        f"mean {np.nanmean(grid):.1f}, max {np.nanmax(grid):.1f} m/s at 1.5 m"
    )
    codes = comfort_map.physical_grid()
    codes = codes[np.isfinite(codes)].astype(int)
    for i, label in enumerate(comfort_map.legend):
        print(
            f"  {label} {LDDC.get(label, ''):14s} {np.mean(codes == i):6.1%} of open ground"
        )


if __name__ == "__main__":
    main()
