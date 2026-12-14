from __future__ import annotations

from types import SimpleNamespace

import numpy as np
import pytest

from ir_dynamo import surface_cells as sc


def _area(st: np.ndarray) -> np.ndarray:
    a, b, c = st[:, 0], st[:, 1], st[:, 2]
    return 0.5 * np.abs((b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (c[:, 0] - a[:, 0]) * (b[:, 1] - a[:, 1]))


def test_a_full_outline_gives_two_triangles_per_cell() -> None:
    tris = np.array([[[0, 0], [3, 0], [3, 2]], [[0, 0], [3, 2], [0, 2]]], dtype=np.float64)
    assert sc.fills_grid(tris, 3, 2)
    st, cells = sc.grid_quads(3, 2)
    assert list(cells) == [0, 0, 1, 1, 2, 2, 3, 3, 4, 4, 5, 5]
    assert _area(st).sum() == pytest.approx(6.0)
    # cell 4 is row 1, column 1: its triangles lie in [1, 2] x [1, 2]
    piece = st[cells == 4]
    assert piece[..., 0].min() == 1.0 and piece[..., 1].max() == 2.0


def test_a_triangle_outline_is_cut_along_the_cell_lines() -> None:
    tris = np.array([[[0, 0], [2, 0], [0, 2]]], dtype=np.float64)  # a gable of 2 x 2 cells
    assert not sc.fills_grid(tris, 2, 2)
    st, cells = sc.cut(tris, 2, 2)
    area = {c: _area(st[cells == c]).sum() for c in set(cells.tolist())}
    assert area == pytest.approx({0: 1.0, 1: 0.5, 2: 0.5})  # cell 3 only touches a corner
    for c, (j, i) in {0: (0, 0), 1: (1, 0), 2: (0, 1)}.items():
        piece = st[cells == c]
        assert piece[..., 0].min() >= j - 1e-12 and piece[..., 0].max() <= j + 1 + 1e-12
        assert piece[..., 1].min() >= i - 1e-12 and piece[..., 1].max() <= i + 1 + 1e-12


def test_the_outline_outside_the_grid_is_left_out() -> None:
    tris = np.array([[[-0.5, 0], [1.5, 0], [-0.5, 1]]], dtype=np.float64)
    st, cells = sc.cut(tris, 1, 1)
    assert set(cells.tolist()) == {0}
    assert st[..., 0].min() >= 0.0 and st[..., 0].max() <= 1.0


def test_cell_triangles_place_the_pieces_and_offset_the_cells() -> None:
    buffers = SimpleNamespace(
        anchor=np.array([100.0, 200.0, 0.0]),
        # frame 0: no cells; frame 1: 1 x 1 cell of 2 m, a wall facing south
        frames=np.array([0] * 9 + [1, 2, 3, 2, 0, 0, 0, 0, 2], dtype=np.float32),
        dims=np.array([0, 0, 0, 1, 1, 7], dtype=np.uint32),
        outline=np.array([0, 0, 1, 0, 1, 1, 0, 0, 1, 1, 0, 1], dtype=np.float32),
        outline_offsets=np.array([0, 0, 2], dtype=np.uint32),
    )
    xyz, cells = sc.cell_triangles(buffers)
    assert xyz.shape == (2, 3, 3) and list(cells) == [7, 7]
    assert xyz[0].tolist() == [[101.0, 202.0, 3.0], [103.0, 202.0, 3.0], [103.0, 202.0, 5.0]]
