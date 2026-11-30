"""The SDK side of the Rhino 7 component, in its own Python 3.9 process. No Rhino import.

Rhino 7 has only IronPython 2.7, which cannot load the SDK. Its Grasshopper component
(``ir_rhino7``) writes what it read from Rhino into a job folder, starts the bundled
Python with ``grasshopper/rhino7_worker.py``, and draws what this module writes back.
The work is the same as in Rhino 8 and 9 (``gh``, ``gh_results``, ``core``): only the
way in and out differs.

The job folder::

    request.json   mode ("preview" or "run"), command, anchor, the item counts of
                   the buildings, trees (``own_inputs.raw_tree``), ground rings, materials
    buildings.v    float32 x, y, z of the vertices of every building, model units
    buildings.f    int32 a, b, c of the triangles, per building from 0
    progress.txt   the last progress line (written here, read by the component)
    response.json  lines, legend, tokens, message, and the meshes below
    <name>.v/.f    a mesh: per colour group float64 x, y, z (3 per triangle) and
                   int32 a, b, c, c (from 0 in each group), as Rhino's Point3d and MeshFace
    values.f64     the values of the result

``kept.pkl`` in the state folder of the component holds the last paid result, so that
a new legend or gradient colours it again without a run.
"""

from __future__ import annotations

import datetime
import json
import os
import pickle
import traceback
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

from ir_dynamo import command as command_line
from ir_dynamo import command_help, summary

from . import core, gh, gh_results, layer_shapes, own_inputs, rhino_doc, shapes
from .site import model_to_site_m, site_from_anchor

KEPT = "kept.pkl"


def read_buildings(job: str, items: List[Dict[str, Any]]) -> Dict[str, List[float]]:
    """``{name: flat x, y, z of each triangle}`` in model units, from ``buildings.v/.f``."""
    if not items:
        return {}
    xyz = np.fromfile(os.path.join(job, "buildings.v"), dtype="<f4").astype(np.float64).reshape(-1, 3)
    faces = np.fromfile(os.path.join(job, "buildings.f"), dtype="<i4").reshape(-1, 3)
    out: Dict[str, List[float]] = {}
    v0 = f0 = 0
    for item in items:
        nv, nf = int(item["nv"]), int(item["nf"])
        if nf:
            out[str(item["name"])] = xyz[v0:v0 + nv][faces[f0:f0 + nf]].reshape(-1).tolist()
        v0, f0 = v0 + nv, f0 + nf
    return out


def write_mesh(job: str, name: str, tri: Optional[np.ndarray], rgb: Optional[np.ndarray]) -> Optional[Dict[str, Any]]:
    """Write ``(n, 3, 3)`` model triangles with ``(n, 3)`` colours; the description for the component."""
    if tri is None or not len(tri):
        return None
    tri = np.asarray(tri, dtype=np.float64).reshape(-1, 3, 3)
    colour = np.asarray(rgb, dtype=np.int64).reshape(-1, 3)
    key = (colour[:, 0] << 16) | (colour[:, 1] << 8) | colour[:, 2]
    order = np.argsort(key, kind="stable")
    values, counts = np.unique(key[order], return_counts=True)
    vertices = tri[order].reshape(-1, 3).astype("<f8")
    faces = np.concatenate([_faces(int(n)) for n in counts]) if len(counts) else np.zeros((0, 4), "<i4")
    vertices.tofile(os.path.join(job, name + ".v"))
    faces.astype("<i4").tofile(os.path.join(job, name + ".f"))
    groups = [[int(v >> 16) & 255, int(v >> 8) & 255, int(v) & 255, int(n)] for v, n in zip(values, counts)]
    return {"v": name + ".v", "f": name + ".f", "groups": groups}


def _faces(n: int) -> np.ndarray:
    first = np.arange(0, 3 * n, 3, dtype=np.int32)
    return np.stack([first, first + 1, first + 2, first + 2], axis=1)  # D == C: a triangle


def _layers(job: str, holder: Optional[Dict[str, Any]], response: Dict[str, Any]) -> None:
    """The trees mesh and the ground rings (drawn by the component) of a preview or result."""
    layers = (holder or {}).get("layers")
    if not layers:
        return
    tri, rgb = layer_shapes.tree_triangles(layers["trees"], layers["unit"])
    response["trees"] = write_mesh(job, "trees", tri, rgb)
    response["ground"] = {
        m: {"rgb": list(layer_shapes.MATERIAL_RGB.get(m, (200, 200, 200))),
            "polygons": [[np.asarray(r).tolist() for r in rings] for rings in polygons]}
        for m, polygons in layers["ground"].items()
    }
    response["lift"] = 0.01 * layers["unit"]  # 1 cm per material, as in Rhino 8 and 9


