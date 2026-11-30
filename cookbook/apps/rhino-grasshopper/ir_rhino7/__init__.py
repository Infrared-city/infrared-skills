# -*- coding: utf-8 -*-
"""The Grasshopper component for Rhino 7: IronPython 2.7, the SDK in its own process.

IronPython cannot load the SDK (numpy, pydantic). So this module only reads Rhino and
draws in it; the analysis runs in the Python 3.9 bundled in the libs folder
(``python\\python.exe``), in ``ir_rhino.worker``, the same code as in Rhino 8 and 9.
One solve writes a job folder and starts that process; Grasshopper is solved again
every half second until the process ends, and then shows its answer. Rhino stays usable.

The GhPython component calls::

    mesh, context, values, legend, log, vegetation, materials = ir_rhino7.solve(
        ghenv, geometry, command, trees, ground, material)

The same inputs, outputs and rules as the Rhino 8 and 9 component (``ir_rhino.gh``):
a free preview on each change, a paid run only when the command text changes to one
with ``run``, or when the optional Boolean input ``preview`` is switched to False.
Python 2.7 syntax (no annotations, no f-strings): the pure parts are tested with pytest
under Python 3.

    ir_rhino7.rules      decide, is_paid, the preview input, the byte offsets of a mesh file (pure)
    ir_rhino7.read       Rhino geometry in: the job files and the request
    ir_rhino7.draw       Rhino meshes out of the answer
    ir_rhino7.component  solve: one solve of the component
"""

from .component import solve  # noqa: F401
