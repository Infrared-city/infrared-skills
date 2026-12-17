"""The word ``export`` in the Grasshopper component: files for the platform upload, free.

The component shows what it would write (``platform_files.preview``). A press of the ``run``
input writes the files into a new folder (or, without it, the word ``run``: ``decide_export``).
A new file name and a new folder for each press: an earlier export is never overwritten.
"""

from __future__ import annotations

from typing import Any, Dict, List, Tuple

from ir_rhino7.rules import export_hint

from . import core, own_inputs, platform_files
from .site import Site


def document_name(component: Any) -> str:
    """The file of the Grasshopper document (or its name before it is saved)."""
    try:
        doc = component.OnPingDocument()
        return str(getattr(doc, "FilePath", "") or getattr(doc, "DisplayName", "") or "")
    except Exception:
        return ""


def solve(state: Dict[str, Any], cmd: Any, raw: Dict[str, Any], site: Site, write: bool, document: str,
          toggle: Any) -> Tuple[str, List[str]]:
    """``(message, lines)`` of one solve. The preview is made once per set of inputs."""
    from .gh import _key  # gh imports this module

    head = ["Command: %s" % cmd.text]
    try:
        buildings_m, own, notes = own_inputs.assemble(raw, site)
    except ValueError as error:
        return "input error", head + ["Error: %s" % error]
    stem = platform_files.safe_stem(document)
    key = _key(buildings_m, site, "%s %s" % (cmd.export_format, stem), own)
    done = state.get("export_done")
    if not write and done and done[0] == key:
        return "written", done[1]  # the lines of the last press, until an input changes
    try:
        if state.get("export_preview", (None,))[0] != key:
            export = platform_files.build(buildings_m, own, site.lon, site.lat, stem, cmd.export_format == "geojson")
            state["export_preview"] = (key, export)
        export = state["export_preview"][1]
        if write:
            lines = platform_files.write(export, platform_files.folder_for(stem))
        else:
            lines = platform_files.preview(export) + [export_hint(toggle)]
    except (ValueError, OSError) as error:
        return "error", head + ["Error: %s" % core.rhino_words(str(error))]
    lines = head + [core.rhino_words(line) for line in lines] + notes
    if write:
        state["export_done"] = (key, lines)
        return "written", lines
    return "export: %d file(s)" % (len(export.texts) + len(export.copies)), lines
