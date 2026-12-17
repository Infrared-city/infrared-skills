"""Files for the upload on the Infrared platform (``export``): free, no API call, no Rhino import.

The rules come from the skill page ``platform-byo-upload.md``:

* buildings: an OBJ in metres (``ir_dynamo.obj_export``, the same file as ``export-obj`` in
  Revit: one object ``building_model``, the terrain as ``ground_<id>``). An OBJ has no
  georeference: the user drags it to the place that the lines give. ``export geojson``
  writes the footprints with ``height_m`` instead: the platform places them, but each
  building becomes one prism;
* trees: GeoJSON Points in lon/lat with ``height`` and ``crownDiameter`` (both, or the
  platform gives every tree 8 m and 5 m);
* ground materials: GeoJSON Polygons in lon/lat with ``material``;
* weather: a copy of the EPW file.

The public buildings, trees and ground materials are not written: the platform reads them
itself. ``build`` makes the files in memory (the preview of the component), ``write`` saves them.
"""

from __future__ import annotations

import datetime
import json
import os
import re
import shutil
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np
from ir_dynamo import frame, obj_export, own_layers
from ir_dynamo import terrain as terrain_mod

FOLDER = os.path.join(os.path.expanduser("~"), "Documents", "Infrared")
LIMIT_BYTES = obj_export.PLATFORM_LIMIT_BYTES
MAX_TREES = 500  # the platform keeps 500 trees (inside the site first)
MAX_GROUND = 500  # and 500 ground polygons
TREE_HEIGHT = (1.0, 30.0)  # outside these, the platform gives the tree 8 m and 5 m
TREE_CROWN = (1.0, 20.0)
BUILDING_HEIGHT = (3.0, 200.0)  # the platform clamps a footprint height to this
# The crown shapes of the platform for the tree types of the SDK; another type is "round".
ARCHETYPE = {"conifer": "conical", "columnar": "columnar", "broadleaf": "round", "palm": "round"}
MIN_TRIANGLE_M2 = 1e-4  # a smaller triangle in plan (a wall) adds nothing to a footprint
SIMPLIFY_M = 0.01
# A curve comes as a dense polyline (8193 points for a circle of 9 m): the ground outlines are
# simplified to this, so the files stay small.
GROUND_SIMPLIFY_M = 0.05


@dataclass
class Export:
    """The files of one export. ``texts``: name -> text; ``copies``: name -> source path."""

    texts: Dict[str, str] = field(default_factory=dict)
    copies: Dict[str, str] = field(default_factory=dict)
    lines: List[str] = field(default_factory=list)


def _lonlat(site_lon: float, site_lat: float, xy: Any) -> List[List[float]]:
    return [[round(float(a), 8), round(float(b), 8)]
            for a, b in frame.points_lonlat(site_lon, site_lat, np.asarray(xy, dtype=np.float64))]


def _collection(features: List[Dict[str, Any]]) -> str:
    return json.dumps({"type": "FeatureCollection", "features": features})


def _footprints(scene: obj_export.ObjScene, site_lon: float, site_lat: float) -> Tuple[List[Dict[str, Any]], List[str]]:
    """One Polygon feature per part of each building outline, with the building height."""
    from shapely.geometry import Polygon
    from shapely.geometry.polygon import orient
    from shapely.ops import unary_union

    features: List[Dict[str, Any]] = []
    clamped, none = [], []
    for name, tri in scene.buildings.items():
        plan = [Polygon(t[:, :2]) for t in np.asarray(tri, dtype=np.float64)]
        outline = unary_union([p for p in plan if p.area >= MIN_TRIANGLE_M2]).buffer(0).simplify(SIMPLIFY_M)
        parts = [g for g in getattr(outline, "geoms", [outline]) if g.geom_type == "Polygon" and not g.is_empty]
        if not parts:
            none.append(name)
            continue
        z = np.asarray(tri)[:, :, 2]
        height = float(z.max() - z.min())  # above its own base: the platform puts it on its ground
        if not BUILDING_HEIGHT[0] <= height <= BUILDING_HEIGHT[1]:
            clamped.append("%s %.1f m" % (name, height))
        for part in parts:
            part = orient(part, 1.0)  # outer ring counter-clockwise, holes clockwise
            rings = [_lonlat(site_lon, site_lat, np.asarray(part.exterior.coords))]
            rings += [_lonlat(site_lon, site_lat, np.asarray(r.coords)) for r in part.interiors]
            features.append({"type": "Feature", "properties": {"height_m": round(height, 2)},
                             "geometry": {"type": "Polygon", "coordinates": rings}})
    lines = []
    if none:
        lines.append("Warning: %d building(s) have no outline in plan and are not in the file: %s."
                     % (len(none), ", ".join(none[:5])))
    if clamped:
        lines.append("Warning: the platform sets a footprint height to %g-%g m; these are outside: %s."
                     % (BUILDING_HEIGHT + (", ".join(clamped[:5]),)))
    return features, lines


