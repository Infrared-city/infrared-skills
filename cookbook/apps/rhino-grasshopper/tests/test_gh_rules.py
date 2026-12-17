"""When the Grasshopper component pays: only when the command text changes to a run."""

from __future__ import annotations

from ir_rhino.gh import decide
from ir_rhino7.rules import (
    BUTTON,
    decide_button,
    for_toggle,
    preview_input,
    run_input,
    same_document,
    to_run_hint,
    with_preview,
)


def test_a_preview_is_free_and_runs_on_every_change() -> None:
    assert decide(None, "svf", paid=False, running=False) == "preview"
    assert decide("svf", "svf", paid=False, running=False) == "preview"


def test_a_file_opened_with_run_does_not_pay() -> None:
    assert decide(None, "svf run", paid=True, running=False) == "blocked"


def test_typing_run_pays_once() -> None:
    assert decide("svf", "svf run", paid=True, running=False) == "run"
    # The next solves (a slider, new geometry) keep the text: the kept result is shown.
    assert decide("svf run", "svf run", paid=True, running=False) == "show"


class _Goo:
    def __init__(self, value: object) -> None:
        self.Value = value


class _Data:
    def __init__(self, values: list) -> None:
        self._values = values

    def AllData(self, skip_nulls: bool) -> list:
        return [_Goo(v) for v in self._values]


class _Param:
    def __init__(self, name: str, values: list) -> None:
        self.Name = self.NickName = name
        self.VolatileData = _Data(values)


class _Component:
    def __init__(self, *params: _Param) -> None:
        self.Params = type("P", (), {"Input": list(params)})()


def test_the_preview_input_is_read_from_the_component() -> None:
    assert preview_input(_Component(_Param("command", ["svf"]))) is None  # no such input
    assert preview_input(_Component(_Param("preview", []))) is None  # nothing connected
    assert preview_input(_Component(_Param("preview", [True]))) is True
    assert preview_input(_Component(_Param("preview", [False]))) is False
    assert preview_input(_Component(_Param("preview", ["false"]))) is False


def test_the_preview_input_replaces_the_word_run() -> None:
    assert with_preview("svf context run", None) == "svf context run"  # no input: the word decides
    assert with_preview("svf context run", True) == "svf context"
    assert with_preview("svf context", False) == "svf context run"
    assert with_preview("svf preview", False) == "svf run"
    assert with_preview("help", False) == "help"


def test_switching_preview_to_false_pays_once() -> None:
    seen = None
    actions = []
    for toggle in (False, True, False, False, True, False):  # opened with False; then switched
        text = with_preview("svf", toggle)
        actions.append(decide(seen, text, paid=not toggle, running=False))
        seen = text
    assert actions == ["blocked", "preview", "run", "show", "preview", "run"]
    assert "preview to True and then to False" in to_run_hint(False)
    assert "edit the command" in to_run_hint(None)


def test_the_preview_lines_point_to_the_input() -> None:
    lines = ["[ground] Preview only: 1 tile(s), about 10 tokens. Add the word run to the command to run it.",
             "To run it (paid): svf ground run"]
    assert for_toggle(lines, None) == lines
    assert for_toggle(lines, True) == [
        "[ground] Preview only: 1 tile(s), about 10 tokens. Switch preview to False to run it.",
        "To run it (paid): switch preview to False."]


def test_nothing_starts_while_a_run_is_going() -> None:
    assert decide("svf", "wind run", paid=True, running=True) == "wait"
    assert decide("svf run", "svf", paid=False, running=True) == "wait"


def test_one_press_of_the_run_button_pays_once() -> None:
    was, kept, actions = None, False, []
    for pressed in (False, True, False, False, True, False):  # opened; press, release; new inputs do not matter
        action = decide_button(was, pressed, False, kept, kept)
        actions.append(action)
        kept = kept or action == "run"
        was = pressed
    assert actions == ["preview", "run", "show", "show", "show", "show"]
    assert decide_button(None, True, False, False, False) == "preview"  # saved with True: opening is free
    assert decide_button(True, True, False, False, False) == "preview"  # held, with a new command
    assert decide_button(False, True, True, False, False) == "wait"
    assert decide_button(False, True, False, True, False) == "run"  # a target of the kept run failed


def test_the_run_input_and_its_words() -> None:
    assert run_input(_Component(_Param("run", []))) is None and run_input(_Component(_Param("run", [True]))) is True
    assert "press the run button" in to_run_hint(BUTTON)
    assert for_toggle(["To run it (paid): svf ground run"], BUTTON) == ["To run it (paid): press the run button."]
    assert with_preview("show-last", False) == "show-last"


def test_a_file_opened_again_forgets_the_last_solve() -> None:
    component = _Component()
    state = {"seen": "svf", "pressed": False, "result": 1}
    component.OnPingDocument = lambda: type("D", (), {"RuntimeID": 7})()
    same_document(component, state)
    assert state["pressed"] is False
    component.OnPingDocument = lambda: type("D", (), {"RuntimeID": 8})()
    same_document(component, state)
    assert "seen" not in state and "pressed" not in state and state["result"] == 1


def test_the_export_is_written_by_one_press_or_a_change_to_run() -> None:
    from ir_rhino7.rules import decide_export, export_hint

    assert decide_export(True, False, True, None, "export", False)  # the press
    assert not decide_export(True, True, True, None, "export", False)  # held: no second folder
    assert not decide_export(True, None, True, None, "export", False)  # a file opened with True
    assert not decide_export(False, None, None, None, "export run", True)  # a file opened with run
    assert decide_export(False, None, None, "export", "export run", True)  # run typed
    assert not decide_export(False, None, None, "export run", "export run", True)  # once
    assert not decide_export(False, None, None, "svf", "export", False)  # no run: a preview
    assert "run button" in export_hint(BUTTON) and "preview to False" in export_hint(True)
