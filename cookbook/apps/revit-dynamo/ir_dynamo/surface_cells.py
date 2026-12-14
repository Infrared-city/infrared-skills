"""The cells of a facade result as triangles, from the SDK render buffers.

SDK 1.3 removed the per-cell triangles of a facade run. A surface now comes as
a frame (a corner and two steps), a grid of ``nu`` x ``nv`` cells, and an
OUTLINE: the triangles of the surface in cell units ``(s, t)``. Here each
outline triangle is cut along the cell lines, so every piece lies in one cell
and takes the value of that cell. A surface whose outline fills its whole grid
(most walls) gives two triangles per cell, with no cutting.

Cell ``(i, j)`` (row ``i = floor(t)``, column ``j = floor(s)``) of a surface is
cell ``start + i * nu + j`` of the run. A point ``(s, t)`` is at
``anchor + corner + s * u_step + t * v_step``, in metres from the site origin
of the run (the south-west corner of the run polygon).
"""

from __future__ import annotations

import math
from typing import Any, List, Sequence, Tuple

import numpy as np

# A piece smaller than this (in cells squared) is left out: a sliver from an
# outline edge that lies on a cell line.
MIN_PIECE_AREA = 1e-9
# Float32 outline vertices sit on the grid edge within this (in cells).
EDGE_EPS = 1e-3


def cell_triangles(buffers: Any) -> Tuple[np.ndarray, np.ndarray]:
    """All cell pieces of a run.

    Parameters
    ----------
    buffers : SurfaceRenderBuffers
        ``result.columns.render_buffers()`` of the run.

    Returns
    -------
    xyz : numpy.ndarray
        ``(n, 3, 3)`` float64: the corners of each triangle, in metres from the
        site origin of the run.
    cells : numpy.ndarray
        ``(n,)`` int64: the cell of each triangle, an index into the values of
        the run.
    """
    frames = np.asarray(buffers.frames, dtype=np.float64).reshape(-1, 9)
    dims = np.asarray(buffers.dims, dtype=np.int64).reshape(-1, 3)
    outline = np.asarray(buffers.outline, dtype=np.float64).reshape(-1, 3, 2)
    offsets = np.asarray(buffers.outline_offsets, dtype=np.int64)
    st_parts: List[np.ndarray] = []
    cell_parts: List[np.ndarray] = []
    frame_parts: List[np.ndarray] = []
    for f, (nu, nv, start) in enumerate(dims):
        if nu == 0 or nv == 0:
            continue
        tris = outline[offsets[f] : offsets[f + 1]]
        st, cells = grid_quads(nu, nv) if fills_grid(tris, nu, nv) else cut(tris, nu, nv)
        st_parts.append(st)
        cell_parts.append(cells + start)
        frame_parts.append(np.full(len(cells), f, dtype=np.int64))
    if not st_parts:
        return np.zeros((0, 3, 3)), np.zeros(0, dtype=np.int64)
    st = np.concatenate(st_parts)
    fr = frames[np.concatenate(frame_parts)][:, None, :]
    xyz = (
        np.asarray(buffers.anchor, dtype=np.float64)
        + fr[..., 0:3]
        + st[..., 0:1] * fr[..., 3:6]
        + st[..., 1:2] * fr[..., 6:9]
    )
    return xyz, np.concatenate(cell_parts)


def fills_grid(tris: np.ndarray, nu: int, nv: int) -> bool:
    """True when the outline triangles cover the whole ``nu`` x ``nv`` grid.

    All vertices are on the grid and the areas add up to the grid area. The
    outline triangles of a surface do not overlap.
    """
    if len(tris) == 0:
        return False
    s, t = tris[..., 0], tris[..., 1]
    if s.min() < -EDGE_EPS or t.min() < -EDGE_EPS or s.max() > nu + EDGE_EPS or t.max() > nv + EDGE_EPS:
        return False
    area = np.abs(
        (s[:, 1] - s[:, 0]) * (t[:, 2] - t[:, 0]) - (s[:, 2] - s[:, 0]) * (t[:, 1] - t[:, 0])
    ).sum() * 0.5
    return abs(area - nu * nv) <= EDGE_EPS * (nu + nv)


def grid_quads(nu: int, nv: int) -> Tuple[np.ndarray, np.ndarray]:
    """Two triangles for each cell of a full grid: ``(2 nu nv, 3, 2)`` and the cells."""
    i, j = np.divmod(np.arange(nu * nv, dtype=np.int64), nu)
    s0, t0 = j.astype(np.float64), i.astype(np.float64)
    s1, t1 = s0 + 1.0, t0 + 1.0
    first = np.stack([np.stack([s0, t0], 1), np.stack([s1, t0], 1), np.stack([s1, t1], 1)], 1)
    second = np.stack([np.stack([s0, t0], 1), np.stack([s1, t1], 1), np.stack([s0, t1], 1)], 1)
    st = np.stack([first, second], 1).reshape(-1, 3, 2)
    return st, np.repeat(i * nu + j, 2)


def cut(tris: np.ndarray, nu: int, nv: int) -> Tuple[np.ndarray, np.ndarray]:
    """Cut outline triangles along the cell lines: ``(n, 3, 2)`` pieces and their cells.

    The parts of the outline outside the grid are left out.
    """
    pieces: List[Sequence[float]] = []
    cells: List[int] = []
    for tri in tris:
        poly = [(float(p[0]), float(p[1])) for p in tri]
        rows = _span(tri[:, 1], nv)
        for i in rows:
            band = _clip(_clip(poly, 1, float(i), 1.0), 1, float(i + 1), -1.0)
            if len(band) < 3:
                continue
            for j in _span(np.asarray([p[0] for p in band]), nu):
                piece = _clip(_clip(band, 0, float(j), 1.0), 0, float(j + 1), -1.0)
                for k in range(1, len(piece) - 1):
                    a, b, c = piece[0], piece[k], piece[k + 1]
                    if abs((b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])) > 2 * MIN_PIECE_AREA:
                        pieces.append((a, b, c))
                        cells.append(i * nu + j)
    if not pieces:
        return np.zeros((0, 3, 2)), np.zeros(0, dtype=np.int64)
    return np.asarray(pieces, dtype=np.float64), np.asarray(cells, dtype=np.int64)


def _span(values: np.ndarray, n: int) -> range:
    """The cell rows (or columns) that ``values`` reach, inside ``0..n-1``."""
    low = max(0, int(math.floor(float(np.min(values)))))
    high = min(int(n), int(math.ceil(float(np.max(values)))))
    return range(low, high)


def _clip(
    poly: List[Tuple[float, float]], axis: int, value: float, sign: float
) -> List[Tuple[float, float]]:
    """Keep the part of a convex polygon where ``sign * (p[axis] - value) >= 0``."""
    out: List[Tuple[float, float]] = []
    count = len(poly)
    for k in range(count):
        p, q = poly[k], poly[(k + 1) % count]
        dp, dq = sign * (p[axis] - value), sign * (q[axis] - value)
        if dp >= 0:
            out.append(p)
        if (dp >= 0) != (dq >= 0):
            w = dp / (dp - dq)
            out.append((p[0] + w * (q[0] - p[0]), p[1] + w * (q[1] - p[1])))
    return out
