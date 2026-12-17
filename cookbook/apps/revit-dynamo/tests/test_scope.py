"""What is sent as buildings; the run area; the lines about them."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import numpy as np
import pytest
from boxes import box_soup, surface_result
from infrared_sdk import lon_lat_to_local_points, polygon_origin

from ir_dynamo import frame, grid_check, payloads, results, run, summary
from ir_revit import revit_filters, revit_legend, revit_results, revit_selection

LON, LAT = 16.3701, 48.1983
BOX = (-10.0, -10.0, 10.0, 10.0)


class _TileClient:
    """``preview_area`` with 512 m tiles from the SW corner (the SDK grid of svf)."""

    def preview_area(self, polygon: Any, analysis_type: str) -> Any:
        ring = polygon["coordinates"][0]
        meters = lon_lat_to_local_points(polygon_origin(polygon), [p[:2] for p in ring])
        size = meters.max(axis=0) - meters.min(axis=0)
        count = int(np.ceil(size[0] / 512.0) * np.ceil(size[1] / 512.0))
        return SimpleNamespace(tile_count=count)


def test_the_context_margin_fills_the_tile_for_the_same_cost() -> None:
    kind, client = "sky-view-factors", _TileClient()
    small = frame.make_frame(LON, LAT, BOX, 30.0)
    margin = frame.fill_buffer(LON, LAT, BOX, 30.0, kind, client)
    filled = frame.make_frame(LON, LAT, BOX, margin)
    count = frame.tile_count
    assert count(client, small.polygon, kind) == count(client, filled.polygon, kind) == 1
    assert 490.0 < filled.size_m[0] < 512.0  # one more metre of margin is a second tile
    wide = frame.make_frame(LON, LAT, BOX, margin + 8.0)
    assert count(client, wide.polygon, kind) > 1


class _Client:
    def preview_area(self, polygon: Any, **kw: Any) -> Any:
        if "buildings" in kw:  # the tile count of fill_buffer sends none
            self.buildings = kw["buildings"]
        return SimpleNamespace(
            tile_count=1, would_bill_jobs=1, estimated_cost_tokens=10, sensor_count=None
        )


def test_the_buildings_are_sent_and_size_the_area() -> None:
    client = _Client()
    own = {"b1": box_soup(-10, -10, 0, 20, 20, 15)}
    out = run.run_analysis("ground", "svf", own, LON, LAT, client=client)
    assert sorted(client.buildings) == ["b1"]
    assert (
        out["warnings"][0]
        == "Area: 80 x 80 m (the selection and a margin of 30 m; set it with the word margin)."
    )
    out = run.run_analysis("ground", "svf", own, LON, LAT, buffer_m=100.0, client=client)
    assert out["warnings"][0] == "Area: 220 x 220 m (the selection and a margin of 100 m)."


def test_a_ground_run_warns_when_most_of_the_area_is_under_buildings() -> None:
    client = _Client()
    own = {
        "b1": box_soup(-10, -10, 8, 20, 20, 15),
        "podium": box_soup(-60, -60, 8, 120, 120, 2.0),
    }  # not flat
    out = run.run_analysis("ground", "wind", own, LON, LAT, buffer_m=5.0, client=client)
    warning = [w for w in out["warnings"] if "of the area is under buildings" in w]
    # 120 x 120 m of a 130 x 130 m area: 85 %, a little more on 2 m cells.
    assert len(warning) == 1 and warning[0].startswith("Warning: 8")
    out = run.run_analysis("ground", "wind", {"b1": own["b1"]}, LON, LAT, client=client)
    assert not any("of the area is under buildings" in w for w in out["warnings"])


FLAT_CITY = {
    "b1": box_soup(-10, -10, 0, 20, 20, 15),
    "road": box_soup(-40, -40, 0, 80, 6, 0.3),  # an imported road: flat
    "lawn": box_soup(20, 20, -0.5, 10, 10, 1.2),  # 0.7 m above the ground: flat
    "wall": box_soup(-30, 20, 0, 10, 0.3, 1.5),  # 1.5 m: not flat
}


def test_a_ground_run_leaves_out_the_selected_parts_that_lie_flat_on_the_ground() -> None:
    client = _Client()
    out = run.run_analysis("ground", "svf", FLAT_CITY, LON, LAT, client=client)
    lines = out["warnings"]
    first = [i for i, w in enumerate(lines) if w.startswith("Left out of the ground run")]
    assert len(first) == 1 and "24 triangle(s)" in lines[first[0]]
    assert lines[first[0] + 1] == "  2 whole element(s) (ids road, lawn)."
    assert sorted(client.buildings) == ["b1", "wall"]
    out = run.run_analysis("facades", "svf", FLAT_CITY, LON, LAT, client=client)
    assert not any("Left out of the ground run" in w for w in out["warnings"])
    assert sorted(client.buildings) == ["b1", "lawn", "road", "wall"]  # facades: all sent


def test_a_layer_element_keeps_its_high_parts() -> None:
    # One element of an imported layer: a pavement and a platform on a viaduct.
    client = _Client()
    layer = box_soup(-40, -40, 0, 30, 4, 0.2) + box_soup(10, 10, 8, 20, 4, 0.5)
    own = {"b1": FLAT_CITY["b1"], "layer": layer}
    out = run.run_analysis("ground", "svf", own, LON, LAT, client=client)
    assert sorted(client.buildings) == ["b1", "layer"]
    assert "  1 element(s) in part; the rest of each is sent (ids layer)." in out["warnings"]


def test_a_selection_of_flat_elements_only_is_sent_with_a_warning() -> None:
    client = _Client()
    out = run.run_analysis("ground", "svf", {"road": FLAT_CITY["road"]}, LON, LAT, client=client)
    assert sorted(client.buildings) == ["road"]
    assert any(w.startswith("Warning: every selected element lies flat") for w in out["warnings"])


def test_the_public_buildings_come_back_only_when_asked() -> None:
    class _WithContext(_Client):
        def __init__(self) -> None:
            tri = {
                "coordinates": [0, 0, 0, 10, 0, 0, 0, 10, 0, 0, 0, 12],
                "indices": [0, 1, 2, 0, 1, 3],
            }
            self.buildings = SimpleNamespace(
                get_area=lambda polygon, **kw: SimpleNamespace(buildings={"p1": tri})
            )

    own = {"b1": box_soup(-10, -10, 0, 20, 20, 15)}
    out = run.run_analysis(
        "ground", "svf", own, LON, LAT, fetch_context=True, client=_WithContext()
    )
    assert out["context_m"] == {}  # Revit: not asked
    out = run.run_analysis(
        "ground",
        "svf",
        own,
        LON,
        LAT,
        fetch_context=True,
        client=_WithContext(),
        return_context=True,
    )
    soup = out["context_m"]["ctx-p1"]
    assert len(soup) == 18 and max(soup[2::3]) == 12.0  # two triangles, Revit-frame metres


def _facade_result() -> Any:
    # Three surfaces, one triangle in each cell. The cell of value 20 is 500 m east.
    def wall(x: float, cells: int) -> Any:
        tris = [[(i, 0), (i + 1, 0), (i, 1)] for i in range(cells)]
        return ((x, 6.0, 0.0), (1, 0, 0), (0, 0, 1), cells, 1, tris)

    return surface_result([wall(5.0, 1), wall(505.0, 1), wall(5.0, 2)], [10.0, 20.0, 30.0, 40.0])


def test_facade_cells_outside_the_area_are_left_out() -> None:
    f = frame.make_frame(LON, LAT, BOX, 5.0)
    out = results.facade_triangles(f, _facade_result(), box_m=f.size_m)
    assert out["values"] == [10.0, 30.0, 40.0]  # 20 is outside the area
    assert out["left_out"] == {"outside": 1}
    assert (out["legend_min"], out["legend_max"]) == (10.0, 40.0)


def test_the_grid_check_counts_only_buildings_inside_the_area() -> None:
    f = frame.make_frame(LON, LAT, BOX, 5.0)  # a 30 x 30 m area
    grid = np.zeros((512, 512))
    grid[30:, :] = np.nan
    grid[:, 30:] = np.nan  # the server gives no value outside the area
    grid[10:20, 10:20] = np.nan  # the building of the selection
    ring = f.polygon["coordinates"][0]
    lons, lats = [p[0] for p in ring], [p[1] for p in ring]
    step_lon, step_lat = (max(lons) - min(lons)) / 30.0, (max(lats) - min(lats)) / 30.0
    bounds = (min(lons), min(lats), min(lons) + 512 * step_lon, min(lats) + 512 * step_lat)
    result = SimpleNamespace(physical_grid=lambda: grid, bounds=bounds)

    def roof(x0: float, y0: float, x1: float, y1: float) -> dict:
        xyz = [x0, y0, 9.0, x1, y0, 9.0, x1, y1, 9.0, x0, y1, 9.0]
        return {"coordinates": xyz, "indices": [0, 1, 2, 0, 2, 3]}

    # The roof sent is one cell east of the hole: a shift of one cell fits better, and the
    # context building far outside the area must not hide that.
    buildings = {"own": roof(11, 10, 21, 20), "ctx-1": roof(100, 100, 400, 400)}
    lines = grid_check.alignment_lines(f, result, buildings)
    assert "SDK rule: 90 %; best: x +1, y +0 cell(s): 100 %" in lines[0]
    assert lines[-1].startswith("Warning:")


def test_the_revit_default_location_gives_a_warning() -> None:
    assert payloads.default_location_note(42.41486, -71.25807, "revit")[0].startswith("Warning:")
    assert payloads.default_location_note(42.41486, -71.25807, "override") == []
    assert payloads.default_location_note(48.1983, 16.3701, "revit") == []


def test_warnings_first_keeps_the_order_of_the_rest() -> None:
    lines = [
        "a",
        "[ground] Warning: x",
        "b",
        "Weather: station S, 33 km. Warning: that is far.",
        "Error on facades: y",
    ]
    out = summary.warnings_first(lines)
    assert out[0] == "Warnings (3):" and out[4:] == ["---", "a", "b"]
    assert summary.warnings_first(["a", "b"]) == ["a", "b"]


def test_a_legend_view_gets_a_legal_unique_name() -> None:
    label = "daylight facades months 1-12 hours 8-18 run (2026-11-12 14.41)"
    name = revit_legend.view_name("facades", label, [])
    assert name == "Infrared legend - facades - " + label
    assert revit_legend.view_name("facades", "a:b;c", [name]) == "Infrared legend - facades - a-b-c"
    assert revit_legend.view_name("facades", label, [name]) == name + " (2)"


def test_a_shape_tells_its_run_and_its_target() -> None:
    label = "solar both run (2026-11-13 09.10)"
    ground = revit_results.shape_label("ground", label)
    assert ground == "ground - " + label and revit_results.shape_label("ground", "") == ""
    # The two shapes of a `both` run have their own text, so each has its own filter.
    assert ground != revit_results.shape_label("facades", label)
    assert revit_results.target_of("ground", label) == "ground"
    assert revit_results.target_of("kept", ground) == "ground"  # the tag of an earlier version
    assert revit_results.target_of("kept", label) == ""
    # Drawn again (show-last): the shape of the same run and target is replaced, no other.
    assert revit_results.same_run(ground, "ground", "ground", label)
    assert revit_results.same_run(label, "ground", "ground", label)  # drawn by an earlier version
    assert not revit_results.same_run(ground, "ground", "facades", label)
    assert not revit_results.same_run(label, "kept", "ground", label)
    assert not revit_results.same_run(
        ground, "ground", "ground", "wind 5 25 run (2026-11-13 09.20)"
    )
    assert not revit_results.same_run("", "kept", "ground", "")


def test_a_legend_view_has_the_run_in_its_name() -> None:
    old, new = "wind 5 25 run (2026-11-13 09.10)", "daylight ground run (2026-11-13 09.20)"
    base, name = "Infrared legend - ground", "Infrared legend - ground - " + old
    assert revit_legend.view_name("ground", old, []) == name
    assert revit_legend.view_name("ground", "", []) == base  # a result without a label
    # The view of the result in the model: by its label, the last one of that label.
    assert revit_legend.current_view_name("ground", old, [base, name]) == name
    assert (
        revit_legend.current_view_name("ground", old, [name, name + " (2)", name + " (x)"])
        == name + " (2)"
    )
    # A view of an earlier version has the target only. The view of another run is not it.
    other = "Infrared legend - ground - " + new
    assert revit_legend.current_view_name("ground", old, [base, other]) == base
    assert revit_legend.current_view_name("ground", old, [other]) == ""
    assert revit_legend.current_view_name("ground", "", [name]) == ""


def test_each_result_label_has_one_view_filter() -> None:
    old = "wind 5 25 run (2026-11-13 09.10)"
    new = "facades - daylight facades months 1-12 run (2026-11-13 09.20)"
    assert revit_filters.filter_name("a:b;c") == "Infrared result - a-b-c"
    create, delete = revit_filters.plan([old, new, new, ""], [])
    assert create == {"Infrared result - " + old: old, "Infrared result - " + new: new}
    assert delete == []
    # The result of `old` is gone: its filter goes. A filter of the user stays.
    existing = ["Infrared result - " + old, "Infrared result - " + new, "Walls 200"]
    assert revit_filters.plan([new], existing) == ({}, ["Infrared result - " + old])


def test_a_selected_result_shape_does_not_replace_the_last_selection(monkeypatch: Any) -> None:
    # Live run 2026-11-19: select (a mass and a floor), then a click on the result.
    shape = SimpleNamespace(ApplicationId=revit_results.APP_ID)
    mass, floor = SimpleNamespace(ApplicationId=None), SimpleNamespace(ApplicationId=None)
    saved: dict = {"picks": ([mass, floor], [])}
    monkeypatch.setattr(revit_selection, "_saved", lambda doc: saved["picks"])
    monkeypatch.setattr(
        revit_selection, "_remember", lambda doc, h, links: saved.update(picks=(h, links))
    )
    monkeypatch.setattr(revit_selection, "_current", lambda doc: ([shape], []))
    host, linked, notes = revit_selection.read(None)
    assert host == [mass, floor] and saved["picks"] == ([mass, floor], [])
    assert notes[0].startswith(
        "The selection in Revit holds only 1 Infrared result shape(s): the last"
    )
    # A building with the shape: the building is the new selection, the shape is left out.
    monkeypatch.setattr(revit_selection, "_current", lambda doc: ([shape, mass], []))
    assert revit_selection.read(None) == ([mass], [], []) and saved["picks"] == ([mass], [])
    # Nothing saved: the shape goes on, and the run says that it is not a building.
    saved["picks"] = ([], [])
    monkeypatch.setattr(revit_selection, "_current", lambda doc: ([shape], []))
    assert revit_selection.read(None) == ([shape], [], [])


def test_the_last_selection_is_kept_for_its_own_model(tmp_path: Any) -> None:
    path = str(tmp_path / "sub" / "selection.json")
    assert revit_selection.recall(path, "a.rvt") is None
    revit_selection.remember(path, "a.rvt", ["u1", "u2"], [["link", "u3"]])
    assert revit_selection.recall(path, "a.rvt") == {
        "host": ["u1", "u2"],
        "linked": [["link", "u3"]],
    }
    assert revit_selection.recall(path, "b.rvt") is None


def test_the_new_shape_of_a_run_is_not_deleted_with_the_old_one(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The display builds the new shape first; it carries the comment of the run too."""

    class Id:
        def __init__(self, value: int) -> None:
            self.value = value

        def __eq__(self, other: object) -> bool:
            return isinstance(other, Id) and other.value == self.value

    class Shape:
        def __init__(self, value: int) -> None:
            self.Id = Id(value)

    class Doc:
        def __init__(self) -> None:
            self.deleted: list = []

        def Delete(self, element_id: Any) -> None:
            self.deleted.append(element_id.value)

    label = "svf run (2026-12-02 10.00.10)"
    comment = revit_results.shape_label("ground", label)
    old, new = Shape(1), Shape(2)
    monkeypatch.setattr(
        revit_results, "results", lambda _doc: [(old, comment, "ground"), (new, comment, "ground")]
    )
    doc = Doc()
    assert revit_results.delete_same_run(doc, "ground", label, skip=new.Id) == 1
    assert doc.deleted == [1]
    doc = Doc()
    assert revit_results.delete_same_run(doc, "ground", label) == 2  # no skip: both go
