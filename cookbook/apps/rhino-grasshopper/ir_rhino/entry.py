"""The one function to call in Rhino: a command line in, the lines of the log out.

    from ir_rhino import entry
    print("\\n".join(entry.run("svf run")))

The Rhino 9 AI panel calls it through ``run_python``; the ScriptEditor the same
way. Each call is one press of Run: ``run`` in the command pays tokens.
Order: the command -> the objects -> the site -> ``ir_dynamo`` (preview or run)
-> a coloured mesh on the layer ``Infrared``. A paid result is also saved (``saved``: a
CSV of the values and a file that ``show-last`` draws again for free).
"""

from __future__ import annotations

import datetime
import os
import time
import traceback
from typing import Any, Dict, Iterable, List, Optional

from ir_dynamo import command as command_line

from . import core, gh, gh_results, help_text, platform_files, rhino_doc, saved, shapes
from .site import model_to_site_m, site_m_to_model

LOG_FILE = os.path.join(os.path.expanduser("~"), ".infrared", "rhino-runs.log")
NOT_YET = ("clear", "select", "set-key")
_START = [0.0]


def _write(text: str) -> None:
    try:
        os.makedirs(os.path.dirname(LOG_FILE), exist_ok=True)
        with open(LOG_FILE, "a", encoding="utf-8") as handle:
            handle.write(text)
    except OSError:
        pass  # a log that cannot be written must not stop the run


def _progress(text: str) -> None:
    stamp = datetime.datetime.now().strftime("%H:%M:%S")
    _write("  ... %s +%.1f s: %s\n" % (stamp, time.time() - _START[0], text))


def run(command: Any = "", objects: Optional[Iterable[Any]] = None, doc: Any = None) -> List[str]:
    """Run one command line on ``objects`` (default: the selected objects).

    Errors you can fix are lines, not exceptions. The lines (or the traceback)
    also go to ``~/.infrared/rhino-runs.log``.
    """
    _START[0] = time.time()
    _progress("run started")
    try:
        lines = _run(command, objects, doc)
    except Exception:
        _write("=== %s\nUnexpected error:\n%s\n" % (datetime.datetime.now().isoformat(timespec="seconds"),
                                                   traceback.format_exc()))
        raise
    _write("=== %s\n%s\n" % (datetime.datetime.now().isoformat(timespec="seconds"), "\n".join(lines)))
    return lines


def _run(command: Any, objects: Optional[Iterable[Any]], doc: Any) -> List[str]:
    text = str(command or "").strip()
    if not text:
        return ["The command is empty. For example: svf"] + help_text.help_lines()
    try:
        cmd = command_line.parse(text)
    except ValueError as error:
        return ["Command error: %s" % error, "Command: %s" % text]
    if cmd.action == "help":
        return help_text.help_lines()
    cmd = shapes.with_look(cmd, text)
    if cmd.action in NOT_YET:
        return ["Command: %s" % cmd.text, "%s is not in the Rhino version yet." % cmd.action]
    _progress("command: %s" % cmd.text)
    try:
        doc = doc or rhino_doc.active_doc()
        if cmd.action == "show-last":
            lines = _show_last(cmd, text, doc)
        elif cmd.action == "export-obj":
            lines = _export(cmd, objects, doc)
        else:
            lines = _analysis(cmd, objects, doc)
    except (ValueError, RuntimeError, OSError) as error:
        lines = ["Error: %s" % error]
    return core.finish(cmd, lines)