def _trees(trees_m: Sequence[Any], site_lon: float, site_lat: float) -> Tuple[List[Dict[str, Any]], List[str]]:
    features, odd = [], 0
    for tree in trees_m:
        x, y, height, crown = tree[:4]
        height = float(height) if height else own_layers.TREE_HEIGHT_M
        crown = float(crown) if crown else own_layers.TREE_CROWN_M
        odd += not (TREE_HEIGHT[0] <= height <= TREE_HEIGHT[1] and TREE_CROWN[0] <= crown <= TREE_CROWN[1])
        props: Dict[str, Any] = {"height": round(height, 2), "crownDiameter": round(crown, 2)}
        kind = own_layers.tree_kind(tree[4] if len(tree) > 4 else None)
        if kind.get("tree-type") in ARCHETYPE:
            props["archetype"] = ARCHETYPE[kind["tree-type"]]
        if kind.get("species"):
            props["species"] = kind["species"]
        features.append({"type": "Feature", "properties": props,
                         "geometry": {"type": "Point", "coordinates": _lonlat(site_lon, site_lat, [(x, y)])[0]}})
    lines = []
    if odd:
        lines.append("Warning: %d tree(s) are not %g-%g m high with a crown of %g-%g m: the platform gives "
                     "them 8 m and 5 m." % ((odd,) + TREE_HEIGHT + TREE_CROWN))
    if len(features) > MAX_TREES:
        lines.append("Warning: %d trees; the platform keeps %d (those inside the site first)."
                     % (len(features), MAX_TREES))
    return features, lines


def _ground(ground_m: Dict[str, Sequence[Any]], site_lon: float, site_lat: float) -> Tuple[List[Dict[str, Any]], List[str]]:
    from shapely.geometry import Polygon
    from shapely.geometry.polygon import orient

    features = []
    for material, rings in sorted(ground_m.items()):
        for ring in rings:
            points = [tuple(p[:2]) for p in ring]
            if len(points) < 3:
                continue
            outline = Polygon(points).simplify(GROUND_SIMPLIFY_M, preserve_topology=True)
            if outline.is_empty or outline.geom_type != "Polygon" or outline.area <= 0.0:
                continue
            outer = _lonlat(site_lon, site_lat, np.asarray(orient(outline, 1.0).exterior.coords))
            features.append({"type": "Feature", "properties": {"material": own_layers.material_name(material)},
                             "geometry": {"type": "Polygon", "coordinates": [outer]}})
    lines = []
    if len(features) > MAX_GROUND:
        lines.append("Warning: %d ground polygons; the platform keeps %d (the later materials are cut first)."
                     % (len(features), MAX_GROUND))
    return features, lines


