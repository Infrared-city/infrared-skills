"""The file that keeps the paid results of the last run, and the lock that guards it.

``show-last`` draws these results again without a new run: the server keeps no
result, so a second run of the same analysis is a second cost.
"""

from __future__ import annotations

import json
import os
import time
from typing import Any, Dict, List, Optional, Tuple

from ir_dynamo import targets

FILE = os.path.join(os.path.expanduser("~"), ".infrared", "revit-dynamo-last-result.json")
LOCK_WAIT_S = 60.0


def already(outs: Dict[str, Dict[str, Any]], here: str) -> List[str]:
    """Say which of these analyses has a paid result in this model already.

    The server keeps no result: the same run again is a second cost. The free preview
    says so, because a Revit that was closed and opened again still has the result.
    """
    data = load() or {}
    found = []
    for item in data.get("entries") or []:
        if item.get("document", here) != here:
            continue
        out = outs.get(item.get("target"))
        if out is not None and item.get("analysis_type") == out["analysis_type"]:
            found.append("%s, %s" % (item.get("target"), item.get("label", "an earlier run")))
    if not found:
        return []
    return [
        "A paid result of this analysis is in this model (%s). Type show-last to draw it "
        "again for free. A run makes a new result and a new cost." % "; ".join(found)
    ]


def load() -> Any:
    """The saved data, or None when the file is missing or damaged."""
    if not os.path.isfile(FILE):
        return None
    try:
        with open(FILE, "r", encoding="utf-8") as handle:
            return json.load(handle)
    except (OSError, ValueError):
        return None  # the next save writes the file again


def _lock_path() -> str:
    """The file that the lock of the system is on (msvcrt on Windows, flock on other
    systems). The system frees the lock when the process ends, also when Revit stops,
    so no lock is left behind and no window removes the lock of another one. The file
    stays. Its name is not the ".lock" of the versions before 2026-12-17."""
    return FILE + ".oslock"


def _try_lock(handle: int) -> bool:
    """Take the lock of the system on the first byte of the lock file; False when busy."""
    try:
        if os.name == "nt":
            import msvcrt

            os.lseek(handle, 0, os.SEEK_SET)
            msvcrt.locking(handle, msvcrt.LK_NBLCK, 1)
        else:
            import fcntl

            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return True
    except OSError:
        return False


def _unlock(handle: int) -> None:
    try:
        if os.name == "nt":
            import msvcrt

            os.lseek(handle, 0, os.SEEK_SET)
            msvcrt.locking(handle, msvcrt.LK_UNLCK, 1)
        else:
            import fcntl

            fcntl.flock(handle, fcntl.LOCK_UN)
    except OSError:
        pass  # closing the file frees the lock too
    finally:
        os.close(handle)


def _take_lock() -> Tuple[str, Optional[int]]:
    """Hold the saved file while this process reads it and writes it again.

    Two Revit windows of one user that save at the same time would both read the old
    file and then write their own result over the other one. The lock makes the second
    one wait, for ``LOCK_WAIT_S`` at most.

    Gives the state and the open lock file: "held" (give it to ``_unlock`` later),
    "busy" (another window has it: do not write) or "none" (this system gives no lock
    file: write, and let the write say what is wrong).
    """
    try:
        handle = os.open(_lock_path(), os.O_RDWR | os.O_CREAT)
    except OSError:
        return "none", None  # no folder, or no rights: the write says what is wrong
    end = time.time() + LOCK_WAIT_S
    while not _try_lock(handle):
        if time.time() >= end:
            os.close(handle)
            return "busy", None  # another Revit holds it: save does not write
        time.sleep(0.1)
    return "held", handle


def save(entries: List[Dict[str, Any]]) -> Optional[str]:
    """Write the entries; entries of a target that did not run now are kept.

    The write goes to a temporary file and takes the place of the old one in one step,
    so a full disk or a closed Revit cannot leave a half file: the paid results stay.
    Returns the text of the error, or None after a write that was good.
    """
    # The pid is in the name: two Revit processes of the same user save at the same
    # time, and one temporary file for both would mix the two writes.
    temp = "%s.%d.new" % (FILE, os.getpid())
    try:
        # A user folder with no .infrared yet: the key can come from the environment,
        # and then no other part of the script made the folder.
        os.makedirs(os.path.dirname(FILE), exist_ok=True)
    except OSError as error:
        return str(error) or error.__class__.__name__
    state, handle = _take_lock()
    if state == "busy":
        # Writing without the lock would take the result of the other window with it.
        return "another Revit window is saving a result; it did not end in %.0f s" % LOCK_WAIT_S
    try:
        # The old file is read under the lock: a result another window saved is kept.
        with open(temp, "w", encoding="utf-8") as handle_out:
            json.dump(targets.merge_entries(load(), entries), handle_out)
        os.replace(temp, FILE)
        return None
    except (OSError, TypeError, ValueError) as error:
        try:
            os.remove(temp)
        except OSError:
            pass
        return str(error) or error.__class__.__name__
    finally:
        if handle is not None:
            _unlock(handle)
