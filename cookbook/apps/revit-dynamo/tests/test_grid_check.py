"""ir_dynamo.grid_check: which cell shift puts the no-data cells under the buildings."""

from __future__ import annotations

import numpy as np

from ir_dynamo import grid_check


def _roof(x0, y0, x1, y1, z=10.0) -> dict:
    xyz = [x0, y0, z, x1, y0, z, x1, y1, z, x0, y1, z]
    return {"coordinates": xyz, "indices": [0, 1, 2, 0, 2, 3]}


def test_building_points_are_inside_the_roof_and_skip_the_ground_slab() -> None:
    pts = grid_check.building_points({"a": _roof(5, 5, 15, 10), "slab": _roof(0, 0, 50, 50, 0.0)})
    assert len(pts) > 8 * 20 / 2  # a 0.5 m lattice over the 10 x 5 m roof, plus 8
    assert (
        pts[:, 0].min() > 5
        and pts[:, 0].max() < 15
        and pts[:, 1].min() > 5
        and pts[:, 1].max() < 10
    )


def test_a_simple_box_roof_tells_the_shifts_apart() -> None:
    no_data = np.zeros((30, 30), dtype=bool)
    no_data[5:10, 5:15] = True
    pts = grid_check.building_points({"box": _roof(5, 5, 15, 10)})  # 2 big triangles only
    found, _ = grid_check.scores(no_data, (0.0, 0.0), (1.0, 1.0), pts)
    assert found[(0, 0)] == 1.0 and all(v < 0.95 for k, v in found.items() if k != (0, 0))


def _fine_roof(x0, y0, x1, y1, z=10.0) -> dict:
    """A roof tessellated into 1 m squares, like a real model's roof."""
    xyz, idx = [], []
    for x in range(x0, x1):
        for y in range(y0, y1):
            n = len(xyz) // 3
            xyz += [x, y, z, x + 1, y, z, x + 1, y + 1, z, x, y + 1, z]
            idx += [n, n + 1, n + 2, n, n + 2, n + 3]
    return {"coordinates": xyz, "indices": idx}


def test_the_sdk_rule_wins_when_the_hole_sits_where_the_rule_says() -> None:
    no_data = np.zeros((30, 30), dtype=bool)
    no_data[5:10, 5:15] = True  # rows = y 5..10, cols = x 5..15 under the SDK rule
    pts = grid_check.building_points({"a": _fine_roof(5, 5, 15, 10)})
    found, counted = grid_check.scores(no_data, (0.0, 0.0), (1.0, 1.0), pts)
    assert found[(0, 0)] == 1.0 and counted > 0
    assert all(v < 1.0 for k, v in found.items() if k != (0, 0))
    shifted = np.roll(np.roll(no_data, 1, axis=0), 1, axis=1)  # the hole one cell NE
    found, _ = grid_check.scores(shifted, (0.0, 0.0), (1.0, 1.0), pts)
    assert max(found, key=found.get) == (-1, -1)


def _one_big_roof(side: float, z: float = 10.0) -> dict:
    """One flat roof of ``side`` by ``side`` metres, as two triangles."""
    xyz = [0.0, 0.0, z, side, 0.0, z, side, side, z, 0.0, side, z]
    return {"coordinates": xyz, "indices": [0, 1, 2, 0, 2, 3]}


def test_a_small_roof_keeps_the_fine_lattice() -> None:
    assert grid_check._step(np.array([20.0, 20.0])) == grid_check.LATTICE_M


def test_a_roof_of_kilometres_does_not_fill_the_memory() -> None:
    """At 0.5 m a 5 km roof would be 100 million points for one triangle."""
    side = 5000.0
    step = grid_check._step(np.array([side, side]))
    assert step > grid_check.LATTICE_M
    points = grid_check.building_points({"a": _one_big_roof(side)})
    # Two triangles, each at most MAX_LATTICE_POINTS, plus the centre and inner points.
    assert len(points) < 2 * grid_check.MAX_LATTICE_POINTS + 100
    # The lattice still covers the roof: points in every quarter of it.
    for x0, y0 in ((0, 0), (side / 2, 0), (0, side / 2), (side / 2, side / 2)):
        quarter = (
            (points[:, 0] >= x0)
            & (points[:, 0] < x0 + side / 2)
            & (points[:, 1] >= y0)
            & (points[:, 1] < y0 + side / 2)
        )
        assert quarter.any()
