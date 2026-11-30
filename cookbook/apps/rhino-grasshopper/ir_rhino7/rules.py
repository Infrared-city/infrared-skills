# -*- coding: utf-8 -*-
"""The pure rules of the Grasshopper component (Python 2.7 and 3 syntax, tested with pytest).

Used by the Rhino 7 component (``ir_rhino7``) and, for the ``preview`` input, by the
Rhino 8 and 9 component (``ir_rhino.gh``) too: no Rhino import here.
"""

import os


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


def preview_input(component):
    """The optional Boolean input ``preview`` of the component: True, False, or None.

    None when the component has no such input or nothing is connected to it: then the
    word ``run`` of the command decides, as before. Read from the parameter, so the code
    of a component made before this input works with it too.
    """
    for param in component.Params.Input:
        if "preview" in (param.Name, param.NickName):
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
    if preview is None or "help" in [w.lower() for w in words]:
        return text
    words = [w for w in words if w.lower() not in ("run", "preview")]
    return " ".join(words + ([] if preview else ["run"]))


def for_toggle(lines, preview):
    """The lines of a preview for a component with the ``preview`` input: the hints of the
    shared core about the word run (``ir_dynamo.run``, ``core.finish``) point to the input."""
    if preview is None:
        return lines
    out = []
    for line in lines:
        if line.startswith("To run it (paid): "):
            out.append("To run it (paid): switch preview to False.")
        else:
            out.append(line.replace("Add the word run to the command to run it.", "Switch preview to False to run it."))
    return out


def to_run_hint(preview):
    """How to start a paid run, for a "Not run" line: with the ``preview`` input or the word run."""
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
