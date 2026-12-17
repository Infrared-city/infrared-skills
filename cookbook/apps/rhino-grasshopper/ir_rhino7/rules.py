# -*- coding: utf-8 -*-
"""The pure rules of the Grasshopper component (Python 2.7 and 3 syntax, tested with pytest).

Used by the Rhino 7 component (``ir_rhino7``) and, for the ``run`` and ``preview`` inputs, by the
Rhino 8 and 9 component (``ir_rhino.gh``) too: no Rhino import here.
"""

import os


# The inputs of the ground materials, one per material; the name after gnd_ is the SDK material.
# (gnd_: an output of the component is already called vegetation.)
GROUND_INPUTS = ["gnd_asphalt", "gnd_concrete", "gnd_soil", "gnd_vegetation", "gnd_water"]
BUTTON = "button"  # the mode of a component with something connected to its ``run`` input


def decide(seen, text, paid, running):
    """What one solve does: "wait", "preview", "run", "show" or "blocked" (as ``ir_rhino.gh.decide``)."""
    if running:
        return "wait"
    if not paid:
        return "preview"
    if seen is None:
        return "blocked"  # a file saved with "run" in its command must not pay on opening
    if seen != text:
        return "run"
    return "show"


def is_paid(text):
    """True when the command has the word ``run`` (``ir_dynamo.command``: run pays, preview not)."""
    words = text.lower().split()
    return "run" in words and "preview" not in words


def decide_button(was, pressed, running, kept, complete):
    """What one solve does with the ``run`` input (a Button): "wait", "run", "show" or "preview".

    ``was``: the input at the last solve, None for the first solve since the file opened: a
    file saved with True does not pay on opening. Only the change from False to True runs.
    ``kept``: there is a result of exactly these inputs; ``complete``: without a failed target.
    A press on a complete kept result shows it and pays nothing.
    """
    if running:
        return "wait"
    if pressed and was is False and not (kept and complete):
        return "run"
    return "show" if kept else "preview"


def decide_export(button, was, pressed, seen, text, paid):
    """True when this solve writes the export files (free): a press of the ``run`` input, or,
    without it, a command that changes to one with ``run`` (``decide``; not when a file opens)."""
    if button:
        return bool(pressed) and was is False
    return bool(paid) and seen is not None and seen != text


def export_hint(preview):
    """How to write the export files, for the lines of an export that is not written yet."""
    if preview == BUTTON:
        return "Press the run button to write the files (free)."
    if preview is not None:
        return "Set preview to False to write the files (free)."
    return "Add the word run to the command to write the files (free)."


def same_document(component, state):
    """Forget the last solve when the file was opened again in the same Rhino session: the state
    of a component lives as long as Rhino, and a file that opens must not pay."""
    doc = component.OnPingDocument()
    now = str(getattr(doc, "RuntimeID", "")) if doc is not None else ""
    if state.get("document", now) != now:
        for name in ("seen", "pressed", "queued"):
            state.pop(name, None)
    state["document"] = now


def run_input(component):
    """The optional Boolean input ``run``: True (pressed), False, or None (not there, not connected)."""
    return _bool_input(component, "run")


def preview_input(component):
    """The optional Boolean input ``preview`` of the component: True, False, or None.

    None when the component has no such input or nothing is connected to it: then the
    word ``run`` of the command decides, as before.
    """
    return _bool_input(component, "preview")


def _bool_input(component, name):
    """Read from the parameter, so the code of a component made before this input works too."""
    for param in component.Params.Input:
        if name in (param.Name, param.NickName):
            for goo in param.VolatileData.AllData(True):
                value = getattr(goo, "Value", goo)
                if isinstance(value, bool):
                    return value
                return str(value).strip().lower() in ("true", "1", "yes")
            return None
    return None


def with_preview(text, preview):
    """The command text for the ``preview`` input: True = a free preview, False = run (paid).

    The input replaces the words ``run`` and ``preview`` of the command, so switching it
    from True to False changes the text and starts one run (``decide``). None keeps the text.
    """
    words = text.split()
    if preview is None or set(w.lower() for w in words) & set(["help", "show-last", "show-latest", "last"]):
        return text
    words = [w for w in words if w.lower() not in ("run", "preview")]
    return " ".join(words + ([] if preview else ["run"]))


def for_toggle(lines, preview):
    """The lines of a preview for a component with the ``run`` or ``preview`` input: the hints of
    the shared core about the word run (``ir_dynamo.run``, ``core.finish``) point to the input."""
    if preview is None:
        return lines
    how = "press the run button" if preview == BUTTON else "switch preview to False"
    out = []
    for line in lines:
        if line.startswith("To run it (paid): "):
            out.append("To run it (paid): %s." % how)
        else:
            out.append(line.replace("Add the word run to the command to run it.",
                                    "%s to run it." % (how[0].upper() + how[1:])))
    return out


def to_run_hint(preview):
    """How to start a paid run, for a "Not run" line: with its input or the word run."""
    if preview == BUTTON:
        return "To run it (paid), press the run button."
    if preview is not None:
        return "To run it (paid), set preview to True and then to False again."
    return "To run it (paid), edit the command, for example remove run and type it again."


def libs_folder():
    """The libs folder: the parent of this package."""
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def group_offsets(groups):
    """``[(vertex byte offset, face byte offset, triangles), ...]`` of the groups of a mesh file:
    3 Point3d (24 bytes each) and 1 MeshFace (16 bytes) per triangle."""
    out, v, f = [], 0, 0
    for group in groups:
        n = int(group[3])
        out.append((v, f, n))
        v += 72 * n
        f += 16 * n
    return out
