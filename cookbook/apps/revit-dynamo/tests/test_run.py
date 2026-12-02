from __future__ import annotations

from types import SimpleNamespace

import pytest
from boxes import box_soup

from ir_dynamo import area_run, run, settings

SOUPS = {"b1": box_soup(-10, -10, 0, 20, 20, 15)}


class FakeClient:
    """Stands in for InfraredClient: records calls, spends nothing."""

    def __init__(self) -> None:
        self.calls = []

    def preview_area(self, polygon, **kw):
        self.calls.append(("preview", kw["analysis_type"]))
        return SimpleNamespace(
            tile_count=1, would_bill_jobs=1, estimated_cost_tokens=10, sensor_count=None
        )

    def run_area_and_wait(self, *args, **kwargs):
        self.calls.append(("run",))
        raise AssertionError("a preview must not run")


def test_preview_only_never_runs() -> None:
    client = FakeClient()
    out = run.run_analysis("ground", "svf", SOUPS, 16.371, 48.208, client=client)
    assert out["ran"] is False and out["result"] is None
    assert out["tokens"] == 10
    assert "10 tokens" in out["cost"] and "Preview only" in out["status"]
    assert client.calls == [("preview", "sky-view-factors")]


def test_user_errors_are_value_errors() -> None:
    args = (SOUPS, 16.371, 48.208)
    with pytest.raises(ValueError):
        run.run_analysis("facades", "wind", *args, client=FakeClient())
    with pytest.raises(ValueError):
        run.run_analysis("ground", "sun-hours", *args, months="x", client=FakeClient())
    with pytest.raises(ValueError):
        run.run_analysis("ground", "svf", {}, 16.371, 48.208, client=FakeClient())


def test_payloads_for_every_analysis_that_needs_no_weather() -> None:
    client = FakeClient()
    cases = [
        ("ground", "sun-hours"),
        ("ground", "wind"),
        ("ground", "daylight"),
        ("facades", "svf"),
        ("facades", "sun-hours"),
        ("facades", "daylight"),
    ]
    for surface, label in cases:
        out = run.run_analysis(surface, label, SOUPS, 16.371, 48.208, client=client)
        assert out["ran"] is False


# --- the wind run -----------------------------------------------------------


def _state(succeeded=2, total=2, failed=0, complete=True):
    return SimpleNamespace(
        succeeded=succeeded,
        total=total,
        failed=failed,
        uncertain=0,
        is_complete=complete,
        job_states={"j1": "succeeded", "j2": "failed" if failed else "succeeded"},
    )


class WindClient:
    """A client that records the three steps of an area run."""

    def __init__(self, states) -> None:
        self.states = list(states)
        self.sent = []
        self.merged = None

    def run_area(self, payload, polygon, **kw):
        self.sent.append(kw)
        return SimpleNamespace(name="schedule %d" % len(self.sent), failed_submissions=())

    def check_area_state(self, schedule, known=None):
        return self.states.pop(0)

    def merge_area_jobs(self, schedule, **kw):
        self.merged = (schedule.name, kw)
        return "merged"


FRAME = SimpleNamespace(polygon={"type": "Polygon", "coordinates": []})


def _wind(client):
    return area_run.run_wind(client, "payload", FRAME, SOUPS, None, None, 225, lambda text: None)


def test_wind_merges_with_the_directional_blend() -> None:
    """The default merge leaves seams where the wind tiles overlap."""
    client = WindClient([_state()])
    assert _wind(client) == "merged"
    assert client.merged == (
        "schedule 1",
        {"strategy": "directional_blend", "wind_direction_deg": 225.0},
    )
    assert "retry_from" not in client.sent[0]


def test_wind_sends_the_failed_jobs_again_and_merges_once() -> None:
    """run_area_and_wait sends a failed job again; the three steps do it too."""
    client = WindClient([_state(succeeded=1, failed=1), _state()])
    assert _wind(client) == "merged"
    assert len(client.sent) == 2
    assert client.sent[1]["retry_from"].name == "schedule 1"
    assert client.merged[0] == "schedule 2"


def test_a_wind_run_that_never_ends_says_the_jobs_are_paid(monkeypatch) -> None:
    monkeypatch.setattr(area_run, "AREA_TIMEOUT_S", -1.0)
    monkeypatch.setattr(area_run, "POLL_S", 0.0)
    client = WindClient([_state(complete=False)])
    with pytest.raises(RuntimeError, match="paid"):
        _wind(client)


class _Stop(Exception):
    """Stops run_analysis at the call that sends the run."""


def test_only_wind_speed_takes_the_blend_path(monkeypatch) -> None:
    used = []

    def fake_wind(*args, **kwargs):
        used.append("blend")
        raise _Stop()

    monkeypatch.setattr(area_run, "run_wind", fake_wind)

    class Client(FakeClient):
        def run_area_and_wait(self, *args, **kwargs):
            used.append("default")
            raise _Stop()

    for analysis, want in (("wind", "blend"), ("svf", "default")):
        with pytest.raises(_Stop):
            run.run_analysis(
                "ground",
                analysis,
                SOUPS,
                16.371,
                48.208,
                preview_only=False,
                client=Client(),
            )
        assert used.pop() == want
    # Pedestrian wind comfort is a class map: it keeps the default merge.
    assert settings.find_analysis("pwc", "ground").sdk_type != "wind-speed"
