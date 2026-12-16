"""Map surface values to texture pages. Use a (257, 3) uint8 colour table.
The last colour marks missing values. Use the same limits for all variants.
"""

from __future__ import annotations

import struct
import zlib
from typing import Any

import numpy as np


def viridis_lut() -> np.ndarray:
    """Approximate viridis with five stops. Index 256 is grey for missing data."""
    stops = np.array(
        [[68, 1, 84], [59, 82, 139], [33, 145, 140], [94, 201, 98], [253, 231, 37]]
    )
    lut = np.empty((257, 3), dtype=np.uint8)
    steps = np.linspace(0, 1, len(stops))
    for channel in range(3):
        lut[:256, channel] = np.interp(np.linspace(0, 1, 256), steps, stops[:, channel])
    lut[256] = (128, 128, 128)
    return lut


def surface_up(buf: Any) -> np.ndarray:
    """z part of the unit normal of each surface."""
    fr = buf.frames.reshape(-1, 9)
    n = np.cross(fr[:, 3:6], fr[:, 6:9])
    return n[:, 2] / np.maximum(np.linalg.norm(n, axis=1), 1e-30)


def wall_limit(buf: Any) -> float:
    valid = np.unpackbits(buf.validity, bitorder="little")[: len(buf.values)].astype(
        bool
    )
    dims = buf.dims.reshape(-1, 3)
    wall = np.repeat(
        np.abs(surface_up(buf)) <= 0.5, (dims[:, 0] * dims[:, 1]).astype(np.int64)
    )
    return float(np.percentile(buf.values[wall & valid].astype(np.float32), 99.5))


def lut_index(vals: np.ndarray, lo: float, hi: float) -> np.ndarray:
    """Value -> LUT index 0..255. 256 = no value. float32 maths."""
    vals = np.asarray(vals, dtype=np.float32)
    nan = np.isnan(vals)
    if not hi > lo:  # flat range: mid colour, no divide by zero
        idx = np.full(vals.shape, 128, dtype=np.int64)
    else:
        idx = np.trunc((np.where(nan, lo, vals) - lo) / np.float32(hi - lo) * 255)
        idx = np.clip(idx, 0, 255).astype(np.int64)
    idx[nan] = 256
    return idx


PAD = 1


def next_pow2(n: int) -> int:
    return 1 << max(0, int(n) - 1).bit_length()


def pack_pages(
    nu: np.ndarray, nv: np.ndarray, size: int, group: np.ndarray
) -> tuple[np.ndarray, np.ndarray, np.ndarray, list[int]]:
    """Shelf packer. Returns page, x0, y0 for each surface and the used height of each page."""
    w, h = nu + 2 * PAD, nv + 2 * PAD
    page, x0, y0 = (np.empty(len(w), np.int64) for _ in range(3))
    heights, x, y, shelf = [], 0, 0, 0
    wl, hl = w.tolist(), h.tolist()
    for f in np.lexsort(
        (np.arange(len(h)), -h, group)
    ).tolist():  # group, then tallest first
        if x + wl[f] > size:
            y, x, shelf = y + shelf, 0, 0
        if y + hl[f] > size:
            heights.append(y + shelf)
            y, x, shelf = 0, 0, 0
        page[f], x0[f], y0[f] = len(heights), x, y
        x += wl[f]
        shelf = max(shelf, hl[f])
    return page, x0, y0, heights + [y + shelf]


