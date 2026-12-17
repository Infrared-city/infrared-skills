# -*- coding: utf-8 -*-
"""The solve of the Rhino 7 component: decide, start the worker, collect its answer (IronPython 2.7)."""

import json
import os
import shutil

from . import draw, read
from .rules import (BUTTON, decide, decide_button, for_toggle, is_paid, libs_folder, preview_input, run_input,
                    same_document, to_run_hint, with_preview)

STATE_KEY = "infrared-gh7-v1"  # change it when the kept state changes shape
POLL_MS = 500


def _state(component):
    import scriptcontext as sc  # noqa

    key = "%s:%s" % (STATE_KEY, component.InstanceGuid)
    if key not in sc.sticky:
        sc.sticky[key] = {}
    return sc.sticky[key]


def _jobs_root(component):
    return os.path.join(os.environ.get("LOCALAPPDATA") or os.path.expanduser("~"), "Infrared",
                        "rhino-grasshopper", "rhino7-jobs", str(component.InstanceGuid))


def _start(component, state, mode, text, request, job):
    """Start the worker on ``job`` (``request.json`` and the geometry files already there)."""
    from System.Diagnostics import Process, ProcessStartInfo  # noqa

    python = os.path.join(libs_folder(), "python", "python.exe")
    script = os.path.join(libs_folder(), "grasshopper", "rhino7_worker.py")
    if not os.path.isfile(python):
        raise RuntimeError("The bundled Python is not in %s. Unzip the Infrared zip for Rhino 7 into %s."
                           % (python, libs_folder()))
    with open(os.path.join(job, "request.json"), "w") as handle:
        json.dump(dict(request, mode=mode), handle)
    info = ProcessStartInfo(python, '-I "%s" "%s" "%s"' % (script, job, _jobs_root(component)))
    info.UseShellExecute = False
    info.CreateNoWindow = True
    state.update(proc=Process.Start(info), job=job, job_mode=mode, job_key=request["key"], running=True,
                 running_text=text + (" (free preview)" if mode == "preview" else ""))
    _poll_later(component)


def _document_name(component):
    """The file of the Grasshopper document (or its name before it is saved): the name of an export."""
    try:
        doc = component.OnPingDocument()
        return str(doc.FilePath or doc.DisplayName or "")
    except Exception:
        return ""


def _poll_later(component):
    import Grasshopper  # noqa

    doc = component.OnPingDocument()
    if doc is None:
        return

    def again(document):
        component.ExpireSolution(False)

    doc.ScheduleSolution(POLL_MS, Grasshopper.Kernel.GH_Document.GH_ScheduleDelegate(again))


def _collect(state, tolerance):
    """The answer of an ended worker, as Rhino meshes, in ``state``."""
    proc, job = state.pop("proc"), state.pop("job")
    path = os.path.join(job, "response.json")
    if os.path.isfile(path):
        with open(path) as handle:
            response = json.load(handle)
    else:
        response = {"lines": ["Error: the Infrared worker stopped without an answer (exit code %s)."
                              % proc.ExitCode], "legend": [], "tokens": 0, "message": "error"}
    built = {
        "lines": response.get("lines", []), "legend": response.get("legend", []),
        "flags": response.get("flags", []), "message": response.get("message", ""),
        "tokens": response.get("tokens", 0), "key": state.pop("job_key"),
        "meshes": [m for m in (draw.read_mesh(job, d) for d in response.get("meshes") or []) if m is not None],
        "context": draw.read_mesh(job, response.get("context")),
        "trees": draw.read_mesh(job, response.get("trees")),
        "ground": draw.ground_meshes(response.get("ground"), float(response.get("lift", 0.0)), tolerance),
        "values": draw.values(job, response.get("values")),
        "legend_bar": draw.read_mesh(job, response.get("legend_bar")),
        "legend_texts": response.get("legend_texts") or [],
        "legend_size": response.get("legend_size") or 1.0,
        "jkey": state.get("last_jkey"), "complete": bool(response.get("complete")),
    }
    if state.pop("job_mode") == "run" or response.get("is_result"):
        built["raw"] = state.get("run_raw")
        built["key"] = state.get("run_gkey")
        state["result"] = built
    else:
        state["preview"] = built
        state["preview_key"] = built["key"]
    state["running"] = False
    try:
        shutil.rmtree(job)  # the meshes are made: the files are not needed any more
    except Exception:
        pass


def _message(component, text, flags):
    import Grasshopper  # noqa

    component.Message = text
    level = Grasshopper.Kernel.GH_RuntimeMessageLevel
    for kind, line in flags or []:
        component.AddRuntimeMessage({"error": level.Error, "remark": level.Remark}.get(kind, level.Warning), line)


def _kept_outputs(kept, lines):
    kept = kept or {}
    return (kept.get("meshes") or [], kept.get("context"), kept.get("values") or [], kept.get("legend") or [],
            lines, kept.get("trees"), kept.get("ground") or [])


