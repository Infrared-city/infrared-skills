"""Outline triangles are cut on the cell lines; each piece lies in one cell."""

from __future__ import annotations

import numpy as np
import pytest
from boxes import surface_result

from ir_dynamo import surface_cells


def _area(xyz: np.ndarray) -> np.ndarray:
    return np.linalg.norm(np.cross(xyz[:, 1] - xyz[:, 0], xyz[:, 2] - xyz[:, 0]), axis=1) / 2


def test_a_gable_keeps_its_area_and_each_piece_stays_in_its_cell() -> None:
    # A gable 4 cells wide and 2 high: one triangle, apex at (2, 2). Cells of 0.5 m.
    gable = ((0, 0, 0), (0.5, 0, 0), (0, 0, 0.5), 4, 2, [[(0, 0), (4, 0), (2, 2)]])
    buffers = surface_result([gable], [1.0] * 8).columns.render_buffers()
    xyz, cells = surface_cells.cell_triangles(buffers)
    assert _area(xyz).sum() == pytest.approx(0.5 * 2.0 * 1.0)  # base 2 m, height 1 m
    i, j = cells % 4, cells // 4
    centre = xyz.mean(axis=1)
    assert np.all((centre[:, 0] >= 0.5 * i) & (centre[:, 0] <= 0.5 * (i + 1)))
    assert np.all((centre[:, 2] >= 0.5 * j) & (centre[:, 2] <= 0.5 * (j + 1)))
    # The top corner cells (0, 1) and (3, 1) are outside the gable: no piece.
    assert 4 not in cells.tolist() and 7 not in cells.tolist()


def test_a_cell_inside_the_triangle_is_two_triangles() -> None:
    pieces, cells = surface_cells.triangle_cells(np.array([[0, 0], [10, 0], [0, 10]]), 10, 10)
    inside = [k for k, c in enumerate(cells.tolist()) if c == [1, 1]]
    assert len(inside) == 2
    a, b = pieces[:, 1] - pieces[:, 0], pieces[:, 2] - pieces[:, 0]
    assert np.abs(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]).sum() / 2 == pytest.approx(50.0)


def test_a_flat_or_outside_triangle_gives_nothing() -> None:
    assert len(surface_cells.triangle_cells(np.array([[0, 0], [1, 1], [2, 2]]), 4, 4)[0]) == 0
    assert len(surface_cells.triangle_cells(np.array([[5, 5], [6, 5], [5, 6]]), 4, 4)[0]) == 0
