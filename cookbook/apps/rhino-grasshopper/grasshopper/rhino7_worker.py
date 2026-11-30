"""Start ``ir_rhino.worker`` in the bundled Python (Rhino 7). Called by the component:

    python\\python.exe -I grasshopper\\rhino7_worker.py <job folder> <state folder>

The libs folder is the parent of this folder. With ``INFRARED_APPS`` (development) the
code of a clone of infrared-skills runs instead.
"""

import json
import os
import sys
import traceback

LIBS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, LIBS)
DEV = os.environ.get("INFRARED_APPS")
if DEV:
    sys.path[:0] = [os.path.join(DEV, "rhino-grasshopper"), os.path.join(DEV, "revit-dynamo")]

if __name__ == "__main__":
    job, state = sys.argv[1], sys.argv[2]
    try:
        from ir_rhino import worker

        sys.exit(worker.main(job, state))
    except Exception:  # the worker could not even load: say why in the component
        with open(os.path.join(job, "response.json"), "w", encoding="utf-8") as handle:
            json.dump({"lines": ["Error: the Infrared worker did not start.", traceback.format_exc()],
                       "legend": [], "tokens": 0, "message": "error"}, handle)
        sys.exit(1)
