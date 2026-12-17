"""SDK results -> plain data in the Revit frame.

Both functions return a dict with lists and numbers only:

ground: ``{"kind": "points", "points": [[x, y, z], ...], "values": [...],
           "cell_m": float, "legend_min", "legend_max",
           "grid_shape": [rows, cols], "cells": [[row, col], ...] (the place of
           each value in the SDK matrix; row 0 is the south edge),
           "corner_z": [[sw, se, ne, nw], ...] (only with terrain),
           "labels": [class names in code order] (only for a class result, PWC)}``
facades: ``{"kind": "triangles", "triangles": [x, y, z, ...] (9 per triangle),
            "values": [one per triangle], "legend_min", "legend_max"}``

Coordinates are Revit-frame metres. ``z_offset`` is added back to every z.
Cells without a value are left out.
"""

from __future__ import annotations

from typing import Any, Dict, Optional, Sequence, Tuple

import numpy as np
from infrared_sdk import legend_range

from . import frame as frame_mod
from . import surface_cells
from . import terrain as terrain_mod


def _legend(values: np.ndarray) -> Tuple[Optional[float], Optional[float]]:
    # The SDK measures the legend range (exact min and max of the finite values).
    found = legend_range(values, "exact") if values.size else None
    return (None, None) if found is None else (found[0], found[1])


def ground_points(
    frame: frame_mod.SiteFrame,
    result: Any,
    z_offset: float = 0.0,
    sampler: Optional[terrain_mod.Sampler] = None,
) -> Dict[str, Any]:
    """The ground grid of an ``AreaResult``: one point at the centre of each valid cell.

    The SDK result has no per-cell height. With a ``sampler`` (the terrain in the
    Revit frame) each cell gets the terrain height at its four corners
    (``corner_z``), so the display can follow the slope; ``z`` of the point is
    their mean. Without it every cell sits at ``z_offset``.
    """
    grid = np.asarray(result.physical_grid(), dtype=np.float64)
    rows, cols = grid.shape
    cell_x, cell_y = frame_mod.grid_cell_m(result.bounds, (rows, cols))
    row, col = np.nonzero(np.isfinite(grid))  # row 0 is the south
    xyz = np.empty((row.size, 3), dtype=np.float64)
    corner_x, corner_y = frame_mod.grid_corner_sdk(frame, result.bounds)
    # The SDK rule: cell (row, col) has its centre (col + 0.5, row + 0.5) cells
    # from the SW corner of ``bounds``; ``grid_check`` confirms it on each run.
    xyz[:, 0] = corner_x + (col + 0.5) * cell_x
    xyz[:, 1] = corner_y + (row + 0.5) * cell_y
    xyz[:, 2] = 0.0
    moved = frame_mod.points_to_revit(frame, xyz.reshape(-1)).reshape(-1, 3)
    moved[:, 2] += z_offset
    corner_z = None
    if sampler is not None and len(moved):
        corners = terrain_mod.corner_heights(moved, cell_x, sampler)
        moved[:, 2] = corners.mean(axis=1)
        corner_z = corners.tolist()
    values = grid[row, col]
    low, high = _legend(values)
    out = {
        "kind": "points",
        "points": moved.tolist(),
        "values": values.tolist(),
        "cell_m": float(cell_x),
        "legend_min": low,
        "legend_max": high,
        "grid_shape": [int(rows), int(cols)],
        "cells": np.stack([row, col], axis=1).tolist(),
    }
    if corner_z is not None:
        out["corner_z"] = corner_z
    labels = getattr(result, "legend", None)
    if labels:  # PWC: the class of each code
        out["labels"] = [str(x) for x in labels]
    return out


def facade_triangles(
    frame: frame_mod.SiteFrame,
    result: Any,
    z_offset: float = 0.0,
    box_m: Optional[Sequence[float]] = None,
) -> Dict[str, Any]:
    """The walls and roofs of a ``SurfaceAnalysisResult``: the triangles of each valid cell.

    The cells come from ``result.columns.render_buffers()`` (``surface_cells``).
    ``box_m``:
    ``(width, height)`` of the run area in the SDK frame; a triangle with its
    centre outside is left out (a public building past the edge of the area).
    The result has ``"left_out"``: the number of triangles of each kind.
    """
    columns = getattr(result, "columns", None)
    if columns is None:
        raise RuntimeError("The result has no facade cells.")
    try:
        buffers = columns.render_buffers()
    except ValueError as error:
        raise RuntimeError("The result has no surface outline (%s)." % error)
    xyz, cells = surface_cells.cell_triangles(buffers)
    values = np.asarray(columns.physical_values(0, int(columns.cell_offsets[-1])), dtype=np.float64)
    tri_values = values[cells] if len(cells) else np.zeros(0)
    keep = np.isfinite(tri_values)
    xyz, tri_values = xyz[keep], tri_values[keep]
    left_out = {"outside": 0}
    if box_m is not None and len(xyz):
        centre = xyz.mean(axis=1)
        inside = (
            (centre[:, 0] >= 0)
            & (centre[:, 0] <= box_m[0])
            & (centre[:, 1] >= 0)
            & (centre[:, 1] <= box_m[1])
        )
        left_out["outside"] = int((~inside).sum())
        xyz, tri_values = xyz[inside], tri_values[inside]
    xyz = xyz.reshape(-1, 3)
    moved = frame_mod.points_to_revit(frame, xyz.reshape(-1)).reshape(-1, 3)
    moved[:, 2] += z_offset
    low, high = _legend(tri_values)
    return {
        "kind": "triangles",
        "triangles": moved.reshape(-1).tolist(),
        "values": tri_values.tolist(),
        "legend_min": low,
        "legend_max": high,
        "left_out": left_out,
    }