def _context(job: str, tri: Optional[np.ndarray], response: Dict[str, Any]) -> None:
    if tri is not None and len(tri):
        response["context"] = write_mesh(job, "context", tri, layer_shapes.lit_grey(tri, rhino_doc.CONTEXT_GREY))


def _load_kept(state: str) -> Optional[Dict[str, Any]]:
    try:
        with open(os.path.join(state, KEPT), "rb") as handle:
            return pickle.load(handle)
    except Exception:
        return None  # none yet, or of an older version: a run makes it again


def _save_kept(state: str, kept: Dict[str, Any]) -> None:
    os.makedirs(state, exist_ok=True)
    plain = {k: v for k, v in kept.items() if k not in ("meshes", "context_mesh", "trees_mesh", "ground_meshes")}
    path = os.path.join(state, KEPT)
    with open(path + ".tmp", "wb") as handle:
        pickle.dump(plain, handle)
    os.replace(path + ".tmp", path)


def _results(job: str, kept: Dict[str, Any], response: Dict[str, Any]) -> None:
    response["meshes"] = [m for m in (write_mesh(job, "result-%d" % i, tri, rgb)
                                      for i, (tri, rgb) in enumerate(kept["tris"])) if m]
    np.asarray(kept["values"], dtype="<f8").tofile(os.path.join(job, "values.f64"))
    response["values"] = {"file": "values.f64", "count": len(kept["values"])}
    response["legend"] = kept["legend"]
    bar = kept.get("legend_bar") or {}
    response["legend_bar"] = write_mesh(job, "legend", bar.get("tri"), bar.get("rgb"))
    response["legend_texts"] = [list(t) for t in bar.get("texts", [])]
    response["legend_size"] = float(bar.get("size", 1.0))
    _context(job, kept.get("context"), response)
    _layers(job, kept, response)


def prepare(request: Dict[str, Any], job: str) -> Tuple[Any, Any, Any, Any, List[str]]:
    """``(cmd, site, buildings_m, own, notes)``; ValueError with the line to show."""
    text = str(request.get("command") or "").strip()
    cmd = shapes.with_look(command_line.parse(text), text)
    anchor = request.get("anchor") or {}
    site = site_from_anchor(
        float(anchor.get("unit_m", 1.0)), bool(anchor.get("is_set")), float(anchor.get("lon", 0.0)),
        float(anchor.get("lat", 0.0)), tuple(anchor.get("north", (0.0, 1.0))), tuple(anchor.get("base", (0, 0, 0))),
        float(cmd.lat) if cmd.lat else None, float(cmd.lon) if cmd.lon else None,
    )
    buildings = read_buildings(job, request.get("buildings") or [])
    if not buildings:
        raise ValueError("connect solids or meshes to the input geometry (it holds %s)."
                         % request.get("describe", "nothing"))
    tree_list, trees_skipped = own_inputs.trees_from_raw(request.get("trees") or [], site)
    ground_m, ground_skipped = own_inputs.ground_from_rings(
        request.get("ground") or [], request.get("materials") or [], site
    )
    own = {"trees_m": tree_list, "ground_m": ground_m}
    buildings_m = {k: model_to_site_m(v, site).tolist() for k, v in buildings.items()}
    skipped = int(request.get("skipped", 0))
    notes = ["Left out %d input(s) of geometry: not a solid or mesh." % skipped] if skipped else []
    if trees_skipped:
        notes.append("Left out %d input(s) of trees: not a point, circle, solid or mesh." % trees_skipped)
    if ground_skipped:
        notes.append("Left out %d input(s) of ground: no closed outline that is not vertical." % ground_skipped)
    return cmd, site, buildings_m, own, notes


