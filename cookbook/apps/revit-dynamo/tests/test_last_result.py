"""The saved result file: what ``show-last`` draws, and how the file is written."""

from __future__ import annotations

import json
import os
from types import SimpleNamespace
from typing import Any, Dict, List

import pytest

from ir_revit import entry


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
    monkeypatch.setattr(entry, "LAST_RESULT_FILE", path)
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
    assert entry._load_last() is None
    entry._save_last([an_entry("ground", "B.rvt")])
    assert [e["target"] for e in entry._load_last()["entries"]] == ["ground"]


def test_the_write_leaves_no_half_file(saved: Any) -> None:
    entry._save_last([an_entry("ground", "B.rvt")])
    assert not os.path.isfile(saved.path + ".new")
    assert entry._load_last()["entries"][0]["document"] == "B.rvt"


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
    entry.LAST_RESULT_FILE = str(tmp_path / "no-such-folder" / "last-result.json")
    assert entry._save_last([an_entry("ground", "B.rvt")])  # the text of the error
    entry.LAST_RESULT_FILE = saved.path
    assert entry._save_last([an_entry("ground", "B.rvt")]) is None


def test_the_lock_is_free_after_a_save(saved: Any) -> None:
    assert entry._save_last([an_entry("ground", "B.rvt")]) is None
    assert not os.path.isfile(saved.path + ".lock")


def test_a_lock_of_a_revit_that_is_gone_does_not_stop_a_save(saved: Any) -> None:
    """A Revit that ended without the save leaves the lock file behind."""
    lock = saved.path + ".lock"
    open(lock, "w").close()
    os.utime(lock, (0, 0))  # older than LOCK_STALE_S
    assert entry._save_last([an_entry("ground", "B.rvt")]) is None
    assert entry._load_last()["entries"][0]["target"] == "ground"


def test_a_second_save_keeps_the_target_of_the_first(saved: Any) -> None:
    entry._save_last([an_entry("ground", "B.rvt")])
    entry._save_last([an_entry("facades", "B.rvt")])
    assert sorted(e["target"] for e in entry._load_last()["entries"]) == ["facades", "ground"]


def test_a_save_waits_for_the_other_window_and_does_not_erase_it(
    saved: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A lock that another Revit holds: this save reports it, the file is not touched."""
    monkeypatch.setattr(entry, "LOCK_WAIT_S", 0.2)
    entry._save_last([an_entry("ground", "B.rvt")])
    open(saved.path + ".lock", "w").close()  # the other window is writing now
    problem = entry._save_last([an_entry("facades", "B.rvt")])
    assert problem and "another Revit window" in problem
    assert [e["target"] for e in entry._load_last()["entries"]] == ["ground"]
    os.remove(saved.path + ".lock")
