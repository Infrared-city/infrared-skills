#! python2
"""Write the ready Grasshopper files of the Infrared component (run INSIDE Rhino 8, then 9).

    "C:\\Program Files\\Rhino 8\\System\\Rhino.exe" /nosplash /notemplate
        /runscript="_-RunPythonScript <this file>"

It writes, next to this file:

- in Rhino 8: ``infrared-rhino8.gh``, a Python 3 Script component with
  ``infrared_component.py``, and ``infrared-rhino7.gh``, a GhPython Script component with
  ``infrared_component_rhino7.py`` (IronPython; opens in Rhino 7 and in Rhino 8);
- in Rhino 9 (``Rhino 9\\System\\Rhino.exe``): ``infrared-rhino9.gh``, the Python 3 Script
  component of Rhino 9 with ``infrared_component.py``.

Each file has the component with its inputs and outputs, a ``buildings`` geometry
parameter wired to ``geometry``, a command panel (``svf``), a Button on ``run`` (one press
starts one paid run), a panel with example commands (not wired), two notes, a panel on
``log``, a panel on ``legend`` (its text) and a Text Tag 3D component on ``legend_at``,
``legend_tags`` and ``legend_size``: the tags of the colour scale that ``legend_bar`` draws
beside the result. Saved by Rhino 8, so Rhino 8 reads them as its own. Run it again whenever the
code of a component file changes: the code is copied into the .gh. Progress goes to
``make_gh_files.log`` beside this file; Rhino closes at the end.
"""

import os
import traceback

import clr
import System
import Rhino

HERE = os.path.dirname(os.path.abspath(__file__))
LOG = os.path.join(HERE, "make_gh_files.log")
INPUTS = [  # name, list access, GhPython type hint (NewStrHint = str)
    ("geometry", True, "NoChangeHint"),
    ("command", False, "NewStrHint"),
    ("run", False, "NoChangeHint"),
    ("terrain", True, "NoChangeHint"),
    ("trees", True, "NoChangeHint"),
    ("tree_height", True, "NoChangeHint"),
    ("tree_crown", True, "NoChangeHint"),
    ("tree_type", True, "NewStrHint"),
    ("gnd_asphalt", True, "NoChangeHint"),
    ("gnd_concrete", True, "NoChangeHint"),
    ("gnd_soil", True, "NoChangeHint"),
    ("gnd_vegetation", True, "NoChangeHint"),
    ("gnd_water", True, "NoChangeHint"),
    ("epw", False, "NewStrHint"),
]
OUTPUTS = ["mesh", "context", "values", "legend", "log", "vegetation", "materials", "legend_bar",
           "legend_at", "legend_tags", "legend_size"]
NOTE = (
    "Infrared ({rhino})\n"
    "1. Right-click 'buildings' > Set Multiple Geometries (or wire your own).\n"
    "2. The model needs a location (EarthAnchorPoint), or add lat and lon:\n"
    "   svf lat 48.2085 lon 16.3721\n"
    "3. Read the free preview of the cost in the log. Press the run button once to run (paid).\n"
    "   The same inputs never cost twice: the result is kept, also after Rhino was closed\n"
    "   (%USERPROFILE%\\.infrared\\results, with a CSV of the values). A new legend is free.\n"
    "   'help' lists every word. The API key: %USERPROFILE%\\.infrared\\api_key.txt"
)
INPUT_NOTE = (
    "Optional inputs\n"
    "terrain: surfaces or meshes. Wind and pwc do not use it.\n"
    "trees: points (6 m high, 4 m crown), circles (crown = diameter) or solids (their size).\n"
    "tree_height, tree_crown: metres. tree_type: broadleaf, conifer, columnar, palm, or a\n"
    "  species (Quercus robur). One value for all trees, or one for each tree.\n"
    "gnd_asphalt ... gnd_water: closed curves, surfaces or meshes of that material\n"
    "  (several in one input are fine). Only utci and tcs use them.\n"
    "epw: the path of your own weather file (solar, pwc, utci, tcs)."
)
EXAMPLES = (
    "svf context lat 48.2085 lon 16.3721\n"
    "svf lat 48.2085 lon 16.3721 radius 300\n"
    "solar both context\n"
    "sun-hours months 6-8 hours 9-17\n"
    "daylight facades grid 1\n"
    "wind 5 270 context\n"
    "pwc lawson-2001 context\n"
    "utci months jun-aug hours 12-15 legend 20-40\n"
    "tcs months 6-8 context\n"
    "show-last legend trimmed\n"
    "export\n"
    "export geojson"
)

