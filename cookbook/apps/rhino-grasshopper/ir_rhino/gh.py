"""The Grasshopper component: geometry and a command in; mesh, context, values, legend, log out.

The ``.gh`` file holds one Python 3 Script component that calls::

    out = gh.solve(ghenv, geometry, command, trees, ground, material, more)

Inputs: ``geometry`` (List Access, Breps or Meshes: the SDK ``buildings``), ``command``
(Item Access, text). The surroundings come from the word ``context`` (the public
buildings). Optional, see ``own_inputs``: ``trees`` (points, circles or solids) with
``tree_height``, ``tree_crown`` and ``tree_type``; ``terrain`` (surfaces or meshes);
``gnd_asphalt`` ... ``gnd_water`` (closed curves, surfaces or meshes), or ``ground`` with
``material``; ``epw`` (the path of an own weather file). ``more`` holds them by name.
Outputs: ``mesh``, ``context``, ``values``, ``legend``, ``log``, ``vegetation`` (the trees
sent, one mesh), ``materials`` (the ground materials sent, one coloured mesh per material),
and the colour scale beside the result: ``legend_bar`` (a mesh), ``legend_at``,
``legend_tags`` and ``legend_size`` for a Text Tag 3D component (``legend_outputs``).

What starts a paid run (pure rules, tested: ``decide`` and ``ir_rhino7.rules``):

* the input ``run`` (a Button): one press, one run. Otherwise the component shows a free
  preview, or the kept result when there is one of exactly these inputs;
* or, without it, the input ``preview`` (a Boolean Toggle): True = the free preview,
  False = run. It replaces the word ``run`` of the command;
* or, without both, the word ``run`` of the command. In these two, a paid run starts only
  when the command text CHANGES to one with ``run``: never by new geometry or a slider.

Opening a file never starts a run. A paid result is saved on disk (``saved``): the same
inputs show it again for free, also after Rhino was closed.

The run and the preview work in a background thread (network and numpy only). When one
is done, the component is solved again and shows it. A command typed meanwhile is read
then (a solve that waits does not count as seen).
"""

from __future__ import annotations

import datetime
import hashlib
import os
import traceback
from dataclasses import replace
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

from ir_dynamo import command as command_line
from ir_dynamo import summary
from ir_rhino7.rules import (
    BUTTON, decide_button, decide_export, for_toggle, preview_input, run_input, same_document, to_run_hint,
    with_preview,
)

from . import gh_export, gh_inputs, gh_results, help_text, own_inputs, rhino_doc, saved, shapes
from .site import Site

STATE_KEY = "infrared-gh-v1"  # change it when the kept state changes shape


def decide(seen: Optional[str], text: str, paid: bool, running: bool) -> str:
    """What one solve does: "wait", "preview", "run", "show" or "blocked".

    ``seen``: the command text of the last solve of this component, None for the
    first solve since the file opened (or since the component was placed).
    """
    if running:
        return "wait"
    if not paid:
        return "preview"
    if seen is None:
        return "blocked"  # a file saved with "run" in its command must not pay on opening
    if seen != text:
        return "run"
    return "show"


def _state(component: Any) -> Dict[str, Any]:
    import scriptcontext as sc  # type: ignore

    key = "%s:%s" % (STATE_KEY, component.InstanceGuid)
    if key not in sc.sticky:
        sc.sticky[key] = {}
    return sc.sticky[key]


def _key(buildings: Dict[str, List[float]], site: Site, text: str, own: Any = None) -> str:
    """The key of one set of inputs: the same key, the same result (``saved`` files use it too)."""
    digest = hashlib.sha1(text.encode("utf-8"))
    own = dict(own or {})
    terrain, epw = own.pop("terrain_m", None) or {}, own.get("epw")
    digest.update(repr(sorted(own.items())).encode("utf-8"))  # trees and ground: plain tuples and dicts
    digest.update(_sdk_version().encode("utf-8"))  # a new SDK can give another result
    if epw:
        digest.update(repr((os.path.getsize(epw), os.path.getmtime(epw))).encode("utf-8"))
    digest.update(repr((site.lon, site.lat, site.north_rad, site.base, site.unit_m)).encode("utf-8"))
    for soups in (buildings, terrain):
        for name in sorted(soups):
            digest.update(name.encode("utf-8"))
            digest.update(np.asarray(soups[name], dtype=np.float64).round(4).tobytes())
    return digest.hexdigest()


