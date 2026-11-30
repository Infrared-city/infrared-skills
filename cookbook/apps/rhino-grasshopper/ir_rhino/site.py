"""Where the model is on the earth, and the maths between the model and the site frame.

Pure numpy, no Rhino import (tested with pytest).

The site frame is what ``ir_dynamo`` takes: metres, the origin at the site
lon/lat, +x east, +y true north, z up. Rhino gives the place with the
EarthAnchorPoint: a model point (``ModelBasePoint``) that sits at a lon/lat,
and the model direction of true north (``ModelNorth``). Without an
EarthAnchorPoint the command gives lat and lon for the model origin.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Optional, Sequence, Tuple

import numpy as np


@dataclass(frozen=True)
class Site:
    """Where the model is.

    Attributes
    ----------
    lon, lat : float
        Degrees, of the model point ``base``.
    north_rad : float
        Counter-clockwise turn (seen from above) that puts the model's true north on +y.
    base : tuple of float
        The model point at lon/lat, in model units.
    unit_m : float
        Metres per model unit (0.001 for millimetres).
    source : str
        ``"rhino"`` (the EarthAnchorPoint) or ``"command"`` (lat and lon of the command).
    """

    lon: float
    lat: float
    north_rad: float = 0.0
    base: Tuple[float, float, float] = (0.0, 0.0, 0.0)
    unit_m: float = 1.0
    source: str = "rhino"


def north_rad(north_x: float, north_y: float) -> float:
    """The turn that puts the model direction ``(north_x, north_y)`` on +y."""
    if north_x == 0.0 and north_y == 0.0:
        return 0.0
    return math.pi / 2.0 - math.atan2(north_y, north_x)


def _turn(xyz: np.ndarray, angle: float) -> np.ndarray:
    c, s = math.cos(angle), math.sin(angle)
    x, y = xyz[:, 0].copy(), xyz[:, 1].copy()
    xyz[:, 0] = c * x - s * y
    xyz[:, 1] = s * x + c * y
    return xyz


def model_to_site_m(xyz: Sequence[float], site: Site) -> np.ndarray:
    """Flat ``x, y, z, ...`` in model units -> flat site-frame metres."""
    out = np.asarray(xyz, dtype=np.float64).reshape(-1, 3) - np.asarray(site.base, dtype=np.float64)
    out *= site.unit_m
    return _turn(out, site.north_rad).reshape(-1)


def site_m_to_model(xyz_m: Sequence[float], site: Site) -> np.ndarray:
    """The inverse of ``model_to_site_m``."""
    out = _turn(np.asarray(xyz_m, dtype=np.float64).reshape(-1, 3).copy(), -site.north_rad)
    out /= site.unit_m
    out += np.asarray(site.base, dtype=np.float64)
    return out.reshape(-1)


def site_from_anchor(
    unit_m: float,
    is_set: bool,
    lon: float = 0.0,
    lat: float = 0.0,
    north_xy: Tuple[float, float] = (0.0, 1.0),
    base: Tuple[float, float, float] = (0.0, 0.0, 0.0),
    command_lat: Optional[float] = None,
    command_lon: Optional[float] = None,
) -> Site:
    """The site of a model: its EarthAnchorPoint, or ``command_lat`` and ``command_lon``.

    The values are what RhinoCommon gives (``RhinoMath.UnitScale``, ``EarthAnchorPoint``);
    pure, so the Rhino 7 worker builds the same site from what IronPython read.

    Raises
    ------
    ValueError
        When the model has no location and the command gives none.
    """
    turn = north_rad(float(north_xy[0]), float(north_xy[1])) if is_set else 0.0
    base_xyz = tuple(float(v) for v in base) if is_set else (0.0, 0.0, 0.0)
    if (command_lat is None) != (command_lon is None):
        raise ValueError("Give both lat and lon, or neither.")
    if command_lat is not None and command_lon is not None:
        return Site(float(command_lon), float(command_lat), turn, base_xyz, float(unit_m), "command")
    if not is_set:
        raise ValueError(
            "The model has no location. Set it with the Rhino command EarthAnchorPoint, "
            "or add lat and lon to the command, for example: svf lat 48.2085 lon 16.3721"
        )
    return Site(float(lon), float(lat), turn, base_xyz, float(unit_m), "rhino")
