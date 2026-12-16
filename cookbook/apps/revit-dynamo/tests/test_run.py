from __future__ import annotations

from types import SimpleNamespace

import pytest
from boxes import box_soup

from ir_dynamo import run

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


class ContextClient(FakeClient):
    """Adds one public building, one public tree, and keeps the payload of the preview."""

    def __init__(self) -> None:
        super().__init__()
        soup = {"coordinates": [0, 0, 0, 5, 0, 0, 0, 5, 0, 0, 0, 9], "indices": [0, 1, 2, 0, 1, 3, 1, 2, 3, 0, 2, 3]}
        self.buildings = SimpleNamespace(get_area=lambda *a, **k: SimpleNamespace(buildings={"p": soup}))
        tree = {"type": "Feature", "geometry": {"type": "Point", "coordinates": [16.371, 48.208]}, "properties": {}}
        self.vegetation = SimpleNamespace(
            get_area=lambda *a, **k: SimpleNamespace(features={"t": tree}, failed_tiles=[])
        )

    def preview_area(self, polygon, **kw):
        self.kw = kw
        return super().preview_area(polygon, **kw)


TERRAIN = {"t": [-400, -400, 50, 400, -400, 50, 400, 400, 50, -400, -400, 50, 400, 400, 50, -400, 400, 50]}


def test_radius_analyses_the_public_buildings_without_own_ones() -> None:
    client = ContextClient()
    out = run.run_analysis("ground", "svf", {}, 16.371, 48.208, client=client, radius_m=100, return_context=True)
    assert out["tokens"] == 10 and len(out["context_m"]) == 1
    assert any(w.startswith("Area: 200 x 200 m (radius 100 m") for w in out["warnings"])


def test_public_trees_and_buildings_stand_on_the_terrain() -> None:
    out = run.run_analysis("ground", "svf", {"b": box_soup(-10, -10, 50, 20, 20, 15)}, 16.371, 48.208,
                           client=ContextClient(), fetch_context=True, terrain_m=TERRAIN, return_context=True)
    assert out["trees_z"] == pytest.approx([50.0])
    context = next(iter(out["context_m"].values()))
    assert min(context[2::3]) == pytest.approx(50.0)