def _sdk_version() -> str:
    import infrared_sdk

    return str(getattr(infrared_sdk, "__version__", ""))


def _message(component: Any, text: str, lines: List[str]) -> None:
    import Grasshopper  # type: ignore

    component.Message = text
    level = Grasshopper.Kernel.GH_RuntimeMessageLevel
    for line in lines:
        if line.startswith("Command error") or line.startswith("  Error") or line.startswith("Error"):
            component.AddRuntimeMessage(level.Error, line.strip())
        elif summary.is_warning(line) and not line.startswith("Warnings ("):
            component.AddRuntimeMessage(level.Warning, line.strip())
        elif summary.is_note(line):
            component.AddRuntimeMessage(level.Remark, line.strip())


def _log(lines: List[str]) -> None:
    """The lines of one solve, in the log of the Rhino function (``[gh]`` in front)."""
    from . import entry

    stamp = datetime.datetime.now().isoformat(timespec="seconds")
    entry._write("=== %s [gh]\n%s\n" % (stamp, "\n".join(str(x) for x in lines)))


def solve(ghenv: Any, geometry: Any, command: Any, trees: Any = None, ground: Any = None,
          material: Any = None, more: Optional[Dict[str, Any]] = None) -> Tuple[Any, ...]:
    """One solve: ``(mesh, context, values, legend, log, vegetation, materials)``. Logged."""
    try:
        out = _solve(ghenv, geometry, command, trees, ground, material, more or {})
    except Exception:
        _log(["Unexpected error:", traceback.format_exc()])
        raise
    out = tuple(out) + (None, [])[len(out) - 5:]  # the early returns have no trees and ground
    _log(out[4] + ["(mesh: %s, context: %s, values: %d, trees: %s, materials: %d)" % (
        "yes" if out[0] else "no", "yes" if out[1] is not None else "no", len(out[2]),
        "yes" if out[5] is not None else "no", len(out[6]))])
    # A component of the earlier code has 5 or 7 outputs and unpacks that many values: give it
    # those, so it keeps working until its code is updated.
    names = [p.Name for p in ghenv.Component.Params.Output]
    if "vegetation" not in names:
        return out[:5]
    if "legend_bar" not in names:
        return out
    hide_preview(ghenv.Component, "legend_at")
    kept = _state(ghenv.Component).get("result") or {}
    return out + legend_outputs(kept.get("legend_bar") if out[0] else None)


def hide_preview(component: Any, name: str) -> None:
    """No preview for the output ``name``: the planes of ``legend_at`` would draw a grid over
    the tags (``HideParameter`` of the Grasshopper SDK sets the same flag)."""
    for p in component.Params.Output:
        if p.Name == name and not getattr(p, "Hidden", True):
            try:
                p.Hidden = True
            except Exception:
                pass  # a preview that cannot be hidden must not stop the solve


def legend_outputs(bar: Optional[Dict[str, Any]]) -> Tuple[Any, List[Any], List[str], float]:
    """``(legend_bar, legend_at, legend_tags, legend_size)``: the colour bar beside the result
    (a mesh) and its tags for a Text Tag 3D component (planes, texts, the text height).

    A tag's place is a plane parallel to the world XY plane (x east, y north), not a point,
    so the text reads in the Top view, whatever plane a point would give."""
    import Rhino  # type: ignore

    if not bar or not bar.get("texts"):
        return None, [], [], 1.0
    if "mesh" not in bar:  # made once, on the UI thread
        bar["mesh"] = rhino_doc._mesh(np.asarray(bar["tri"]), np.asarray(bar["rgb"]))
    g = Rhino.Geometry
    at = [g.Plane(g.Point3d(x, y, z), g.Vector3d.XAxis, g.Vector3d.YAxis) for x, y, z, _ in bar["texts"]]
    return bar["mesh"], at, [t[3] for t in bar["texts"]], float(bar["size"])


