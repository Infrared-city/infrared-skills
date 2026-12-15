"""Save a wind map and try a row of trees. Without --run, only preview the map."""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

from infrared_sdk import (
    AnalysesName,
    InfraredClient,
    WindModelRequest,
    local_to_lon_lat,
)

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "notebooks"))
import ir_site as site

# A small example block. All distances are in metres from the south-west corner.
ORIGIN = (16.37, 48.21)
POLYGON = site.rect_polygon(*ORIGIN, 200, 200)
BUILDINGS = {
    "south": site.box(40, 35, 155, 75, 0, 18),
    "north": site.box(40, 125, 155, 165, 0, 24),
}
TREES = {
    "op": "add",
    "layer": "trees",
    "points": [list(local_to_lon_lat(ORIGIN, x, 90)) for x in range(60, 141, 20)],
    "height_m": 10,
    "crown_m": 6,
}


def example(client: InfraredClient, folder: Path | None) -> None:
    wind = WindModelRequest(
        analysis_type=AnalysesName.wind_speed, wind_speed=5, wind_direction=240
    )
    plan = client.preview_area(POLYGON, payload=wind, buildings=BUILDINGS, exact=True)
    cost = plan.estimated_cost_tokens
    print(f"Wind map: {cost} tokens")
    if cost is None:
        raise ValueError("Check the estimate before you run the example.")
    if folder is None or input("Run the wind analysis? [y/N] ").strip().lower() != "y":
        return

    # Reserve a new folder so the example cannot replace an existing design.
    folder.mkdir(parents=True, exist_ok=False)
    schedule = client.run_area(wind, POLYGON, buildings=BUILDINGS, max_tokens=cost)
    known: dict = {}
    while not (state := client.check_area_state(schedule, known=known)).is_complete:
        time.sleep(2)
    if state.status != "completed":
        raise RuntimeError(f"Wind map incomplete ({state.status}). Check the jobs.")
    result = client.merge_area_jobs(schedule, known=known)
    print(result.warnings)

    # Keep the original schedule and inputs. The import starts no job.
    project = client.project(str(folder))
    saved = project.take_over(
        results=[{"payload": wind, "result": result, "schedule": schedule}],
        city=POLYGON,
        buildings=BUILDINGS,
        variant="imported",
    )
    print(saved.variant, saved.warnings)
    if saved.gaps:
        raise RuntimeError("Check the gaps in the imported map before you edit it.")

    change = {"variant": "park", "base": "imported", "edits": [TREES]}
    price = project.price(**change, exact=True)
    print(f"Tree variant: {price.tokens} tokens", price.warnings)
    if input("Run the tree variant? [y/N] ").strip().lower() == "y":
        update = project.update(**change, max_tokens=price.tokens)
        print(update.variant, update.gaps, update.warnings)
    print("Saved designs:", [row["name"] for row in project.variants()])


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, metavar="NEW_FOLDER")
    args = parser.parse_args()
    with InfraredClient() as client:  # reads INFRARED_API_KEY
        example(client, args.run)


if __name__ == "__main__":
    main()
