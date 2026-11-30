"""A result as coloured triangles in site metres. Pure, no Rhino import.

The colours are the platform colours, the same as in Revit: ``ir_dynamo.colors``
makes the legend, ``ir_dynamo.cell_colors`` gives each value its colour, and
``ir_revit.result_mesh`` (pure numpy despite its package) makes the triangles.
"""

from __future__ import annotations

from dataclasses import replace
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

from ir_dynamo import cell_colors, colors
from ir_revit import result_mesh


# The legend range when the command names none: the SDK's own default, the result's
# min_legend .. max_legend ("exact"). The Revit default "platform" is the registry's fixed
# UTCI scale (-40 .. 46 degC in 7 bins): a July afternoon in Vienna (23 .. 28 degC) was
# one colour (live run 2026-11-20).
SDK_RANGE_MODE = "exact"


def with_look(cmd: Any, text: str) -> Any:
    """``cmd`` with the SDK's default legend range when ``text`` names no range mode."""
    words = str(text).lower().split()
    if cmd.legend == colors.DEFAULT_RANGE_MODE and colors.DEFAULT_RANGE_MODE not in words:
        return replace(cmd, legend=SDK_RANGE_MODE)
    return cmd


def without_look(cmd: Any) -> Any:
    """``cmd`` without its legend and gradient: two runs equal here have the same result."""
    return replace(cmd, legend=colors.DEFAULT_RANGE_MODE, gradient=False)


def coloured(
    result: Dict[str, Any], analysis_type: str, range_mode: str = "", gradient: bool = False
) -> Tuple[np.ndarray, np.ndarray, Any, List[str]]:
    """``(triangles (n, 3, 3) site metres, rgb (n, 3) int, legend, warning lines)``."""
    legend, notes = colors.make_legend(
        analysis_type,
        result["legend_min"],
        result["legend_max"],
        values=result["values"],
        range_mode=range_mode,
        gradient=gradient,
    )
    palette, index, more = cell_colors.cell_colors(
        analysis_type,
        result["values"],
        result["legend_min"],
        result["legend_max"],
        range_mode,
        legend,
        result.get("grid_shape"),
        result.get("cells"),
        gradient=gradient,
    )
    tri, bins = result_mesh.coloured_triangles(result, index)
    rgb = np.asarray(palette, dtype=np.int64).reshape(-1, 3)[np.asarray(bins, dtype=np.int64)]
    return tri, rgb, legend, list(notes) + list(more)


LEGEND_HEIGHT = 0.30  # the bar: this share of the result's north-south size
LEGEND_GAP = 0.04  # west of the result (and its context), this share of its east-west size
LEGEND_SLOT = 0.22  # a second bar (facades of "both") this much further west
LEGEND_TAGS = 12  # at most this many value tags on one bar
CHAR_WIDTH = 0.65  # the width of one tag character, a share of the text height (room for the tags)


def legend_bar(legend: Any, unit: str, title: str, extent: np.ndarray, slot: int = 0,
               z: Optional[float] = None, west: Optional[float] = None) -> Dict[str, Any]:
    """A colour bar west of the results, with value tags and a title, in site metres.

    ``extent``: the points of all results shown (site metres); ``z``: the height of the bar
    (default: the top of ``extent``); ``slot``: 1 puts a second bar beside the first;
    ``west``: the x the bar and its tags stay west of (default: the west edge of ``extent``),
    the context buildings too, so they do not hide it.

    ``{"tri": (n, 3, 3), "rgb": (n, 3), "texts": [(x, y, z, text), ...], "size": text height}``.
    The highest bin is at the top. A tag is the value at a bin edge (at most ``LEGEND_TAGS``),
    or the class name beside its swatch for a class scale (PWC), east of the bar. It lies
    flat, so it reads from above like the result itself.
    """
    pts = np.asarray(extent, dtype=np.float64).reshape(-1, 3)
    if not len(pts) or not legend.bins:
        return {"tri": np.zeros((0, 3, 3)), "rgb": np.zeros((0, 3), dtype=np.int64), "texts": [], "size": 1.0}
    (minx, miny, _), (maxx, maxy, maxz) = pts.min(axis=0), pts.max(axis=0)
    width_m, height_m = max(maxx - minx, 1.0), max(maxy - miny, 1.0)
    n = len(legend.bins)
    bar = LEGEND_HEIGHT * height_m
    swatch = bar / n
    size = min(bar / 14.0, 0.6 * swatch) if legend.labels else bar / (1.4 * min(n, LEGEND_TAGS))
    if legend.labels:
        tags = [((k + 0.5) * swatch, str(label)) for k, label in enumerate(legend.labels)]
    else:
        edges = sorted(set(np.linspace(0, n, min(n, LEGEND_TAGS) + 1).round().astype(int).tolist()))
        tags = [(k * swatch, "%.4g" % (legend.bins[k].low if k < n else legend.bins[-1].high)) for k in edges]
    room = (0.3 + CHAR_WIDTH * max(len(t) for _, t in tags)) * size  # the tags, east of the bar
    x1 = min(minx, maxx if west is None else float(west)) - (LEGEND_GAP + LEGEND_SLOT * slot) * width_m - room
    x0 = x1 - max(bar / 12.0, swatch)
    z = (float(maxz) if z is None else float(z)) + 0.05
    tri, rgb = [], []
    for k, b in enumerate(legend.bins):  # low -> high, from the bottom up
        y0, y1 = maxy - bar + k * swatch, maxy - bar + (k + 1) * swatch
        tri += [[(x0, y0, z), (x1, y0, z), (x1, y1, z)], [(x0, y0, z), (x1, y1, z), (x0, y1, z)]]
        rgb += [b.rgb, b.rgb]
    texts = [(x1 + 0.3 * size, maxy - bar + dy - 0.5 * size, z, text) for dy, text in tags]
    head = title + (" (%s)" % unit if unit else "")
    texts.append((x0, maxy + 0.6 * size, z, head))
    return {"tri": np.asarray(tri, dtype=np.float64), "rgb": np.asarray(rgb, dtype=np.int64), "texts": texts,
            "size": float(size)}