def solve(ghenv, geometry, command, trees=None, ground=None, material=None, more=None):
    """One solve: ``(mesh, context, values, legend, log, vegetation, materials)``, and
    ``legend_bar``, ``legend_at``, ``legend_tags``, ``legend_size`` (the colour scale beside
    the result, for a Text Tag 3D component) when the component has those outputs."""
    inputs = dict(more or {}, geometry=geometry, trees=trees, ground=ground, material=material)
    out = _solve(ghenv, command, inputs)
    if "legend_bar" not in [p.Name for p in ghenv.Component.Params.Output]:
        return out
    import Rhino  # noqa

    for p in ghenv.Component.Params.Output:  # no preview for legend_at: its planes draw a grid over the tags
        if p.Name == "legend_at" and not getattr(p, "Hidden", True):
            try:
                p.Hidden = True
            except Exception:
                pass
    kept = (_state(ghenv.Component).get("result") or {}) if out[0] else {}
    texts = kept.get("legend_texts") or []
    if not texts:
        return tuple(out) + (None, [], [], 1.0)
    g = Rhino.Geometry  # a plane parallel to world XY: the text reads in the Top view
    at = [g.Plane(g.Point3d(t[0], t[1], t[2]), g.Vector3d.XAxis, g.Vector3d.YAxis) for t in texts]
    return tuple(out) + (kept.get("legend_bar"), at, [t[3] for t in texts], float(kept.get("legend_size") or 1.0))


def _solve(ghenv, command, inputs):
    import hashlib

    import Rhino  # noqa
    from System.Security.Cryptography import MD5  # noqa
    from System import Array, Byte  # noqa

    component = ghenv.Component
    state = _state(component)
    doc = Rhino.RhinoDoc.ActiveDoc
    tolerance = doc.ModelAbsoluteTolerance
    same_document(component, state)
    pressed = run_input(component)
    button = pressed is not None
    was, state["pressed"] = state.get("pressed"), pressed
    if state.get("proc") is not None:
        if not state["proc"].HasExited:
            _poll_later(component)
            if pressed and was is False and state.get("job_mode") == "preview":
                state["queued"] = state.get("job_key")  # pressed during the free preview: it runs after it
            progress = ""
            try:
                with open(os.path.join(state["job"], "progress.txt")) as handle:
                    progress = handle.read().strip()
            except Exception:
                pass
            component.Message = "running..."
            return _kept_outputs(state.get("result"), [
                "Running: %s. %s" % (state.get("running_text", ""), progress),
                "The result comes here when it is done; Rhino stays usable."])
        _collect(state, tolerance)

    toggle = BUTTON if button else preview_input(component)
    text = with_preview(str(command or "").strip(), True if button else toggle)
    if not text:
        _message(component, "", [])
        return None, None, [], [], ["The command is empty. For example: svf (type help for every word)"], None, []

    # What this solve would send: the geometry files of a new job, and their key.
    root = _jobs_root(component)
    job = os.path.join(root, "job-%d" % (state.get("jobs", 0) + 1))
    if os.path.isdir(job):
        shutil.rmtree(job)
    os.makedirs(job)
    md5 = MD5.Create()
    request = dict(read.request(job, inputs, tolerance, md5), command=text, button=button, anchor=read.anchor(doc),
                   toggle=toggle if toggle != BUTTON else None, document=_document_name(component))
    extra = json.dumps(dict((k, v) for k, v in request.items() if k not in ("command", "button", "toggle")),
                       sort_keys=True)
    md5.TransformFinalBlock(Array.CreateInstance(Byte, 0), 0, 0)
    gkey = hashlib.md5(("".join("%02x" % int(b) for b in md5.Hash) + extra).encode("utf-8")).hexdigest()
    request["key"] = gkey + ":" + text

    kept = state.get("result")
    same = bool(kept) and kept.get("jkey") == request["key"]
    if button:
        if state.pop("queued", None) == request["key"]:
            was, pressed = False, True
        # The worker keeps the results: it shows a kept one again, free, and knows a new legend.
        action = decide_button(was, pressed, False, same, same and kept.get("complete"))
        state["seen"] = None  # the button taken away later: the word run in the command must not pay
    else:
        action = decide(state.get("seen"), text, is_paid(text), False)
        state["seen"] = text
        if action == "preview" and same:  # show-last: a result that came without a run
            action = "show"
    state.update(run_raw=text, run_gkey=gkey, last_jkey=request["key"])
    if action == "run":
        state["jobs"] = state.get("jobs", 0) + 1
        if button:
            request["command"] = text + " run"
        _start(component, state, "run", request["command"], request, job)
        component.Message = "running..."
        return _kept_outputs(kept, ["Command: %s" % request["command"], "Running in the background..."])
    if action in ("show", "blocked"):
        shutil.rmtree(job, ignore_errors=True)
        lines = list((kept or {}).get("lines") or ["Command: %s" % text])
        if same:
            pass  # the result of exactly these inputs
        elif action == "blocked":
            lines.append("Not run: the file was opened %s. %s" % (
                "with preview False" if toggle is not None else "with run in the command", to_run_hint(toggle)))
        elif not kept or kept.get("raw") != text:
            lines.append("Not run: this command has no result yet. " + to_run_hint(toggle))
        elif kept.get("key") != gkey:
            lines.append("Warning: the geometry or the location changed after this run; the result is of "
                         "the earlier one. " + to_run_hint(toggle))
        _message(component, (kept or {}).get("message") or "not run", (kept or {}).get("flags"))
        return _kept_outputs(kept, lines)

    # preview: free, once per geometry and command, in the background
    if state.get("preview_key") != request["key"]:
        state["jobs"] = state.get("jobs", 0) + 1
        _start(component, state, "preview", text, request, job)
        component.Message = "preview..."
        return None, None, [], [], ["Command: %s" % text, "Free preview in the background..."], None, []
    shutil.rmtree(job, ignore_errors=True)
    preview = state["preview"]
    _message(component, preview.get("message", ""), preview.get("flags"))
    return (None, preview.get("context"), [], [], for_toggle(preview["lines"], toggle), preview.get("trees"),
            preview.get("ground") or [])
