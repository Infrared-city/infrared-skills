"""The three steps of a wind-speed run: send, wait, merge with the blend.

``run_area_and_wait`` merges with the default strategy, which cuts each tile at its
centre. Wind tiles overlap (512 m with a step of 256 m), so that merge leaves seams
and wrong values at the joins. Only wind speed takes the blend: pedestrian wind
comfort is a class map and takes the default merge.
"""

from __future__ import annotations

import time
from typing import Any, Callable, Dict

AREA_TIMEOUT_S = 3600.0
POLL_S = 2.0


def poll_area(client: Any, schedule: Any, known: Dict[str, Any], say: Callable[[str], None]) -> Any:
    """Wait until every job of the schedule is done, and give the last state."""
    end = time.time() + AREA_TIMEOUT_S
    while True:
        state = client.check_area_state(schedule, known=known)
        say("server %d/%d jobs" % (state.succeeded, state.total))
        if state.is_complete:
            return state
        if time.time() > end:
            raise RuntimeError(
                "the server did not finish the jobs in %d s. The jobs are paid: read the "
                "result later from the job history." % AREA_TIMEOUT_S
            )
        time.sleep(POLL_S)


def run_wind(
    client: Any,
    payload: Any,
    frame: Any,
    buildings: Dict[str, Any],
    vegetation: Any,
    materials: Any,
    wind_direction: int,
    say: Callable[[str], None],
) -> Any:
    """Send, wait and merge a wind-speed run with the directional blend.

    These three steps do what ``run_area_and_wait`` does, the send of the failed jobs
    again included, but they give the merge a strategy.
    """
    send = dict(
        buildings=buildings,
        vegetation=vegetation,
        ground_materials=materials,
    )
    schedule = client.run_area(payload, frame.polygon, **send)
    known: Dict[str, Any] = {}
    state = poll_area(client, schedule, known, say)
    if state.failed or state.uncertain or schedule.failed_submissions:
        say("%d of %d jobs failed: they are sent again" % (state.failed, state.total))
        known = dict(state.job_states)
        schedule = client.run_area(payload, frame.polygon, retry_from=schedule, known=known, **send)
        poll_area(client, schedule, known, say)
    return client.merge_area_jobs(
        schedule, strategy="directional_blend", wind_direction_deg=float(wind_direction)
    )
