# The code of the Infrared component for Rhino 7: a GhPython Script component (IronPython 2.7).
# It also runs in the GhPython component of Rhino 8 (Maths > Script > GhPython Script).
# Inputs: geometry (List Access, no type hint), command (Item Access, str).
# Optional inputs (leave out any you do not need):
#   run (Item Access, a Button): one press starts one run (paid); without it a free preview.
#   preview (Item Access, a Boolean Toggle): the older way. True = free preview, False = run.
#   trees, tree_height, tree_crown (metres), tree_type (List Access): one value or one per tree.
#   terrain (List Access): surfaces or meshes of the ground.
#   gnd_asphalt, gnd_concrete, gnd_soil, gnd_vegetation, gnd_water (List Access): the ground
#   materials; or ground with material (List Access, one text or one per item).
#   epw (Item Access, text): the path of your own weather file.
# Outputs: mesh, context, values, legend, log, vegetation, materials, and optionally
# legend_bar (the colour scale beside the result), legend_at, legend_tags, legend_size
# (wire these three to a Text Tag 3D component: Location, Text, Size).
# The libs folder: unzip infrared-grasshopper-rhino7.zip into %APPDATA%\Infrared\rhino-grasshopper\py39.
# The analysis runs in the Python of that folder (python\python.exe), not in IronPython.
# Development: set INFRARED_APPS to the cookbook\apps folder of a clone of infrared-skills.
import os
import sys

import scriptcontext as sc

LIBS = os.path.join(os.environ["APPDATA"], "Infrared", "rhino-grasshopper", "py39")
DEV = os.environ.get("INFRARED_APPS")
if not os.path.isdir(os.path.join(LIBS, "ir_rhino7")):
    raise RuntimeError("The Infrared libs are not in %s. Unzip infrared-grasshopper-rhino7.zip there." % LIBS)
# Appended, not first: the libs folder holds Python 3 packages that IronPython must not see
# before its own modules. Only ir_rhino7 is imported from it.
for p in [LIBS] + ([os.path.join(DEV, "rhino-grasshopper")] if DEV else []):
    if p not in sys.path:
        sys.path.append(p)
if DEV:  # development: the clone first, reloaded on each solve unless a job is running
    sys.path.remove(os.path.join(DEV, "rhino-grasshopper"))
    sys.path.insert(0, os.path.join(DEV, "rhino-grasshopper"))
    busy = any(isinstance(v, dict) and v.get("proc") is not None
               for k, v in sc.sticky.items() if str(k).startswith("infrared-gh7"))
    if not busy:
        for m in [m for m in sys.modules if m.split(".")[0] == "ir_rhino7"]:
            del sys.modules[m]

import ir_rhino7  # noqa: E402

MORE = ["terrain", "tree_height", "tree_crown", "tree_type", "epw",
        "gnd_asphalt", "gnd_concrete", "gnd_soil", "gnd_vegetation", "gnd_water"]
_inputs = globals()  # an input that is not on the component is not defined
_out = ir_rhino7.solve(
    ghenv, geometry, command,  # noqa: F821
    _inputs.get("trees"), _inputs.get("ground"), _inputs.get("material"),
    dict((k, _inputs.get(k)) for k in MORE),
)
mesh, context, values, legend, log, vegetation, materials = _out[:7]
legend_bar, legend_at, legend_tags, legend_size = _out[7:] or (None, [], [], 1.0)