def _nothing(component: Any, message: str, lines: List[str]) -> Tuple[Any, ...]:
    _message(component, message, lines)
    return None, None, [], [], lines


def _kept_out(kept: Optional[Dict[str, Any]], lines: List[str]) -> Tuple[Any, ...]:
    """The outputs of a kept result (empty without one)."""
    meshes, context = gh_results.meshes(kept)
    trees_mesh, ground = gh_results.layer_meshes(kept)
    return (meshes, context, (kept or {}).get("values", []), (kept or {}).get("legend", []), lines, trees_mesh,
            ground)


def _show_last(component: Any, state: Dict[str, Any], cmd: Any, text: str) -> Tuple[Any, ...]:
    """The last paid result of any component, read from its file. Free."""
    path = saved.newest()
    look = cmd if set(text.lower().split()) & {"legend", "gradient"} else None
    if state.get("last") != (path, cmd.text):
        state["last"] = (path, cmd.text)
        state["last_kept"] = gh_results.restore(path, look)
    kept = state.get("last_kept")
    if not kept:
        return _nothing(component, "no result", ["There is no saved result in %s yet." % saved.FOLDER])
    state["result"] = kept
    out = _kept_out(kept, [])
    _message(component, "done", kept["lines"])
    return out[:4] + (kept["lines"] + gh_results.layer_lines(kept),) + out[5:]


