"""Site coordinates and layers for Rhino and Grasshopper. Use plain data after setup."""

from __future__ import annotations

from collections.abc import Sequence
from math import atan2, degrees
from typing import Any

import numpy as np
from infrared_sdk import (
    local_to_lon_lat,
    local_to_lon_lat_points,
    lon_lat_to_local,
    polygon_origin,
)


class SiteFrame:
    """Use the model point at the south-west corner of the site bounds at ground level."""

    def __init__(
        self,
        sw_model: tuple[float, float, float],
        unit_to_m: float = 1.0,
        north_deg: float = 0.0,
    ) -> None:
        self.sw = np.asarray(sw_model, dtype=np.float64)  # model units
        self.k = float(unit_to_m)
        if not np.isfinite(self.k) or self.k <= 0:
            raise ValueError("Check the model units")
        a = np.radians(north_deg)  # Turn model north onto the positive y axis.
        self.rot = np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]])

    @classmethod
    def from_anchor(cls, polygon: dict, anchor: Any, unit_to_m: float) -> SiteFrame:
        """Use a Rhino EarthAnchorPoint at ground level. Read it on the UI thread."""
        if not anchor.EarthLocationIsSet():
            raise ValueError("Set the location with EarthAnchorPoint in Rhino")
        base, north = anchor.ModelBasePoint, anchor.ModelNorth
        if not np.isfinite([north.X, north.Y]).all() or (north.X == north.Y == 0):
            raise ValueError("Check the model north direction in plan")
        angle = degrees(atan2(north.X, north.Y))
        at_base = cls((base.X, base.Y, base.Z), unit_to_m, angle)
        east, north_m = lon_lat_to_local(
            polygon_origin(polygon),
            anchor.EarthBasepointLongitude,
            anchor.EarthBasepointLatitude,
        )
        # Go from the anchor back to the site origin in model units.
        sw = at_base.to_model(np.array([[-east, -north_m, 0.0]]))[0]
        return cls(tuple(sw), unit_to_m, angle)

    def to_site(self, xyz: np.ndarray) -> np.ndarray:
        p = (np.asarray(xyz, dtype=np.float64) - self.sw) * self.k
        p[:, :2] = p[:, :2] @ self.rot.T
        return p

    def to_model(self, xyz: np.ndarray) -> np.ndarray:
        p = np.asarray(xyz, dtype=np.float64).copy()
        p[:, :2] = p[:, :2] @ self.rot
        return p / self.k + self.sw


def aoi_polygon(lon0: float, lat0: float, width_m: float, height_m: float) -> dict:
    """Make a rectangular site from its south-west corner and size in metres."""
    ring = [
        local_to_lon_lat((lon0, lat0), x, y)
        for x, y in [(0, 0), (width_m, 0), (width_m, height_m), (0, height_m), (0, 0)]
    ]
    return {"type": "Polygon", "coordinates": [[list(p) for p in ring]]}


def tree_feature(
    polygon: dict, centre_m: tuple[float, float], height_m: float, diameter_m: float
) -> dict:
    """Make one tree from its site position and size in metres."""
    if not all(np.isfinite(v) and v > 0 for v in (height_m, diameter_m)):
        raise ValueError("Give a positive tree height and crown diameter in metres")
    lon_lat = local_to_lon_lat(polygon_origin(polygon), *centre_m)
    return {
        "type": "Feature",
        "geometry": {"type": "Point", "coordinates": list(lon_lat)},
        "properties": {"height": float(height_m), "crownDiameter": float(diameter_m)},
    }


def ground_materials(
    polygon: dict, outlines_m: Sequence[np.ndarray], materials: Sequence[str]
) -> dict[str, dict]:
    """Group simple closed XY outlines in site metres by material. No holes."""
    if not outlines_m:
        return {}
    if len(materials) not in (1, len(outlines_m)):
        raise ValueError("Give one material for all outlines or one per outline")
    origin = polygon_origin(polygon)
    layers: dict[str, dict] = {}
    for i, outline in enumerate(outlines_m):
        name = materials[0 if len(materials) == 1 else i].strip().lower()
        if name not in ("asphalt", "concrete", "soil", "vegetation", "water"):
            raise ValueError(f"Check the material for outline {i + 1}")
        xy = np.asarray(outline, dtype=float)
        if (
            xy.ndim != 2
            or xy.shape[1] != 2
            or len(xy) < 4
            or not np.array_equal(xy[0], xy[-1])
        ):
            raise ValueError(f"Give a closed XY ring for outline {i + 1}")
        x, y = (xy - xy[0]).T
        area2 = x[:-1] @ y[1:] - y[:-1] @ x[1:]
        if not np.isfinite(area2) or area2 == 0:
            raise ValueError(f"Check the area of outline {i + 1} in plan")
        ring = local_to_lon_lat_points(origin, xy if area2 > 0 else xy[::-1])
        layer = layers.setdefault(name, {"type": "FeatureCollection", "features": []})
        layer["features"].append(
            {
                "type": "Feature",
                "geometry": {"type": "Polygon", "coordinates": [ring.tolist()]},
                "properties": {},
            }
        )
    return layers