lines = []


def say(text):
    lines.append(text)
    with open(LOG, "w") as handle:
        handle.write("\n".join(lines))


def _proxy(GH, name):
    found = [p for p in GH.Instances.ComponentServer.ObjectProxies if p.Desc.Name == name]
    if not found:
        raise RuntimeError("No Grasshopper component named %r" % name)
    # An old version can keep the same name (Text Tag 3D): take the current one. GhPython is
    # itself marked obsolete in Rhino 8, and it is the one wanted (it runs in Rhino 7).
    current = [p for p in found if not p.Obsolete]
    return (current or found)[0]


def _place(doc, obj, x, y):
    obj.CreateAttributes()
    obj.Attributes.Pivot = System.Drawing.PointF(x, y)
    doc.AddObject(obj, False)
    return obj


def _hints():
    """GhPython type hints by class name (NoChangeHint, StrHint, ...)."""
    import GhPython

    out = {}
    for t in clr.GetClrType(GhPython.Component.ZuiPythonComponent).Assembly.GetTypes():
        if t.Name.endswith("Hint") and not t.IsAbstract and t.GetConstructor(System.Type.EmptyTypes):
            out[t.Name] = t
    return out


def _set_params(GH, comp, kind):
    side_in, side_out = GH.Kernel.GH_ParameterSide.Input, GH.Kernel.GH_ParameterSide.Output
    hints = _hints() if kind == "gh7" else {}
    keep_out = [p for p in comp.Params.Output if p.Name == "out"]  # the printed lines
    for p in list(comp.Params.Input):
        comp.Params.UnregisterInputParameter(p)
    for p in list(comp.Params.Output):
        if p not in keep_out:
            comp.Params.UnregisterOutputParameter(p)
    for i, (name, many, hint) in enumerate(INPUTS):
        p = comp.CreateParameter(side_in, i)
        p.Name = p.NickName = name
        p.Description = name
        p.Access = GH.Kernel.GH_ParamAccess.list if many else GH.Kernel.GH_ParamAccess.item
        p.Optional = True
        if kind == "gh7":
            if hint not in hints:
                raise RuntimeError("No GhPython hint %s; there are: %s" % (hint, sorted(hints)))
            p.TypeHint = System.Activator.CreateInstance(hints[hint])
        comp.Params.RegisterInputParam(p)
    for i, name in enumerate(OUTPUTS):
        p = comp.CreateParameter(side_out, len(keep_out) + i)
        p.Name = p.NickName = name
        p.Description = name
        comp.Params.RegisterOutputParam(p)
    comp.Params.OnParametersChanged()
    comp.VariableParameterMaintenance()