def _solve(ghenv: Any, geometry: Any, command: Any, trees: Any, ground: Any, material: Any,
           more: Dict[str, Any]) -> Tuple[Any, ...]:
    component = ghenv.Component
    state = _state(component)
    same_document(component, state)
    pressed = run_input(component)
    button = pressed is not None
    was, state["pressed"] = state.get("pressed"), pressed
    toggle = BUTTON if button else preview_input(component)
    text = with_preview(str(command or "").strip(), True if button else toggle)
    seen = None if button else state.get("seen")  # set only by a solve that reaches decide, see below
    if not text:
        return _nothing(component, "", ["The command is empty. For example: svf"] + help_text.help_lines())
    try:
        cmd = command_line.parse(text)
    except ValueError as error:
        return _nothing(component, "error", ["Command error: %s" % error])
    if cmd.action == "help":
        return None, None, [], [], help_text.help_lines()
    if cmd.action not in ("analysis", "show-last", "export-obj"):
        return None, None, [], [], ["%s is not in the Grasshopper version yet." % cmd.action]

    from ir_dynamo import env

    env.setup()
    if cmd.action == "show-last":
        state["seen"] = None
        return _show_last(component, state, cmd, text)
    cmd = shapes.with_look(cmd, text)
    doc = rhino_doc.active_doc()
    head = ["Command: %s" % cmd.text]
    try:
        site = rhino_doc.read_site(doc, float(cmd.lat) if cmd.lat else None, float(cmd.lon) if cmd.lon else None)
    except ValueError as error:
        return _nothing(component, "no location", head + ["Error: %s" % error])
    raw = gh_inputs.read(doc, geometry, trees, ground, material, more)
    if cmd.action == "export-obj":  # files for the platform upload: free, written by a press of run
        write = decide_export(button, was, pressed, seen, text, cmd.paid)
        if not button:
            state["seen"] = text
        message, lines = gh_export.solve(state, cmd, raw, site, write, gh_export.document_name(component), toggle)
        return _nothing(component, message, lines)
    if not raw["buildings"] and not cmd.radius:
        return _nothing(component, "no geometry", head + [own_inputs.NO_GEOMETRY % raw["describe"]])
    try:
        buildings_m, own, notes = own_inputs.assemble(raw, site)
    except ValueError as error:
        return _nothing(component, "input error", head + ["Error: %s" % error])
    key = _key(buildings_m, site, gh_results.base_of(cmd), own)  # the legend changes no result

    # A result of exactly these inputs: the last one, or one that was saved earlier.
    kept = state.get("result")
    running = bool(state.get("running"))
    if not running and not gh_results.matches(kept, cmd, key):
        found = gh_results.restore(saved.find(key), cmd)
        if gh_results.matches(found, cmd, key):
            kept = state["result"] = found
    same = gh_results.matches(kept, cmd, key)
    complete = same and gh_results.reusable(kept)

    # A solve stopped by an error above (no geometry, no location), or one that waits for a
    # run or a preview, does not count as seen: "run" typed before the geometry is connected,
    # or during a preview, then runs when the component can.
    if button:
        rising = bool(pressed) and was is False
        if running and rising and state.get("job") == "preview":
            state["queued"] = key  # pressed during the free preview: the run starts after it
        elif not running and state.pop("queued", None) == key:
            was, pressed = False, True
        action = decide_button(was, pressed, running, same, complete)
        cmd = replace(cmd, paid=action in ("run", "show"))
        state["seen"] = None  # the button taken away later: the word run in the command must not pay
    else:
        action = decide(seen, text, cmd.paid, running)
        if action != "wait":
            state["seen"] = text
        if action == "run" and complete:
            action = "show"
    if action == "wait":
        _message(component, "running...", [])
        return _kept_out(kept, ["Running: %s. %s" % (state.get("running_text", ""), state.get("progress", "")),
                                "The result comes here when it is done; Rhino stays usable."])
    if action == "run":
        state.update(running=True, job="run", running_text=cmd.text, progress="starting")
        gh_results.thread(gh_results.work, state, cmd, buildings_m, own, site, key, component)
        _message(component, "running...", [])
        out = _kept_out(kept, ["Command: %s" % cmd.text, "Running in the background..."])
        return out[:2] + ([], []) + out[4:]
    if action in ("show", "blocked"):
        if same and kept["results"] and kept.get("text") != cmd.text:
            # Only the legend or the gradient changed: colour the kept result again, free.
            notes += gh_results.colour(kept, cmd, site) + ["Coloured again with legend %s%s: free, no run." % (
                cmd.legend, " gradient" if cmd.gradient else "")]
        lines = list((kept or {}).get("lines") or ["Command: %s" % cmd.text])
        if same:
            if complete:
                notes.append(gh_results.kept_note(kept))
        elif action == "blocked":
            lines.append("Not run: the file was opened %s. %s" % (
                "with preview False" if toggle is not None else "with run in the command", to_run_hint(toggle)))
        elif not kept or kept.get("text") != cmd.text:  # kept: the normalised text
            lines.append("Not run: this command has no result yet. " + to_run_hint(toggle))
        else:
            lines.append("Warning: the geometry or the location changed after this run; the result is of "
                         "the earlier one. " + to_run_hint(toggle))
        _message(component, "done" if kept else "not run", lines)
        out = _kept_out(kept, [])
        return out[:4] + (lines + gh_results.layer_lines(kept) + notes,) + out[5:]

    # preview: free, once per geometry and command, in the background
    if state.get("preview_key") != key:
        state.update(running=True, job="preview", running_text="%s (free preview)" % cmd.text, progress="starting")
        gh_results.thread(gh_results.preview_work, state, cmd, buildings_m, own, site, key, component)
        _message(component, "preview...", [])
        return None, None, [], [], ["Command: %s" % cmd.text, "Free preview in the background..."], None, []
    preview = state["preview"]
    if "context_mesh" not in preview:
        preview["context_mesh"] = gh_results.context_mesh(preview["context"])
    trees_mesh, ground_meshes = gh_results.layer_meshes(preview)
    _message(component, "preview: %d tokens" % preview["tokens"], preview["lines"])
    lines = for_toggle(preview["lines"], toggle)
    return (None, preview["context_mesh"], [], [], lines + gh_results.layer_lines(preview) + notes,
            trees_mesh, ground_meshes)