def facade_atlas(
    buf: Any, lut: np.ndarray, lo: float, hi: float, size: int = 4096
) -> tuple[list[np.ndarray], list[tuple[np.ndarray, np.ndarray]]]:
    """Render buffers -> (page images, per-page vertices and UVs in world coordinates)."""
    S = len(buf.dims) // 3
    fr = buf.frames.reshape(-1, 9).astype(np.float64)
    nu, nv, start = (buf.dims.reshape(-1, 3).astype(np.int64)).T
    group = np.digitize(surface_up(buf), [-0.5, 0.5])  # 0 down, 1 wall, 2 roof
    biggest = int((np.maximum(nu, nv) + 2 * PAD).max())
    if biggest > size or size & (size - 1):
        raise ValueError("Use a power of two that fits the largest padded surface")
    k = (
        4 if size // biggest >= 4 else 2 if size // biggest >= 2 else 1
    )  # texels for each cell
    cells = size // k  # page size in cells; page = size texels
    page, x0, y0, used = pack_pages(nu, nv, cells, group)
    n_pages = len(used)
    ph = np.array([next_pow2(u) for u in used])  # page heights in cells (power of two)

    # Colour of every cell, "no value" = grey.
    valid = np.unpackbits(buf.validity, bitorder="little")[: len(buf.values)].astype(
        bool
    )
    vals = np.where(valid, buf.values.astype(np.float32), np.nan)
    cell_rgb = lut[lut_index(vals, lo, hi)]

    # One texel for each padded block position: clamp to the nearest cell (the border repeats the edge).
    w, h = nu + 2 * PAD, nv + 2 * PAD
    f = np.repeat(np.arange(S), w * h)
    t = np.arange(len(f)) - np.repeat(np.cumsum(w * h) - w * h, w * h)
    bx, by = t % w[f], t // w[f]
    cell = (
        start[f]
        + np.clip(by - PAD, 0, nv[f] - 1) * nu[f]
        + np.clip(bx - PAD, 0, nu[f] - 1)
    )
    tex_rgb = cell_rgb[cell]
    px, py, pg = x0[f] + bx, y0[f] + by, page[f]

    images = []
    for p in range(n_pages):
        m = pg == p
        mean = (
            tex_rgb[m].mean(axis=0).astype(np.uint8)
        )  # empty texels get the page mean
        img = np.empty((ph[p], cells, 3), np.uint8)
        img[:] = mean
        img[py[m], px[m]] = tex_rgb[m]
        images.append(
            np.repeat(np.repeat(img, k, 0), k, 1)
        )  # k x k texels for each cell

    # Outline triangles -> world positions and UVs. 3 vertices for each triangle.
    oo = buf.outline_offsets.astype(np.int64)
    tri_surface = np.repeat(np.arange(S), np.diff(oo))
    vs = np.repeat(tri_surface, 3)
    st = buf.outline.reshape(-1, 2).astype(np.float64)
    pos = buf.anchor + fr[vs, 0:3] + st[:, :1] * fr[vs, 3:6] + st[:, 1:] * fr[vs, 6:9]
    uv = np.column_stack(
        [(x0[vs] + PAD + st[:, 0]) / cells, (y0[vs] + PAD + st[:, 1]) / ph[page[vs]]]
    )
    tri_page = np.repeat(page[tri_surface], 3)
    return images, [(pos[tri_page == p], uv[tri_page == p]) for p in range(n_pages)]


def write_png(path: str, rgb: np.ndarray) -> None:
    """Dependency free PNG writer. Row 0 of `rgb` is the bottom of the image, so flip it."""
    h, w, _ = rgb.shape
    raw = np.insert(
        rgb[::-1].reshape(h, -1), 0, 0, axis=1
    ).tobytes()  # filter byte 0 for each row

    def chunk(tag: bytes, d: bytes) -> bytes:
        return (
            struct.pack(">I", len(d)) + tag + d + struct.pack(">I", zlib.crc32(tag + d))
        )

    with open(path, "wb") as fh:
        fh.write(
            b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw, 1))
            + chunk(b"IEND", b"")
        )


def building_stats(
    columns: Any, mask: np.ndarray | None = None
) -> tuple[np.ndarray, ...]:
    """Area-weighted mean, min and max of every building. `mask` selects cells. No Python loop over buildings."""
    ids = np.asarray(columns.ids, dtype=str)
    names, surf_b = np.unique(np.char.rpartition(ids, "/")[:, 0], return_inverse=True)
    n_cells = np.diff(columns.cell_offsets.astype(np.int64))
    cell_b = np.repeat(surf_b, n_cells)
    w = np.repeat(
        columns.grid_size.astype(np.float64) ** 2, n_cells
    )  # cell area; edge cells are partly covered
    v = columns.physical_values()  # float64, NaN = no value
    ok = np.isfinite(v) if mask is None else np.isfinite(v) & mask
    cb, v, w = cell_b[ok], v[ok], w[ok]

    n = len(names)
    area = np.bincount(cb, w, n)
    mean = np.bincount(cb, w * v, n) / np.maximum(area, 1e-12)
    lo, hi = np.full(n, np.inf), np.full(n, -np.inf)
    np.minimum.at(lo, cb, v)  # unbuffered, but still vectorised
    np.maximum.at(hi, cb, v)
    mean[area == 0] = lo[area == 0] = hi[area == 0] = np.nan
    return names, area, mean, lo, hi
