"""The help of the command line in Rhino and Grasshopper: the lines of the shared core
(``ir_dynamo.command_help``) without those of Revit, and the ones of Rhino."""

from __future__ import annotations

from typing import List

from ir_dynamo import command_help

# The first words of the lines about Revit (selection in Revit, its views, its actions).
REVIT_LINES = ("Select the", "select:", "Without the word", "What is sent", "margin", "lat ", "Every result", "run:",
               "Other actions", "Examples")
RHINO_LINES = [
    "lat 48.2085 lon 16.3721: the place of the model origin (default: the EarthAnchorPoint).",
    "show-last: draw the last paid result again, free (takes legend and gradient).",
    "A paid result is saved in %USERPROFILE%\\.infrared\\results, with a CSV of its values.",
    "export: files for the platform upload, free: the buildings as OBJ (export geojson: footprints with "
    "their height, placed by the platform), the trees and ground materials as GeoJSON, and the epw. "
    "In Grasshopper the run button writes them, in a new folder in Documents\\Infrared.",
    "Examples: svf | pwc lawson-2001 | wind 5 270 context | utci months jun-aug hours 12-15 legend 20-40 | "
    "solar both context | daylight facades grid 1 | svf lat 48.2085 lon 16.3721 radius 300 | export",
]


def help_lines() -> List[str]:
    shared = [line for line in command_help.help_lines() if not line.startswith(REVIT_LINES)]
    return [
        "Words in any order, any case. It is a free preview of the cost until you run it: the run button in "
        "Grasshopper, or the word run.",
        "The legend without a range word is exact (the range of the result).",
    ] + [line.replace(" (Rhino and Grasshopper only)", "").replace(" (default platform)", "") for line in shared
         ] + RHINO_LINES
