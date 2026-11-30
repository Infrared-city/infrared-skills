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
parameter wired to ``geometry``, a command panel (``svf``), a Boolean Toggle on
``preview`` (True: the free preview; switch it to False to run, paid), a panel on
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
    ("preview", False, "NoChangeHint"),
    ("trees", True, "NoChangeHint"),
    ("ground", True, "NoChangeHint"),
    ("material", True, "NewStrHint"),
]
OUTPUTS = ["mesh", "context", "values", "legend", "log", "vegetation", "materials", "legend_bar",
           "legend_at", "legend_tags", "legend_size"]
NOTE = (
    "Infrared ({rhino})\n"
    "1. Right-click 'buildings' > Set Multiple Geometries (or wire your own).\n"
    "2. The model needs a location (EarthAnchorPoint), or add lat and lon:\n"
    "   svf lat 48.2085 lon 16.3721\n"
    "3. preview True: a free preview of the cost. Switch it to False to run (paid).\n"
    "   To run again: True, then False. A file opened with False does not run.\n"
    "   'help' lists every word. The API key: %USERPROFILE%\\.infrared\\api_key.txt\n"
    "Optional inputs: trees (points, circles, solids), ground + material (utci, tcs)."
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
    _place(doc, comp, 400, 200)
    if kind == "gh7":
        comp.Code = code
    else:
        comp.SetSource(code)
    _set_params(GH, comp, kind)
    comp.Name = comp.NickName = "Infrared"
    comp.Attributes.ExpireLayout()
    comp.Attributes.PerformLayout()

    geometry = _place(doc, GH.Kernel.Parameters.Param_Geometry(), 200, 150)
    geometry.Name = geometry.NickName = "buildings"
    command = _place(doc, GH.Kernel.Special.GH_Panel(), 120, 200)
    command.NickName = "command"
    command.UserText = "svf"
    command.Attributes.Bounds = System.Drawing.RectangleF(80, 190, 200, 40)
    toggle = _place(doc, GH.Kernel.Special.GH_BooleanToggle(), 200, 250)
    toggle.NickName = "preview"
    toggle.Value = True
    log = _place(doc, GH.Kernel.Special.GH_Panel(), 620, 150)
    log.NickName = "log"
    log.Attributes.Bounds = System.Drawing.RectangleF(620, 120, 420, 320)
    note = _place(doc, GH.Kernel.Special.GH_Scribble(), 80, 20)
    note.Text = NOTE.format(rhino=rhino)
    note.Font = System.Drawing.Font("Arial", 9.0)

    names_in = [p.Name for p in comp.Params.Input]
    names_out = [p.Name for p in comp.Params.Output]
    comp.Params.Input[names_in.index("geometry")].AddSource(geometry)
    comp.Params.Input[names_in.index("command")].AddSource(command)
    comp.Params.Input[names_in.index("preview")].AddSource(toggle)
    log.AddSource(comp.Params.Output[names_out.index("log")])
    legend_text = _place(doc, GH.Kernel.Special.GH_Panel(), 620, 460)
    legend_text.NickName = "legend"
    legend_text.Attributes.Bounds = System.Drawing.RectangleF(620, 460, 420, 200)
    legend_text.AddSource(comp.Params.Output[names_out.index("legend")])
    tags = _place(doc, _proxy(GH, "Text Tag 3D").CreateInstance(), 680, 700)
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
