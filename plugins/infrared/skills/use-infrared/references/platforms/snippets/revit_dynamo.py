"""Preview a flat site from Dynamo. Run with python revit_dynamo.py site.json."""

import argparse
import json
from collections.abc import Mapping, Sequence
from pathlib import Path

import numpy as np
from infrared_sdk import (
    AnalysesName,
    AreaResult,
    InfraredClient,
    SvfModelRequest,
    local_to_lon_lat,
    local_to_lon_lat_points,
    lon_lat_to_local,
    lon_lat_to_local_points,
    polygon_origin,
)
from infrared_sdk.geometry import clean_mesh


def site_inputs(
    site: Sequence[float],
    triangles: Mapping[str, Sequence[float]],
    margin_m: float,
) -> tuple[dict, dict[str, dict]]:
    """Place building triangles in the run frame. Keep one mesh per building."""
    if not triangles:
        raise ValueError("Select at least one building.")
    if not np.isfinite(margin_m) or margin_m <= 0:
        raise ValueError("Give a positive margin in metres.")

    vertices = {}
    for name, flat in triangles.items():
        data = np.asarray(flat, dtype=np.float64)
        if (
            data.ndim != 1
            or not data.size
            or data.size % 9
            or not np.isfinite(data).all()
        ):
            raise ValueError(f"{name} needs nine finite numbers per triangle.")
        vertices[name] = data.reshape(-1, 3)

    # The site point can be anywhere in the model. Include a margin on each side.
    west, south = (
        np.min([v[:, :2].min(axis=0) for v in vertices.values()], axis=0) - margin_m
    )
    east, north = (
        np.max([v[:, :2].max(axis=0) for v in vertices.values()], axis=0) + margin_m
    )
    corners = [(west, south), (east, south), (east, north), (west, north)]
    ring = [list(local_to_lon_lat(site, x, y)) for x, y in corners]
    polygon = {"type": "Polygon", "coordinates": [ring + [ring[0]]]}
    origin = polygon_origin(polygon)

    buildings = {}
    for name, xyz in vertices.items():
        geographic = local_to_lon_lat_points(site, xyz)
        local = lon_lat_to_local_points(origin, geographic)
        mesh = clean_mesh(local, np.arange(len(local)))
        if not mesh.indices.size:
            raise ValueError(f"{name} has no usable triangles.")
        buildings[name] = {
            "coordinates": mesh.coordinates.tolist(),
            "indices": mesh.indices.tolist(),
        }
    return polygon, buildings


def ground_cells(
    result: AreaResult, site: Sequence[float]
) -> tuple[np.ndarray, np.ndarray]:
    """Return cell corners in site metres (SW, SE, NE, NW) and one value per cell."""
    if result.bounds is None:
        raise ValueError("The result has no ground grid.")
    grid = result.physical_grid()
    rows, cols = grid.shape
    row, col = np.nonzero(np.isfinite(grid))
    if not row.size:
        raise ValueError("Check the ground cover. No cell has a value.")

    west, south, east, north = result.bounds
    x0, y0 = lon_lat_to_local(site, west, south)
    x1, y1 = lon_lat_to_local(site, east, north)
    x = np.linspace(x0, x1, cols + 1)
    y = np.linspace(y0, y1, rows + 1)
    # Row zero is at the south edge. Keep holes in the grid.
    corners = np.empty((len(row), 4, 2))
    corners[:, :, 0] = x[col[:, None] + [0, 1, 1, 0]]
    corners[:, :, 1] = y[row[:, None] + [0, 0, 1, 1]]
    return corners, grid[row, col]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    args = parser.parse_args()
    data = json.loads(args.file.read_text(encoding="utf-8"))
    polygon, buildings = site_inputs(data["site"], data["triangles"], data["margin_m"])
    request = SvfModelRequest(analysis_type=AnalysesName.sky_view_factors)
    with InfraredClient() as client:
        preview = client.preview_area(
            polygon, payload=request, buildings=buildings, exact=True
        )
        print("Jobs", preview.would_bill_jobs)
        print("Estimated tokens", preview.estimated_cost_tokens)


if __name__ == "__main__":
    main()
