"""Rhino 8 Python 3 component. Supply prepare, run_analysis and finish.
Call solve(ghenv.Component, inputs, prepare, run_analysis, finish) on each solve.
Include run (bool) and fp (a stable string for the simulation inputs) in inputs.
"""

from __future__ import annotations

import sys
import threading
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

import Grasshopper
import Rhino
import scriptcontext as sc
import System

DRAW_LOCK = sc.sticky.setdefault("ir::draw_lock", threading.Lock())


def load_sdk(folder: str = "~/infrared-rh8-libs") -> Any:
    """Call before other SDK imports when you use a shared installation."""
    libs = Path(folder).expanduser().resolve()
    if not libs.is_dir():
        raise RuntimeError(f"Check the SDK folder {libs}")
    if str(libs) in sys.path:
        sys.path.remove(str(libs))
    sys.path.insert(0, str(libs))
    import infrared_sdk

    if libs not in Path(infrared_sdk.__file__).resolve().parents:
        raise RuntimeError(
            "Another component loaded a different SDK. Check paths and restart Rhino."
        )
    return infrared_sdk


def on_ui(fn: Callable[[], None]) -> None:
    Rhino.RhinoApp.InvokeOnUiThread(System.Action(fn))


def resolve_later(comp: Any, delay: int = 10) -> None:
    def expire(doc: Any) -> None:
        if doc.FindObject(comp.InstanceGuid, True) is not None:
            comp.ExpireSolution(False)

    def schedule() -> None:
        doc = comp.OnPingDocument()
        if doc is not None:
            doc.ScheduleSolution(
                delay, Grasshopper.Kernel.GH_Document.GH_ScheduleDelegate(expire)
            )

    on_ui(schedule)


def solve(
    comp: Any, inputs: dict, prepare: Callable, run_analysis: Callable, finish: Callable
) -> dict:
    """Prepare a snapshot on the UI thread. Run on a worker. Draw on the UI thread."""
    scope = ("ir::v2", comp.OnPingDocument().DocumentID, comp.InstanceGuid)
    run, fp = bool(inputs["run"]), inputs["fp"]
    state = sc.sticky.setdefault(scope, {"previous": run, "outputs": {}})
    armed = run and not state["previous"]
    state["previous"] = run
    raw = state.get("raw")
    stale = raw is not None and raw[0] != fp
    # Keep the last result for reuse. Show it only with its own inputs.
    visible = {} if stale else state["outputs"]
    job = state.get("job")
    if job is not None and not job["done"]:
        return visible

    if job is not None and job["fp"] == fp:
        if "error" in job:
            comp.Message = "check the run and accepted job IDs"
            if not armed:
                return visible
        else:
            if not DRAW_LOCK.acquire(False):
                comp.Message = "waiting to draw"
                resolve_later(comp, 500)
                return visible
            try:
                # A draw error leaves the raw result available on the next solve.
                output = finish(comp, job["result"], inputs)
                state["outputs"] = output
                state["raw"] = (fp, job["result"])
                del state["job"]
                comp.Message = "done"
                return output
            finally:
                DRAW_LOCK.release()

    if not armed:
        comp.Message = "inputs changed" if stale or job else "ready"
        return visible

    # A new edge with the same inputs can redraw the last successful result.
    if raw is not None and not stale:
        state["job"] = {"done": True, "fp": fp, "result": raw[1]}
        resolve_later(comp)
        return visible

    ctx = prepare(comp, inputs)
    current = {"fp": fp, "done": False}
    started = time.perf_counter()

    def stage(name: str) -> None:
        def paint() -> None:
            comp.Message = f"{time.perf_counter() - started:.0f}s  {name}"
            comp.OnDisplayExpired(True)

        on_ui(paint)

    def work() -> None:
        try:
            current["result"] = run_analysis(ctx, stage)
        except Exception as exc:  # noqa: BLE001 - retain worker failures for the UI
            current["error"] = exc
        finally:
            current["done"] = True
            resolve_later(comp)

    state["job"] = current
    comp.Message = "running"
    threading.Thread(target=work, name="ir-run", daemon=True).start()
    return visible
