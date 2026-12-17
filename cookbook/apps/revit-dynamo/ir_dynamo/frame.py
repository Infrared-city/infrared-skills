"""The site frame: Revit metres <-> SDK metres, through the SDK local frame.

Two frames meet here.

* Revit frame: metres, x east, y north (true north), origin = the project
  site location (``site_lon``, ``site_lat``). The Revit side builds it.
* SDK frame: metres, origin = south-west corner of the run polygon
  (``polygon_origin``).

They are not a plain translation: the east-west scale depends on the latitude
of each origin. A point moves through lon/lat with the public SDK functions
(``local_to_lon_lat_points``, then ``lon_lat_to_local_points``), so no degree
maths is written here.

Every SDK frame call of ir_dynamo is in this file. It uses only the public API
of infrared-sdk 1.3 (``infrared_sdk.local_to_lon_lat`` and the other local
frame functions, and ``InfraredClient.preview_area`` for the tile count).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Sequence, Tuple

import numpy as np
from infrared_sdk import (
    local_to_lon_lat,
    local_to_lon_lat_points,
    lon_lat_to_local,
    lon_lat_to_local_points,
    polygon_origin,
)


@dataclass(frozen=True)
class SiteFrame:
    """The run area and the origins of the two frames.

    Attributes
    ----------
    site_lon, site_lat : float
        Origin of the Revit frame, in degrees.
    origin_lon, origin_lat : float
        Origin of the SDK frame (south-west corner of the polygon), in degrees.
    polygon : dict
        GeoJSON polygon of the run area (WGS84, lon/lat).
    size_m : tuple of float
        (east-west, north-south) size of the polygon in SDK metres.
    """

    site_lon: float
    site_lat: float
    origin_lon: float
    origin_lat: float
    polygon: Dict
    size_m: Tuple[float, float]

    @property
    def site(self) -> Tuple[float, float]:
        return (self.site_lon, self.site_lat)

    @property
    def origin(self) -> Tuple[float, float]:
        return (self.origin_lon, self.origin_lat)


def _ring_size_m(ring: Sequence[Sequence[float]]) -> Tuple[Tuple[float, float], float, float]:
    """``(origin, width, height)`` of a lon/lat ring, in metres at its SW corner."""
    polygon = {"type": "Polygon", "coordinates": [[list(p) for p in ring]]}
    origin = polygon_origin(polygon)
    meters = lon_lat_to_local_points(origin, [p[:2] for p in ring])
    width = float(meters[:, 0].max() - meters[:, 0].min())
    height = float(meters[:, 1].max() - meters[:, 1].min())
    return (float(origin[0]), float(origin[1])), width, height


def make_frame(
    site_lon: float,
    site_lat: float,
    bbox_m: Sequence[float],
    buffer_m: float,
) -> SiteFrame:
    """Build the frame for a box in the Revit frame, grown by ``buffer_m``.

    Parameters
    ----------
    site_lon, site_lat : float
        Origin of the Revit frame, in degrees.
    bbox_m : sequence of 4 floats
        ``(min_x, min_y, max_x, max_y)`` of the selected buildings, in
        Revit-frame metres.
    buffer_m : float
        Margin added on every side, in metres.
    """
    x0, y0, x1, y1 = bbox_m
    x0, y0, x1, y1 = x0 - buffer_m, y0 - buffer_m, x1 + buffer_m, y1 + buffer_m
    corners = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    ring: List[List[float]] = []
    for x, y in corners:
        lon, lat = local_to_lon_lat((site_lon, site_lat), x, y)
        ring.append([lon, lat])
    ring.append(list(ring[0]))
    polygon = {"type": "Polygon", "coordinates": [ring]}
    (origin_lon, origin_lat), width, height = _ring_size_m(ring)
    return SiteFrame(
        site_lon=site_lon,
        site_lat=site_lat,
        origin_lon=origin_lon,
        origin_lat=origin_lat,
        polygon=polygon,
        size_m=(width, height),
    )


def to_lonlat(frame: SiteFrame, x: float, y: float) -> Tuple[float, float]:
    """A point of the Revit frame (metres) as ``(lon, lat)``."""
    return point_lonlat(frame.site_lon, frame.site_lat, x, y)


def tile_count(client: Any, polygon: Dict, analysis_type: str) -> int:
    """The number of tiles the SDK cuts ``polygon`` into (the free fast preview)."""
    return int(client.preview_area(polygon, analysis_type=analysis_type).tile_count)


FILL_REACH_M = 1100.0  # more than two tiles: the search always finds the next tile count
FILL_SAFETY_M = 1.0


def fill_buffer(
    site_lon: float,
    site_lat: float,
    bbox_m: Sequence[float],
    buffer_m: float,
    analysis_type: str,
    client: Any,
) -> float:
    """The largest margin that costs the same number of tiles as ``buffer_m``.

    A tile starts at the south-west corner of the run polygon. With a small
    polygon the selection sits in that corner of its tile, and the public
    buildings the SDK reads lie mostly north and east of it. A polygon that
    fills the tile puts the selection in the middle, for the same cost.
    ``client`` gives the tile count (``preview_area``, free).
    """

    def count(buffer: float) -> int:
        frame = make_frame(site_lon, site_lat, bbox_m, buffer)
        try:
            return tile_count(client, frame.polygon, analysis_type)
        except ValueError:  # a polygon the SDK refuses
            return -1

    base = count(buffer_m)
    low, high = buffer_m, buffer_m + FILL_REACH_M
    if base < 0 or count(high) == base:
        return buffer_m
    while high - low > 0.5:
        middle = 0.5 * (low + high)
        if count(middle) == base:
            low = middle
        else:
            high = middle
    return max(buffer_m, low - FILL_SAFETY_M)


def point_lonlat(site_lon: float, site_lat: float, x: float, y: float) -> Tuple[float, float]:
    """``(lon, lat)`` of a Revit-frame point (metres east and north of the site)."""
    lon, lat = local_to_lon_lat((site_lon, site_lat), float(x), float(y))
    return float(lon), float(lat)


def _move(
    flat: Sequence[float], source: Tuple[float, float], target: Tuple[float, float]
) -> np.ndarray:
    """Move a flat ``[x, y, z, ...]`` array from one local frame to another (float64)."""
    xyz = np.asarray(flat, dtype=np.float64).reshape(-1)
    if xyz.size == 0:
        return np.zeros(0, dtype=np.float64)
    lonlat = local_to_lon_lat_points(source, xyz.reshape(-1, 3))
    return np.asarray(lon_lat_to_local_points(target, lonlat), dtype=np.float64).reshape(-1)


def points_to_sdk(frame: SiteFrame, flat_xyz: Sequence[float]) -> np.ndarray:
    """Flat Revit-frame ``[x, y, z, ...]`` to the SDK frame."""
    return _move(flat_xyz, frame.site, frame.origin)


def points_to_revit(frame: SiteFrame, flat_xyz: Sequence[float]) -> np.ndarray:
    """Flat SDK-frame ``[x, y, z, ...]`` to the Revit frame."""
    return _move(flat_xyz, frame.origin, frame.site)


def grid_cell_m(bounds: Sequence[float], shape: Tuple[int, int]) -> Tuple[float, float]:
    """Cell size (east-west, north-south), in SDK metres, of a ground grid.

    ``bounds`` is ``(min_lon, min_lat, max_lon, max_lat)`` of the grid and
    ``shape`` is ``(rows, cols)``. The size is the metre extent of the bounds
    box, from its own SW corner, divided by the number of cells.
    """
    min_lon, min_lat, max_lon, max_lat = bounds
    ring = [
        [min_lon, min_lat],
        [max_lon, min_lat],
        [max_lon, max_lat],
        [min_lon, max_lat],
    ]
    ring.append(list(ring[0]))
    _, width, height = _ring_size_m(ring)
    return width / shape[1], height / shape[0]


def grid_corner_sdk(frame: SiteFrame, bounds: Sequence[float]) -> Tuple[float, float]:
    """The SW corner of a ground grid (its ``bounds``) in the SDK frame, in metres.

    Row 0 of the grid is the south edge.
    """
    x, y = lon_lat_to_local(frame.origin, float(bounds[0]), float(bounds[1]))
    return float(x), float(y)
