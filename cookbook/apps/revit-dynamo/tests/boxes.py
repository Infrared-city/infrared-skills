"""A box as a triangle list, for tests and the live smoke run."""

from __future__ import annotations

from typing import List


def box_soup(x0: float, y0: float, z0: float, dx: float, dy: float, dz: float) -> List[float]:
    """12 triangles (flat xyz list) of a closed box, outward winding."""
    x1, y1, z1 = x0 + dx, y0 + dy, z0 + dz
    v = [
        (x0, y0, z0),
        (x1, y0, z0),
        (x1, y1, z0),
        (x0, y1, z0),
        (x0, y0, z1),
        (x1, y0, z1),
        (x1, y1, z1),
        (x0, y1, z1),
    ]
    faces = [
        (0, 3, 2),
        (0, 2, 1),  # bottom
        (4, 5, 6),
        (4, 6, 7),  # top
        (0, 1, 5),
        (0, 5, 4),  # south
        (1, 2, 6),
        (1, 6, 5),  # east
        (2, 3, 7),
        (2, 7, 6),  # north
        (3, 0, 4),
        (3, 4, 7),  # west
    ]
    out: List[float] = []
    for face in faces:
        for i in face:
            out.extend(v[i])
    return out


def surface_result(surfaces: list, values: list) -> object:
    """A fake facade result with ``columns.render_buffers()`` (SDK 1.3 shape).

    ``surfaces``: ``[(corner, u_step, v_step, nu, nv, [outline triangle (s, t) x 3, ...]), ...]``
    with the anchor at 0. ``values``: one per cell, surface after surface.
    """
    from types import SimpleNamespace

    import numpy as np

    frames, dims, outline, offsets, start = [], [], [], [0], 0
    for corner, u_step, v_step, nu, nv, tris in surfaces:
        frames += list(corner) + list(u_step) + list(v_step)
        dims += [nu, nv, start]
        start += nu * nv
        outline += [c for tri in tris for point in tri for c in point]
        offsets.append(offsets[-1] + len(tris))
    buffers = SimpleNamespace(
        anchor=np.zeros(3),
        frames=np.asarray(frames, dtype=np.float32),
        dims=np.asarray(dims, dtype=np.uint32),
        outline=np.asarray(outline, dtype=np.float32),
        outline_offsets=np.asarray(offsets, dtype=np.uint32),
    )
    cell_values = np.asarray(values, dtype=np.float64)
    columns = SimpleNamespace(
        cell_offsets=np.asarray([0, start]),
        render_buffers=lambda: buffers,
        physical_values=lambda a, b: cell_values[a:b],
    )
    return SimpleNamespace(columns=columns)