def build(buildings_m: Dict[str, Sequence[float]], own: Dict[str, Any], site_lon: float, site_lat: float,
          stem: str, geojson: bool = False) -> Export:
    """The files of the inputs, in memory. ValueError when there is nothing to export.

    ``buildings_m``: ``{id: flat triangles}`` in site metres (x east, y north, z up), as a run
    takes them; ``own``: ``trees_m``, ``ground_m``, ``terrain_m``, ``epw`` (``own_inputs.assemble``).
    """
    out = Export()
    trees_m, ground_m = own.get("trees_m") or [], own.get("ground_m") or {}
    terrain_m, epw = own.get("terrain_m") or {}, str(own.get("epw") or "")
    soups = {k: v for k, v in buildings_m.items() if len(terrain_mod.triangles(v))}
    if not (soups or trees_m or ground_m):
        raise ValueError("Nothing to export: connect buildings, trees or ground materials.")
    if soups:
        scene = obj_export.prepare_scene(soups, terrain_m or None)
        out.lines += scene.warnings
        if geojson:
            features, notes = _footprints(scene, site_lon, site_lat)
            out.texts[stem + "-buildings.geojson"] = _collection(features)
            out.lines.append("Buildings: %d footprint(s) with their height; the platform places them. "
                             "Each building becomes one prism (export without geojson: the exact OBJ)."
                             % len(features))
            if terrain_m:
                out.lines.append("Note: GeoJSON has no terrain: the terrain is not written.")
            out.lines += notes
        else:
            ox, oy, oz = scene.origin
            text, counts = obj_export.obj_text(scene, ["Infrared export from Rhino", "metres, x east, y north, z up"])
            out.texts[stem + "-buildings.obj"] = text
            lon, lat = frame.point_lonlat(site_lon, site_lat, ox, oy)
            out.lines.append("Buildings: OBJ, %d object(s), %d triangles%s. The file has no place on the map: "
                             "drag it to lon %.6f, lat %.6f (the middle of the buildings) before Save."
                             % (counts["objects"], counts["faces"], ", with the terrain" if scene.terrain else "",
                                lon, lat))
    if trees_m:
        features, notes = _trees(trees_m, site_lon, site_lat)
        out.texts[stem + "-trees.geojson"] = _collection(features)
        out.lines += ["Trees: %d, with height and crown diameter." % len(features)] + notes
    if ground_m:
        features, notes = _ground(ground_m, site_lon, site_lat)
        out.texts[stem + "-ground.geojson"] = _collection(features)
        counts = ", ".join("%s %d" % (m, len(r)) for m, r in sorted(ground_m.items()))
        out.lines += ["Ground materials: %d polygon(s) (%s)." % (len(features), counts)] + notes
    if epw:
        out.copies[stem + "-weather.epw"] = epw
        out.lines.append("Weather: a copy of %s." % os.path.basename(epw))
    for name, text in out.texts.items():
        size = len(text.encode("utf-8"))
        if size > LIMIT_BYTES:
            out.lines.append("Warning: %s is %.1f MB, above the platform limit of 40 MB." % (name, size / 1048576.0))
    return out


def folder_for(stem: str, now: Optional[datetime.datetime] = None) -> str:
    """``Documents\\Infrared\\<stem>-<YYYYmmdd-HHMMSS>``: a new folder for each export."""
    stamp = (now or datetime.datetime.now()).strftime("%Y%m%d-%H%M%S")
    return os.path.join(FOLDER, "%s-%s" % (stem, stamp))


def safe_stem(name: str) -> str:
    """A file-safe name for the files: the document name without its extension, or ``rhino``."""
    stem = os.path.splitext(os.path.basename(str(name or "")))[0]
    return re.sub(r"[^A-Za-z0-9_-]+", "_", stem).strip("_") or "rhino"


def write(export: Export, folder: str) -> List[str]:
    """Write the files into ``folder`` (made here); the lines of what was written."""
    os.makedirs(folder, exist_ok=True)
    for name, text in export.texts.items():
        with open(os.path.join(folder, name), "w", encoding="utf-8", newline="\n") as handle:
            handle.write(text)
    for name, source in export.copies.items():
        shutil.copyfile(source, os.path.join(folder, name))
    names = sorted(list(export.texts) + list(export.copies))
    return ["Wrote %d file(s) in %s: %s." % (len(names), folder, ", ".join(names))] + export.lines + UPLOAD_STEPS


UPLOAD_STEPS = [
    "On the platform: make a project or open its data layers, add the files, move the OBJ to its place, "
    "check the site boundary, then Save. The public buildings, trees and ground come from the platform.",
]


def preview(export: Export) -> List[str]:
    """The lines before the files are written."""
    names = sorted(list(export.texts) + list(export.copies))
    return ["Export (free): %s." % ", ".join(names)] + export.lines
