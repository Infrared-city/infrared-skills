#! python3
# The code of the Infrared component (a Grasshopper "Script" component, Python 3).
# Inputs: geometry (List Access), command (Item Access).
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
# The code and the SDK come from the libs folder of this Python: py39 in Rhino 8, py313 in
# Rhino 9 (unzip infrared-grasshopper-rhino8.zip or -rhino9.zip there).
# Development: set INFRARED_APPS to the cookbook\apps folder of a clone of infrared-skills;
# its code then runs instead, reloaded on each solve.
import os
import sys

import scriptcontext as sc

LIBS = os.path.join(os.environ["APPDATA"], "Infrared", "rhino-grasshopper", "py%d%d" % sys.version_info[:2])
DEV = os.environ.get("INFRARED_APPS")
if not os.path.isdir(LIBS):
    raise RuntimeError("The Infrared libs are not in %s. Unzip the Infrared zip of this Rhino there." % LIBS)
for p in [LIBS] + ([os.path.join(DEV, "revit-dynamo"), os.path.join(DEV, "rhino-grasshopper")] if DEV else []):
    if p in sys.path:
        sys.path.remove(p)
    sys.path.insert(0, p)  # the last one wins: the clone before the libs folder
busy = any(isinstance(v, dict) and v.get("running") for k, v in sc.sticky.items() if str(k).startswith("infrared-gh"))
if DEV and not busy:  # development: load the current code on each solve, never during a run
    for m in [m for m in sys.modules if m.split(".")[0] in ("ir_rhino", "ir_dynamo", "ir_revit")]:
        del sys.modules[m]

from ir_rhino import gh  # noqa: E402

MORE = ["terrain", "tree_height", "tree_crown", "tree_type", "epw",
        "gnd_asphalt", "gnd_concrete", "gnd_soil", "gnd_vegetation", "gnd_water"]
_inputs = globals()  # an input that is not on the component is not defined
_out = gh.solve(
    ghenv, geometry, command,  # noqa: F821
    _inputs.get("trees"), _inputs.get("ground"), _inputs.get("material"),
    dict((k, _inputs.get(k)) for k in MORE),
)
mesh, context, values, legend, log, vegetation, materials = _out[:7]
legend_bar, legend_at, legend_tags, legend_size = _out[7:] or (None, [], [], 1.0)