def handle(request: Dict[str, Any], job: str, state: str) -> Dict[str, Any]:
    """One job: the response (also written as ``response.json`` by ``main``)."""
    text = str(request.get("command") or "").strip()
    response: Dict[str, Any] = {"lines": [], "legend": [], "tokens": 0, "message": ""}
    try:
        cmd = command_line.parse(text)
    except ValueError as error:
        return dict(response, lines=["Command error: %s" % error], message="error")
    if cmd.action == "help":
        return dict(response, lines=command_help.help_lines())
    if cmd.action != "analysis":
        return dict(response, lines=["%s is not in the Grasshopper version yet." % cmd.action])

    from ir_dynamo import env

    env.setup()
    try:
        cmd, site, buildings_m, own, notes = prepare(request, job)
    except ValueError as error:
        return dict(response, lines=["Command: %s" % cmd.text, "Error: %s" % error], message="error")
    key = gh._key(buildings_m, site, shapes.without_look(cmd).text, own)

    def say(line: str) -> None:
        try:
            with open(os.path.join(job, "progress.txt"), "w", encoding="utf-8") as handle:
                handle.write(line)
        except OSError:
            pass

    if request.get("mode") != "run":
        lines, outs = core.analyse(cmd, buildings_m, site, say=say, **own)
        preview = {"layers": gh_results.layers_model(outs, site)}
        response["tokens"] = sum(int(o.get("tokens", 0)) for o in outs.values())
        response["lines"] = core.finish(cmd, lines) + gh_results.layer_lines(preview) + notes
        response["message"] = "preview: %d tokens" % response["tokens"]
        _context(job, gh_results.context_model(outs, site), response)
        _layers(job, preview, response)
        return response

    kept = _load_kept(state)
    if kept and kept.get("base") == shapes.without_look(cmd) and kept.get("key") == key:
        # Only the legend or the gradient changed: colour the kept result again, free.
        notes = gh_results.colour(kept, cmd, site) + ["Coloured again with legend %s%s: free, no run." % (
            cmd.legend, " gradient" if cmd.gradient else "")] + notes
        kept["lines"] = [line for line in kept.get("lines", []) if not line.startswith("Coloured again")]
    else:
        kept = {"key": key, "text": cmd.text, "base": shapes.without_look(cmd), "results": [],
                "tris": [], "values": [], "legend": [], "context": None}
        lines, outs = core.analyse(cmd, buildings_m, site, say=say, **own)
        kept["context"] = gh_results.context_model(outs, site)
        kept["layers"] = gh_results.layers_model(outs, site)
        for surface, out in outs.items():
            if out.get("ran"):
                kept["results"].append((surface, out["result"], out["analysis_type"], out["unit"]))
                lines += summary.value_lines(out["result"], surface, out["unit"])
        lines += gh_results.colour(kept, cmd, site)
        stamp = datetime.datetime.now().strftime("%Y-%m-%d %H.%M")
        kept["lines"] = core.finish(cmd, lines) + ["Run: %s" % stamp]
    _save_kept(state, kept)
    _results(job, kept, response)
    response["lines"] = kept["lines"] + gh_results.layer_lines(kept) + notes
    response["message"] = "done"
    response["text"] = cmd.text
    return response


def main(job: str, state: str) -> int:
    """Read ``request.json`` of ``job``, write ``response.json``. 0, or 1 after an error."""
    code = 0
    try:
        with open(os.path.join(job, "request.json"), encoding="utf-8") as handle:
            request = json.load(handle)
        response = handle_logged(request, job, state)
    except Exception:
        response = {"lines": ["Error: the Infrared worker failed.", traceback.format_exc()],
                    "legend": [], "tokens": 0, "message": "error"}
        code = 1
    with open(os.path.join(job, "response.json.tmp"), "w", encoding="utf-8") as handle:
        json.dump(response, handle)
    os.replace(os.path.join(job, "response.json.tmp"), os.path.join(job, "response.json"))
    return code


def handle_logged(request: Dict[str, Any], job: str, state: str) -> Dict[str, Any]:
    """``handle``, with its lines in the log of the Rhino function (``[gh7]`` in front)."""
    from . import entry

    try:
        response = handle(request, job, state)
    except Exception:
        entry._write("=== %s [gh7]\nUnexpected error:\n%s\n" % (_stamp(), traceback.format_exc()))
        raise
    entry._write("=== %s [gh7] %s\n%s\n" % (_stamp(), request.get("mode", "preview"), "\n".join(response["lines"])))
    response["flags"] = flags(response["lines"])
    return response


def flags(lines: List[str]) -> List[List[str]]:
    """``[[level, line], ...]``: the error and warning balloons of the component, as ``gh._message``."""
    out = []
    for line in lines:
        if line.startswith("Command error") or line.startswith("  Error") or line.startswith("Error"):
            out.append(["error", line.strip()])
        elif summary.is_warning(line) and not line.startswith("Warnings ("):
            out.append(["warning", line.strip()])
    return out


def _stamp() -> str:
    return datetime.datetime.now().isoformat(timespec="seconds")
