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
# A lock this old is from a Revit that is gone: a save takes seconds, and this is
# longer than LOCK_WAIT_S, so a window that waits never takes a lock that is in use.
LOCK_STALE_S = 300.0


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


def _take_lock() -> Tuple[str, str]:
    """Hold the saved file while this process reads it and writes it again.

    Two Revit windows of one user that save at the same time would both read the old
    file and then write their own result over the other one. The lock makes the second
    one wait. A lock older than ``LOCK_STALE_S`` is from a Revit that is gone.

    Gives the state and the mark this process wrote in the lock file: "held" (free it
    later), "busy" (another window has it: do not write) or "none" (this system gives
    no lock file: write, and let the write say what is wrong).
    """
    lock = FILE + ".lock"
    mark = "%d %.3f" % (os.getpid(), time.time())
    end = time.time() + LOCK_WAIT_S
    while True:
        try:
            handle = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except OSError as error:
            if not isinstance(error, FileExistsError):
                return "none", ""  # no folder, or no rights: the write says what is wrong
            try:
                if time.time() - os.path.getmtime(lock) > LOCK_STALE_S:
                    _drop_stale(lock)
                    continue
            except OSError:
                pass
            if time.time() >= end:
                return "busy", ""  # another Revit holds it: _save_last does not write
            time.sleep(0.1)
            continue
        try:
            # The mark says whose lock this is. A window that takes a lock it reads as
            # old writes its own mark, and the first window then stops before the write.
            os.write(handle, mark.encode("utf-8"))
        finally:
            os.close(handle)
        return "held", mark


def _drop_stale(lock: str) -> None:
    """Delete the lock of a Revit that is gone, and only that lock.

    The rename is one step: a second window that reads the same old lock finds no
    file with that name. (A remove and a new lock are two steps, and both windows
    would hold the lock.) The age is read again after the rename, because another
    window can make a new lock between the first read and the rename. A new lock
    goes back to its name.
    """
    stale = "%s.stale.%d.%d" % (lock, os.getpid(), int(time.time() * 1000))
    os.rename(lock, stale)
    if time.time() - os.path.getmtime(stale) > LOCK_STALE_S:
        os.remove(stale)
        return
    try:
        os.rename(stale, lock)  # it is the lock of a window that works now
    except OSError:
        os.remove(stale)


def _lock_mark() -> str:
    """The mark in the lock file now, or "" when there is no lock to read."""
    try:
        with open(FILE + ".lock", "r", encoding="utf-8") as handle:
            return handle.read().strip()
    except OSError:
        return ""


def _free_lock(mark: str) -> None:
    """Remove this process's lock. A lock another window took is left to that window."""
    if _lock_mark() != mark:
        return
    try:
        os.remove(FILE + ".lock")
    except OSError:
        pass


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
    state, mark = _take_lock()
    if state == "busy":
        # Writing without the lock would take the result of the other window with it.
        return "another Revit window is saving a result; it did not end in %.0f s" % LOCK_WAIT_S
    try:
        with open(temp, "w", encoding="utf-8") as handle:
            json.dump(targets.merge_entries(load(), entries), handle)
        if state == "held" and _lock_mark() != mark:
            # This save was slower than LOCK_STALE_S and another window took the lock.
            # That window read the file and wrote it again: this write would delete it.
            raise OSError("another Revit window took the lock and saved first")
        os.replace(temp, FILE)
        return None
    except (OSError, TypeError, ValueError) as error:
        try:
            os.remove(temp)
        except OSError:
            pass
        return str(error) or error.__class__.__name__
    finally:
        if state == "held":
            _free_lock(mark)
