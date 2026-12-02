"""The saved result file: what ``show-last`` draws, and how the file is written."""

from __future__ import annotations

import json
import os
from types import SimpleNamespace
from typing import Any, Dict, List

import pytest

from ir_revit import entry, last_result


def an_entry(target: str = "ground", document: str = "A.rvt") -> Dict[str, Any]:
    item = {
        "target": target,
        "result": {},
        "title": "Sky view factor",
        "unit": "%",
        "analysis_type": "sky-view-factors",
        "true_north_rad": 0.0,
        "info": [],
        "label": "svf run (2026-12-02 10.00.00)",
    }
    if document:
        item["document"] = document
    return item


@pytest.fixture
def saved(monkeypatch: pytest.MonkeyPatch, tmp_path: Any) -> Any:
    """The file of the saved results, the drawn documents, and the open model."""
    path = str(tmp_path / "last-result.json")
    monkeypatch.setattr(last_result, "FILE", path)
    monkeypatch.setattr(entry, "_document", lambda: SimpleNamespace(PathName="B.rvt", Title="B"))
    drawn: List[str] = []

    def show(item: Dict[str, Any], legend: str, gradient: bool) -> str:
        drawn.append(item.get("document", "no document"))
        return "drawn"

    monkeypatch.setattr(entry, "_show", show)
    return SimpleNamespace(path=path, drawn=drawn, cmd=SimpleNamespace(legend="", gradient=False))


def write(path: str, entries: List[Dict[str, Any]]) -> None:
    with open(path, "w", encoding="utf-8") as handle:
        json.dump({"entries": entries}, handle)


def test_a_result_of_another_model_is_not_drawn(saved: Any) -> None:
    write(saved.path, [an_entry(document="A.rvt")])
    lines = entry._show_last(saved.cmd)
    assert saved.drawn == []
    assert "another model (A.rvt)" in lines[0]
    assert "run the analysis in this model" in lines[1]


def test_the_results_of_the_open_model_are_drawn(saved: Any) -> None:
    write(saved.path, [an_entry("ground", "A.rvt"), an_entry("facades", "B.rvt")])
    lines = entry._show_last(saved.cmd)
    assert saved.drawn == ["B.rvt"]
    assert lines[1] == "1 saved result(s) of another model are left out."


def test_an_entry_of_an_earlier_version_is_drawn(saved: Any) -> None:
    write(saved.path, [an_entry(document="")])  # no document in the file
    entry._show_last(saved.cmd)
    assert saved.drawn == ["no document"]


def test_a_damaged_file_does_not_stop_the_next_save(saved: Any) -> None:
    with open(saved.path, "w", encoding="utf-8") as handle:
        handle.write('{"entries": [{"target": "gro')  # a write that stopped
    assert last_result.load() is None
    last_result.save([an_entry("ground", "B.rvt")])
    assert [e["target"] for e in last_result.load()["entries"]] == ["ground"]


def test_the_write_leaves_no_half_file(saved: Any) -> None:
    last_result.save([an_entry("ground", "B.rvt")])
    assert not os.path.isfile(saved.path + ".new")
    assert last_result.load()["entries"][0]["document"] == "B.rvt"


def test_two_runs_in_one_minute_are_not_the_same_run() -> None:
    """The label is the id of a run: the second run must not delete the first result."""
    from ir_revit import revit_results

    first = "svf run (2026-12-02 10.00.10)"
    second = "svf run (2026-12-02 10.00.40)"
    comment = revit_results.shape_label("ground", first)
    assert revit_results.same_run(comment, "ground", "ground", first)
    assert not revit_results.same_run(comment, "ground", "ground", second)


def test_a_save_that_fails_is_reported(saved: Any, tmp_path: Any) -> None:
    """The user paid for the result: a save that fails must not look like a save."""
    blocked = tmp_path / "a-file-not-a-folder"
    blocked.write_text("")
    last_result.FILE = str(blocked / "last-result.json")
    assert last_result.save([an_entry("ground", "B.rvt")])  # the text of the error
    last_result.FILE = saved.path
    assert last_result.save([an_entry("ground", "B.rvt")]) is None


def test_a_save_makes_the_folder_of_a_fresh_user(saved: Any, tmp_path: Any) -> None:
    """With the key in the environment, no other part of the script makes .infrared."""
    last_result.FILE = str(tmp_path / ".infrared" / "last-result.json")
    assert last_result.save([an_entry("ground", "B.rvt")]) is None
    assert last_result.load()["entries"][0]["target"] == "ground"
    last_result.FILE = saved.path


def test_the_lock_is_free_after_a_save(saved: Any) -> None:
    assert last_result.save([an_entry("ground", "B.rvt")]) is None
    assert not os.path.isfile(saved.path + ".lock")


