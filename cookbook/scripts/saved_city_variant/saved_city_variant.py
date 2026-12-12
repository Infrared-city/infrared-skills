"""Save a city, edit it as a variant, compare, promote. SDK 1.3.

Run:
    pip install "infrared-sdk>=1.3"
    export INFRARED_API_KEY=...
    python saved_city_variant.py  # --yes: no cost questions
"""

from __future__ import annotations

import os
import sys

from infrared_sdk import InfraredClient, SvfModelRequest
from infrared_sdk.analyses.types import AnalysesName

LON, LAT, HALF = 16.3705, 48.2098, 0.0010  # Vienna, around a small square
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
# The edit: five 10 m trees in a row across the square.
PARK = [
    {
        "op": "add",
        "layer": "trees",
        "height_m": 10,
        "points": [[LON - 0.0004 + 0.0002 * i, LAT] for i in range(5)],
    }
]


def ask(text: str) -> bool:
    return "--yes" in sys.argv or input(f"{text} [y/N] ").strip().lower() == "y"


def main() -> None:
    client = InfraredClient(api_key=os.environ["INFRARED_API_KEY"])
    svf = SvfModelRequest(analysis_type=AnalysesName.sky_view_factors)
    project = client.project("out/vienna-square")  # a local folder

    # 1. Save the city once: this writes the variant "live".
    city = {
        "city": POLYGON,
        "buildings": client.buildings.get_area(POLYGON),
        "trees": client.vegetation.get_area(POLYGON),
    }
    print("build:", project.price(payloads=[svf], variant="live", **city))  # free
    if not ask("Build live?"):
        return
    project.update(payloads=[svf], variant="live", **city)

    # 2. The edit goes into a NEW variant. Always give variant= for an edit:
    #    with no variant, the edit changes "live" in place.
    print("edit:", project.price(variant="park", base="live", edits=PARK))  # free
    if not ask("Run the variant 'park'?"):
        return
    project.update(variant="park", base="live", edits=PARK)

    # 3. Compare: reads are free (no job, no token).
    for name in ("live", "park"):
        print(name, project.stats("sky-view-factors", variant=name))

    # 4. Promote: "park" becomes "live". No job, no token.
    if ask("Promote 'park' to live?"):
        project.promote("park")
    print(project.variants())  # name, base, created ... of each variant


if __name__ == "__main__":
    main()
