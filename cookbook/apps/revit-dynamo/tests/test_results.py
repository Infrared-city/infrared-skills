from __future__ import annotations

from types import SimpleNamespace

import numpy as np
import pytest

from boxes import surface_result

from ir_dynamo import frame, results

F = frame.make_frame(16.371, 48.208, (-10.0, -10.0, 10.0, 10.0), 5.0)


def _bounds_for_cells(n: int) -> tuple:
    """Lon/lat bounds of a grid of n 1 m cells that starts at the polygon SW corner."""
    ring = F.polygon["coordinates"][0]
    lons = [p[0] for p in ring]
    lats = [p[1] for p in ring]
    dlon = (max(lons) - min(lons)) / 30.0
    dlat = (max(lats) - min(lats)) / 30.0
    return (min(lons), min(lats), min(lons) + n * dlon, min(lats) + n * dlat)


def test_ground_points_skip_no_data_and_land_in_the_revit_frame() -> None:
    grid = np.full((512, 512), np.nan)
    grid[0, 0] = 0.25  # SW cell: centre half a cell in from the grid's SW corner (the SDK rule)
    grid[1, 2] = 0.75
    result = SimpleNamespace(physical_grid=lambda: grid, bounds=_bounds_for_cells(512))
    out = results.ground_points(F, result, z_offset=2.0)
    assert out["kind"] == "points" and len(out["points"]) == 2
    assert out["values"] == [0.25, 0.75]
    assert (out["legend_min"], out["legend_max"]) == (0.25, 0.75)
    assert out["cell_m"] == pytest.approx(1.0, abs=1e-3)
    x, y, z = out["points"][0]
    assert (x, y) == pytest.approx(
        (-14.5, -14.5), abs=0.01
    )  # polygon SW corner (-15, -15) plus half a cell
    assert z == 2.0
    x2, y2, _ = out["points"][1]
    assert (x2, y2) == pytest.approx((-12.5, -13.5), abs=0.01)  # col 2, row 1


def _facade_result(values=(10.0, np.nan, 30.0)):
    # One wall at (5, 6) in the SDK frame: 3 cells of 1 m along x, 1 m high.
    # The outline is the rectangle as 2 triangles: the diagonal cuts every cell.
    rect = [[(0, 0), (3, 0), (3, 1)], [(0, 0), (3, 1), (0, 1)]]
    wall = ((5, 6, 0), (1, 0, 0), (0, 0, 1), 3, 1, rect)
    return surface_result([wall], list(values))


def _area(flat: list) -> float:
    xyz = np.asarray(flat).reshape(-1, 3, 3)
    return float(
        np.linalg.norm(np.cross(xyz[:, 1] - xyz[:, 0], xyz[:, 2] - xyz[:, 0]), axis=1).sum() / 2
    )


def test_facade_triangles_drop_cells_without_value() -> None:
    out = results.facade_triangles(F, _facade_result(), z_offset=1.0)
    assert out["kind"] == "triangles"
    assert sorted(set(out["values"])) == [10.0, 30.0]
    assert len(out["triangles"]) == 9 * len(out["values"])
    assert _area(out["triangles"]) == pytest.approx(2.0, abs=1e-3)  # 2 cells of 1 m2
    assert (out["legend_min"], out["legend_max"]) == (10.0, 30.0)
    # SDK (5, 6, 0) is (5 - 15, 6 - 15) = (-10, -9) in the Revit frame; z gets the offset.
    xyz = np.asarray(out["triangles"]).reshape(-1, 3)
    assert np.min(np.abs(xyz - [-10.0, -9.0, 1.0]).sum(axis=1)) < 1e-3
    # No piece of the cell without a value (x from -9 to -8) is drawn.
    centre_x = xyz.reshape(-1, 3, 3).mean(axis=1)[:, 0]
    assert not ((centre_x > -9.0) & (centre_x < -8.0)).any()


def test_facade_without_columns_raises() -> None:
    with pytest.raises(RuntimeError, match="no facade cells"):
        results.facade_triangles(F, SimpleNamespace(columns=None))


def test_empty_legend_is_none() -> None:
    grid = np.full((4, 4), np.nan)
    result = SimpleNamespace(physical_grid=lambda: grid, bounds=_bounds_for_cells(4))
    out = results.ground_points(F, result)
    assert out["points"] == [] and out["legend_min"] is None


def test_saved_real_grid_fills_the_polygon_by_the_sdk_rule() -> None:
    """A crop of a real ground SVF grid: a 30 m polygon (SW corner at Revit -15, -15),
    1 m cells, a 20 x 20 m box inside.

    The server leaves the cells outside the polygon without a value. Its valid
    cells are rows and columns 0..29: by the SDK rule (centre at index + 0.5 from
    the bounds SW corner) they fill the polygon exactly. The box hole is cells
    6..25, one cell off the polygon's centre; the geometry sent with this run was
    not recorded, so it cannot place the grid. ``grid_check`` scores the
    placement against the sent geometry on each live run.
    """
    import os

    crop = np.load(os.path.join(os.path.dirname(__file__), "data", "ground_svf_crop.npy"))
    full = np.full((512, 512), np.nan)  # the bounds belong to the full 512 cell grid
    full[: crop.shape[0], : crop.shape[1]] = crop
    result = SimpleNamespace(
        physical_grid=lambda: full,
        bounds=(
            16.370797580286474,
            48.20786510175911,
            16.377706821642462,
            48.21246962838142,
        ),
    )
    out = results.ground_points(F, result)
    pts = np.array(out["points"])
    assert len(pts) == 500  # 30 x 30 cells minus the 20 x 20 hole
    for axis in (0, 1):
        assert pts[:, axis].min() == pytest.approx(-14.5, abs=0.01)  # polygon edge + half a cell
        assert pts[:, axis].max() == pytest.approx(14.5, abs=0.01)
