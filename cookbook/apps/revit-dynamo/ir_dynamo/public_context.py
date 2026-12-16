"""The public buildings, trees and ground materials around a site (the word ``context``).

``add`` reads them with the SDK and joins them to the user's own layers. No Revit import.
"""

from __future__ import annotations

from typing import Any, Callable, Dict, List, Optional, Tuple

import numpy as np

from . import frame as frame_mod
from . import meshes, own_layers
from . import terrain as terrain_mod

# The public ground materials take about a minute to read (an Overture read, 61-89 s
# for a 80 m area in Vienna on 2026-11-20); the SDK default of 60 s stopped it.
GROUND_READ_TIMEOUT_S = 240

Layers = Optional[Dict[str, dict]]


def add(
    client: Any,
    frame: frame_mod.SiteFrame,
    sdk_type: str,
    buildings: Dict[str, dict],
    vegetation: Layers,
    materials: Layers,
    *,
    sampler: Optional[terrain_mod.Sampler],
    z_offset: float,
    say: Callable[[str], None],
    warnings: List[str],
) -> Tuple[Dict[str, dict], Layers, Layers]:
    """``(buildings, vegetation, materials)`` with the public ones added; lines go to ``warnings``."""
    say("reading public buildings")
    fetched = client.buildings.get_area(frame.polygon, analysis_type=sdk_type)
    buildings, added = meshes.merge_context(buildings, dict(fetched.buildings))
    warnings.append(
        "%d public building(s) added as context. The result covers them too, inside the area." % added
    )
    if sampler is not None:
        off = seat_buildings(frame, buildings, sampler, z_offset)
        warnings.append(
            "Public context buildings stand on the terrain, each at the lowest terrain point under it"
            + (" (%d outside the terrain stand at its lowest point)." % off if off else ".")
        )
    say("reading public trees")
    public_trees = client.vegetation.get_area(frame.polygon, analysis_type=sdk_type)
    vegetation = {**dict(public_trees.features), **(vegetation or {})} or None
    warnings.append("%d public tree(s) added as context." % len(public_trees.features))
    failed = len(public_trees.failed_tiles)
    if sdk_type in own_layers.THERMAL:
        say("reading public ground materials (about a minute)")
        public_ground = client.ground_materials.get_area(
            frame.polygon, analysis_type=sdk_type, timeout=GROUND_READ_TIMEOUT_S
        )
        materials = own_layers.merge_layers(dict(public_ground.layers), materials)
        failed += len(public_ground.failed_tiles)
        warnings.append(
            "%d public ground-material area(s) added as context (%s)."
            % (public_ground.total_features, ", ".join(sorted(public_ground.layers)) or "none")
        )
    else:
        warnings.append("Public ground materials are not read: only utci and tcs use them.")
    if failed:
        warnings.append(
            "Warning: some public trees or ground materials could not be read (%d failed tile(s))." % failed
        )
    return buildings, vegetation, materials


def seat_buildings(
    frame: frame_mod.SiteFrame, buildings: Dict[str, dict], sampler: terrain_mod.Sampler, z_offset: float
) -> int:
    """Lift each public building (``ctx-*``) to the lowest terrain point under its vertices.

    The public buildings start at z = 0, and the run sends every height as given. Returns the
    number of buildings with no terrain under them; they stay at z = 0.
    """
    names = [n for n in buildings if str(n).startswith("ctx-")]
    if not names:
        return 0
    xyz = [np.asarray(buildings[n]["coordinates"], dtype=np.float64).reshape(-1, 3) for n in names]
    moved = frame_mod.points_to_revit(frame, np.concatenate(xyz).reshape(-1)).reshape(-1, 3)
    height = sampler.z_at(moved[:, :2]) - z_offset
    outside, start = 0, 0
    for name, points in zip(names, xyz):
        mine = height[start:start + len(points)]
        start += len(points)
        if not np.isfinite(mine).any():
            outside += 1
            continue
        lifted = points.copy()
        lifted[:, 2] += float(np.nanmin(mine))
        buildings[name] = dict(buildings[name], coordinates=lifted.reshape(-1).tolist())
    return outside
