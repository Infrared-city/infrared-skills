"""The triangles of each facade and roof cell, from the public render buffers.

infrared-sdk 1.3 has no cell triangles (``emit_cell_tris`` is removed). A result
gives, for each surface, a frame (corner, u step, v step) and the outline
triangles in cell units ``(s, t)``. Cell ``(i, j)`` is the square
``i <= s <= i + 1``, ``j <= t <= j + 1``. Each outline triangle is cut on the
cell lines here, so each piece lies in one cell and gets the value of that cell.
A cell at the edge of a gable or an eave gets only its part inside the outline.

The input is ``result.columns.render_buffers()``. Call it before the client
closes.
"""

from __future__ import annotations

from typing import Any, List, Tuple

import numpy as np

EPS = 1e-9


def _clip(polygon: List[Tuple[float, float]], axis: int, limit: float, keep_above: bool) -> list:
    """Sutherland-Hodgman: the part of ``polygon`` on one side of a line ``axis = limit``."""
    out: List[Tuple[float, float]] = []
    count = len(polygon)
    for k in range(count):
        a, b = polygon[k], polygon[(k + 1) % count]
        a_in = (a[axis] >= limit) if keep_above else (a[axis] <= limit)
        b_in = (b[axis] >= limit) if keep_above else (b[axis] <= limit)
        if a_in:
            out.append(a)
        if a_in != b_in:
            share = (limit - a[axis]) / (b[axis] - a[axis])
            out.append((a[0] + share * (b[0] - a[0]), a[1] + share * (b[1] - a[1])))
    return out


def _clip_to_cell(tri: np.ndarray, i: int, j: int) -> List[Tuple[float, float]]:
    """The part of triangle ``tri`` (3 x 2, cell units) in cell ``(i, j)``."""
    polygon = [(float(p[0]), float(p[1])) for p in tri]
    for axis, limit, above in ((0, i, True), (0, i + 1, False), (1, j, True), (1, j + 1, False)):
        polygon = _clip(polygon, axis, float(limit), above)
        if len(polygon) < 3:
            return []
    return polygon


def _area2(polygon: List[Tuple[float, float]]) -> float:
    """Twice the signed area of a polygon."""
    total = 0.0
    for k in range(len(polygon)):
        (x0, y0), (x1, y1) = polygon[k], polygon[(k + 1) % len(polygon)]
        total += x0 * y1 - x1 * y0
    return total


def triangle_cells(tri: np.ndarray, nu: int, nv: int) -> Tuple[np.ndarray, np.ndarray]:
    """Cut one outline triangle on the cell lines.

    Returns ``(pieces, cells)``: ``(n, 3, 2)`` triangles in cell units and the
    ``(n, 2)`` cell ``(i, j)`` of each piece. A cell fully in the triangle gives
    two pieces (its square); a cell at an edge gives the fan of its clipped part.
    """
    tri = np.asarray(tri, dtype=np.float64).reshape(3, 2)
    if _area2([tuple(p) for p in tri]) < 0:
        tri = tri[::-1]
    if abs(_area2([tuple(p) for p in tri])) < EPS:
        return np.zeros((0, 3, 2)), np.zeros((0, 2), dtype=np.int64)
    i0, j0 = np.maximum(np.floor(tri.min(axis=0)).astype(int), 0)
    i1 = min(int(np.ceil(tri[:, 0].max())), nu)
    j1 = min(int(np.ceil(tri[:, 1].max())), nv)
    if i1 <= i0 or j1 <= j0:
        return np.zeros((0, 3, 2)), np.zeros((0, 2), dtype=np.int64)
    ii, jj = np.meshgrid(np.arange(i0, i1), np.arange(j0, j1), indexing="ij")
    ii, jj = ii.ravel(), jj.ravel()
    # The 4 corners of each cell, and the side of each corner to each edge.
    cx = ii[:, None] + np.array([0, 1, 1, 0])[None, :]
    cy = jj[:, None] + np.array([0, 0, 1, 1])[None, :]
    full = np.ones(len(ii), dtype=bool)
    away = np.zeros(len(ii), dtype=bool)
    for k in range(3):
        a, b = tri[k], tri[(k + 1) % 3]
        side = (b[0] - a[0]) * (cy - a[1]) - (b[1] - a[1]) * (cx - a[0])
        full &= (side >= -EPS).all(axis=1)
        away |= (side <= EPS).all(axis=1)
    away &= ~full
    pieces: List[np.ndarray] = []
    cells: List[Tuple[int, int]] = []
    for i, j in zip(ii[full].tolist(), jj[full].tolist()):
        pieces += [
            np.array([[i, j], [i + 1, j], [i + 1, j + 1]], dtype=np.float64),
            np.array([[i, j], [i + 1, j + 1], [i, j + 1]], dtype=np.float64),
        ]
        cells += [(i, j), (i, j)]
    for i, j in zip(ii[~full & ~away].tolist(), jj[~full & ~away].tolist()):
        polygon = _clip_to_cell(tri, i, j)
        if len(polygon) < 3 or _area2(polygon) < EPS:
            continue
        for k in range(1, len(polygon) - 1):
            pieces.append(np.array([polygon[0], polygon[k], polygon[k + 1]], dtype=np.float64))
            cells.append((i, j))
    if not pieces:
        return np.zeros((0, 3, 2)), np.zeros((0, 2), dtype=np.int64)
    return np.stack(pieces), np.asarray(cells, dtype=np.int64)


def cell_triangles(buffers: Any) -> Tuple[np.ndarray, np.ndarray]:
    """Every cell piece of every surface of ``buffers`` (``SurfaceRenderBuffers``).

    Returns ``(xyz, cell)``: ``(n, 3, 3)`` float64 triangles in the run frame
    (metres from the south-west corner of the run polygon) and the ``(n,)``
    index of the cell of each triangle in the result values. Cells without a
    value are kept: the caller drops them by their value.
    """
    anchor = np.asarray(buffers.anchor, dtype=np.float64).reshape(3)
    frames = np.asarray(buffers.frames, dtype=np.float64).reshape(-1, 9)
    dims = np.asarray(buffers.dims, dtype=np.int64).reshape(-1, 3)
    outline = np.asarray(buffers.outline, dtype=np.float64).reshape(-1, 3, 2)
    offsets = np.asarray(buffers.outline_offsets, dtype=np.int64)
    all_xyz: List[np.ndarray] = []
    all_cells: List[np.ndarray] = []
    for f in range(len(frames)):
        corner, u_step, v_step = frames[f, 0:3], frames[f, 3:6], frames[f, 6:9]
        nu, nv, start = (int(x) for x in dims[f])
        for tri in outline[offsets[f] : offsets[f + 1]]:
            pieces, cells = triangle_cells(tri, nu, nv)
            if not len(pieces):
                continue
            s, t = pieces[..., 0:1], pieces[..., 1:2]
            all_xyz.append(anchor + corner + s * u_step + t * v_step)
            all_cells.append(start + cells[:, 1] * nu + cells[:, 0])
    if not all_xyz:
        return np.zeros((0, 3, 3)), np.zeros(0, dtype=np.int64)
    return np.concatenate(all_xyz), np.concatenate(all_cells)