def _analysis(cmd: Any, objects: Optional[Iterable[Any]], doc: Any) -> List[str]:
    from ir_dynamo import env

    env.setup()
    lat = float(cmd.lat) if cmd.lat else None
    lon = float(cmd.lon) if cmd.lon else None
    site = rhino_doc.read_site(doc, lat, lon)
    buildings, notes = rhino_doc.collect(doc, objects, cmd.scope)
    if not buildings and not cmd.radius:
        return notes + [
            "No building geometry found. Select the buildings (solids, polysurfaces, meshes) "
            "and run again, or add the word model to analyse every object. Without own buildings: "
            "svf lat 48.2085 lon 16.3721 radius 300."
        ]

    def to_site(soups: dict) -> dict:
        return {k: model_to_site_m(v, site).tolist() for k, v in soups.items()}

    _progress("geometry read: %d building object(s)" % len(buildings))
    buildings_m = to_site(buildings)
    key = gh._key(buildings_m, site, gh_results.base_of(cmd))
    if cmd.paid:
        kept = gh_results.restore(saved.find(key), cmd)
        if gh_results.matches(kept, cmd, key) and gh_results.reusable(kept):
            return kept["lines"][1:] + kept["legend"] + [gh_results.kept_note(kept)] + _draw(doc, kept)
    lines, outs = core.analyse(cmd, buildings_m, site, say=_progress)
    lines += [] if cmd.radius and not buildings else notes
    stamp = datetime.datetime.now().strftime("%Y-%m-%d %H.%M")
    context = next((o["context_m"] for o in outs.values() if o.get("context_m")), {})
    if context:  # drawn in the free preview too: the user sees the city before paying
        _progress("drawing %d public buildings" % len(context))
        model = {k: site_m_to_model(v, site).tolist() for k, v in context.items()}
        context_id, count = rhino_doc.add_context(doc, model, "%s (%s)" % (cmd.text, stamp))
        lines.append("Drew %d public building(s) of context in grey on the layer %s::%s (object %s)."
                     % (count, rhino_doc.LAYER, rhino_doc.CONTEXT_LAYER, context_id))
    if any(out.get("ran") for out in outs.values()):
        kept = gh_results.keep(cmd, outs, lines, site, key)  # saved before it is drawn
        return kept["lines"][1:] + kept["legend"] + _draw(doc, kept)
    return lines


def _export(cmd: Any, objects: Optional[Iterable[Any]], doc: Any) -> List[str]:
    """Write the buildings as files for the platform upload (``platform_files``). Free, no key."""
    from ir_dynamo import env

    env.setup()  # the SDK gives the longitude and latitude
    site = rhino_doc.read_site(doc, float(cmd.lat) if cmd.lat else None, float(cmd.lon) if cmd.lon else None)
    buildings, notes = rhino_doc.collect(doc, objects, cmd.scope)
    if not buildings:
        return notes + ["No building geometry found. Select the buildings (solids, polysurfaces, meshes), "
                        "or add the word model to export every object."]
    if cmd.export_all:
        notes.append("Note: all is for the Revit categories; Rhino writes every object it is given.")
    buildings_m = {k: model_to_site_m(v, site).tolist() for k, v in buildings.items()}
    stem = platform_files.safe_stem(getattr(doc, "Path", "") or getattr(doc, "Name", "") or "")
    export = platform_files.build(buildings_m, {}, site.lon, site.lat, stem, cmd.export_format == "geojson")
    return [core.rhino_words(line) for line in platform_files.write(export, platform_files.folder_for(stem))] + notes


def _draw(doc: Any, kept: Dict[str, Any]) -> List[str]:
    """Add the kept results as meshes; the lines. A mesh that fails keeps the others."""
    lines = []
    stamp = datetime.datetime.now().strftime("%Y-%m-%d %H.%M")
    for (surface, _, analysis_type, _), (tri, rgb) in zip(kept["results"], kept["tris"]):
        info = {"command": kept["text"]}
        if kept.get("file"):
            info["values"] = "%s-%s.csv" % (kept["file"][:-len(saved.ENDING)], surface)
        _progress("%s: drawing %d triangles" % (surface, len(tri)))
        try:
            new_id = rhino_doc.add_result(doc, tri, rgb, surface, "%s (%s)" % (kept["text"], stamp), info)
        except RuntimeError as error:  # keep the paid lines and the other target
            lines.append("Error on %s: %s" % (surface, error))
            continue
        lines.append("Drew %s on %s: %d triangles, layer %s, object %s. Use a Shaded or Rendered view."
                     % (analysis_type, surface, len(tri), rhino_doc.LAYER, new_id))
    return lines


def _show_last(cmd: Any, text: str, doc: Any) -> List[str]:
    """Draw the last saved result again. Free."""
    look = cmd if set(text.lower().split()) & {"legend", "gradient"} else None
    kept = gh_results.restore(saved.newest(), look)
    if not kept:
        return ["There is no saved result in %s yet." % saved.FOLDER]
    return ["Result of: " + kept["text"]] + kept["lines"][1:] + kept["legend"] + _draw(doc, kept)