def make(GH, kind, component_name, code_file, out_file, rhino):
    with open(os.path.join(HERE, code_file)) as handle:
        code = handle.read()
    doc = GH.Kernel.GH_Document()
    comp = _proxy(GH, component_name).CreateInstance()
    _place(doc, comp, 620, 200)
    if kind == "gh7":
        comp.Code = code
    else:
        comp.SetSource(code)
    _set_params(GH, comp, kind)
    comp.Name = comp.NickName = "Infrared"
    comp.Attributes.ExpireLayout()
    comp.Attributes.PerformLayout()

    geometry = _place(doc, GH.Kernel.Parameters.Param_Geometry(), 200, 90)
    geometry.Name = geometry.NickName = "buildings"
    command = _place(doc, GH.Kernel.Special.GH_Panel(), 80, 130)
    command.NickName = "command"
    command.UserText = "svf"
    command.Attributes.Bounds = System.Drawing.RectangleF(80, 130, 200, 40)
    button = _place(doc, GH.Kernel.Special.GH_ButtonObject(), 190, 200)
    button.NickName = "run"
    examples = _place(doc, GH.Kernel.Special.GH_Panel(), -60, 260)
    examples.NickName = "example commands (copy one line)"
    examples.UserText = EXAMPLES
    examples.Properties.Multiline = False
    examples.Attributes.Bounds = System.Drawing.RectangleF(-60, 260, 340, 260)
    log = _place(doc, GH.Kernel.Special.GH_Panel(), 860, 60)
    log.NickName = "log"
    log.Attributes.Bounds = System.Drawing.RectangleF(860, 60, 420, 340)
    note = _place(doc, GH.Kernel.Special.GH_Scribble(), -60, -90)
    note.Text = NOTE.format(rhino=rhino)
    note.Font = System.Drawing.Font("Arial", 9.0)
    inputs_note = _place(doc, GH.Kernel.Special.GH_Scribble(), -60, 550)
    inputs_note.Text = INPUT_NOTE
    inputs_note.Font = System.Drawing.Font("Arial", 9.0)

    names_in = [p.Name for p in comp.Params.Input]
    names_out = [p.Name for p in comp.Params.Output]
    comp.Params.Input[names_in.index("geometry")].AddSource(geometry)
    comp.Params.Input[names_in.index("command")].AddSource(command)
    comp.Params.Input[names_in.index("run")].AddSource(button)
    log.AddSource(comp.Params.Output[names_out.index("log")])
    legend_text = _place(doc, GH.Kernel.Special.GH_Panel(), 860, 420)
    legend_text.NickName = "legend"
    legend_text.Attributes.Bounds = System.Drawing.RectangleF(860, 420, 420, 200)
    legend_text.AddSource(comp.Params.Output[names_out.index("legend")])
    tags = _place(doc, _proxy(GH, "Text Tag 3D").CreateInstance(), 920, 690)
    tags_in = dict((p.Name, p) for p in tags.Params.Input)
    say("Text Tag 3D: %s, inputs %s" % (tags.GetType().FullName, sorted(tags_in)))
    for want, output in (("Location", "legend_at"), ("Text", "legend_tags"), ("Size", "legend_size")):
        tags_in[want].AddSource(comp.Params.Output[names_out.index(output)])

    path = os.path.join(HERE, out_file)
    io = GH.Kernel.GH_DocumentIO(doc)
    if not io.SaveQuiet(path):
        raise RuntimeError("Could not save " + path)
    say("%s: %s, inputs %s, outputs %s" % (out_file, comp.GetType().FullName, names_in, names_out))


def main():
    try:
        gh = Rhino.RhinoApp.GetPlugInObject("Grasshopper")
        gh.LoadEditor()
        clr.AddReference("Grasshopper")
        import Grasshopper as GH

        rhino = Rhino.RhinoApp.ExeVersion
        say("Rhino %s, Grasshopper %s" % (rhino, GH.Versioning.Version))
        if rhino >= 9:
            make(GH, "gh8", "Python 3 Script", "infrared_component.py", "infrared-rhino9.gh", "Rhino 9")
        else:
            make(GH, "gh8", "Python 3 Script", "infrared_component.py", "infrared-rhino8.gh", "Rhino 8")
            make(GH, "gh7", "GhPython Script", "infrared_component_rhino7.py", "infrared-rhino7.gh",
                 "Rhino 7, also Rhino 8")
        say("done")
    except Exception:
        say("ERROR\n" + traceback.format_exc())
    Rhino.RhinoApp.Exit()


main()