def test_a_lock_of_a_revit_that_is_gone_does_not_stop_a_save(saved: Any) -> None:
    """A Revit that ended without the save leaves the lock file behind."""
    lock = saved.path + ".lock"
    open(lock, "w").close()
    os.utime(lock, (0, 0))  # older than LOCK_STALE_S
    assert last_result.save([an_entry("ground", "B.rvt")]) is None
    assert last_result.load()["entries"][0]["target"] == "ground"
    # The lock of the Revit that is gone is taken in one step and leaves no file.
    assert [f for f in os.listdir(os.path.dirname(lock)) if ".stale." in f] == []


def test_a_second_save_keeps_the_target_of_the_first(saved: Any) -> None:
    last_result.save([an_entry("ground", "B.rvt")])
    last_result.save([an_entry("facades", "B.rvt")])
    assert sorted(e["target"] for e in last_result.load()["entries"]) == ["facades", "ground"]


def test_a_save_waits_for_the_other_window_and_does_not_erase_it(
    saved: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A lock that another Revit holds: this save reports it, the file is not touched."""
    monkeypatch.setattr(last_result, "LOCK_WAIT_S", 0.2)
    last_result.save([an_entry("ground", "B.rvt")])
    open(saved.path + ".lock", "w").close()  # the other window is writing now
    problem = last_result.save([an_entry("facades", "B.rvt")])
    assert problem and "another Revit window" in problem
    assert [e["target"] for e in last_result.load()["entries"]] == ["ground"]
    os.remove(saved.path + ".lock")


def test_a_save_stops_when_another_window_took_the_lock(
    saved: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A save slower than LOCK_STALE_S: the other window took the lock and wrote."""
    last_result.save([an_entry("ground", "B.rvt")])
    monkeypatch.setattr(last_result, "_lock_mark", lambda: "9999 0.000")  # the other window
    problem = last_result.save([an_entry("facades", "B.rvt")])
    assert problem and "took the lock" in problem
    assert [e["target"] for e in last_result.load()["entries"]] == ["ground"]
    os.remove(saved.path + ".lock")  # the mark of the other window stays behind


def test_the_lock_is_only_stolen_from_a_window_that_is_gone() -> None:
    """A window that waits never takes a lock that another window still uses."""
    assert last_result.LOCK_STALE_S > last_result.LOCK_WAIT_S


def test_the_preview_says_a_paid_result_of_the_same_analysis_is_saved(saved: Any) -> None:
    """The server keeps no result: the user must know that a run costs again."""
    write(saved.path, [an_entry("ground", "B.rvt")])
    outs = {"ground": {"analysis_type": "sky-view-factors"}}
    note = last_result.already(outs, "B.rvt")
    assert "show-last" in note[0] and "ground" in note[0]
    assert last_result.already(outs, "C.rvt") == []
    assert last_result.already({"facades": {"analysis_type": "sky-view-factors"}}, "B.rvt") == []
    assert last_result.already({"ground": {"analysis_type": "wind-speed"}}, "B.rvt") == []


def test_a_saved_entry_holds_what_show_last_and_the_legend_need() -> None:
    """Each target is saved on its own, as soon as its run is done."""
    out = {
        "result": {"values": [1.0]},
        "title": "Sky view factor",
        "unit": "%",
        "analysis_type": "sky-view-factors",
        "ran": True,
        "warnings": ["Weather: station X, 1.2 km from the site."],
    }
    site = SimpleNamespace(true_north_rad=0.5)
    doc = SimpleNamespace(PathName="B.rvt", Title="B")
    cmd = SimpleNamespace(text="svf run")
    item = entry._entry("ground", out, site, doc, cmd, "Location: ...", "2026-12-02 10.00.00")
    assert item["target"] == "ground" and item["document"] == "B.rvt"
    assert item["label"] == "svf run (2026-12-02 10.00.00)"
    assert item["info"][0] == "Command: svf run" and "Weather:" in item["info"][2]


def test_a_lock_made_again_between_the_check_and_the_rename_stays(saved: Any) -> None:
    """Window B reads an old lock; window A takes it and makes a new one first."""
    lock = saved.path + ".lock"
    with open(lock, "w", encoding="utf-8") as handle:
        handle.write("9999 1.0")  # the new lock of window A
    last_result._drop_stale(lock)
    assert os.path.isfile(lock), "a lock that works was deleted"
    os.utime(lock, (0, 0))  # now it is the lock of a Revit that is gone
    last_result._drop_stale(lock)
    assert not os.path.isfile(lock)
    assert [f for f in os.listdir(os.path.dirname(lock)) if ".stale." in f] == []
