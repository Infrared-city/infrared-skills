"""The Rhino 7 bridge without Rhino: the rules of ir_rhino7, the files of the worker, its preview."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List

import numpy as np
import pytest

from ir_rhino import gh, own_inputs, worker
from ir_rhino.site import Site, north_rad, site_from_anchor
from ir_rhino7 import rules

BOX_V = [(x, y, z) for z in (0, 15) for y in (0, 20) for x in (0, 20)]
BOX_F = [(0, 1, 3), (0, 3, 2), (4, 6, 7), (4, 7, 5), (0, 4, 5), (0, 5, 1),
         (2, 3, 7), (2, 7, 6), (0, 2, 6), (0, 6, 4), (1, 5, 7), (1, 7, 3)]
ANCHOR = {"unit_m": 1.0, "is_set": True, "lon": 16.37, "lat": 48.2, "north": [0, 1], "base": [0, 0, 0]}


def test_the_rhino7_rules_are_the_rules_of_rhino_8_and_9() -> None:
    for seen in (None, "svf", "svf run"):
        for text in ("svf", "svf run", "utci run"):
            for running in (False, True):
                paid = rules.is_paid(text)
                assert rules.decide(seen, text, paid, running) == gh.decide(seen, text, paid, running)
    assert rules.is_paid("SVF Run") and not rules.is_paid("svf") and not rules.is_paid("svf runway")


def test_the_site_of_the_anchor_is_the_site_of_rhino() -> None:
    site = site_from_anchor(0.001, True, 16.37, 48.2, (1.0, 0.0), (1000.0, 2000.0, 0.0))
    assert site == Site(16.37, 48.2, north_rad(1.0, 0.0), (1000.0, 2000.0, 0.0), 0.001, "rhino")
    by_command = site_from_anchor(1.0, False, command_lat=47.0, command_lon=15.4)
    assert (by_command.lon, by_command.lat, by_command.source) == (15.4, 47.0, "command")
    with pytest.raises(ValueError, match="no location"):
        site_from_anchor(1.0, False)
    with pytest.raises(ValueError, match="both lat and lon"):
        site_from_anchor(1.0, True, command_lat=47.0)


def test_raw_trees_and_ground_rings_become_site_metres() -> None:
    site = Site(16.37, 48.2, 0.0, (0.0, 0.0, 0.0), 0.001)  # a model in millimetres
    trees, skipped = own_inputs.trees_from_raw(
        [["p", 1000, 2000, 0], ["c", 0, 0, 0, 1500], ["b", 0, 0, 0, 4000, 2000, 9000], None], site)
    assert skipped == 1
    assert trees[0] == pytest.approx((1.0, 2.0, None, None))
    assert trees[1][3] == pytest.approx(3.0) and trees[2][2:] == pytest.approx((9.0, 3.0))
    square = [[0, 0, 0], [10000, 0, 0], [10000, 10000, 0], [0, 10000, 0]]
    ground, left_out = own_inputs.ground_from_rings([[square], []], ["Water"], site)
    assert left_out == 1 and ground["water"][0][2] == pytest.approx((10.0, 10.0))
    with pytest.raises(ValueError, match="material input"):
        own_inputs.ground_from_rings([[square]], [], site)


def test_a_mesh_file_has_one_group_per_colour_with_its_own_faces(tmp_path: Path) -> None:
    tri = np.arange(4 * 9, dtype=np.float64).reshape(4, 3, 3)
    rgb = np.array([[9, 9, 9], [1, 2, 3], [9, 9, 9], [1, 2, 3]])
    desc = worker.write_mesh(str(tmp_path), "m", tri, rgb)
    assert desc["groups"] == [[1, 2, 3, 2], [9, 9, 9, 2]]
    v = np.fromfile(tmp_path / "m.v", dtype="<f8").reshape(-1, 3, 3)
    f = np.fromfile(tmp_path / "m.f", dtype="<i4").reshape(-1, 4)
    offsets = rules.group_offsets(desc["groups"])
    assert offsets == [(0, 0, 2), (144, 32, 2)]
    assert (tmp_path / "m.v").stat().st_size == 72 * 4 and (tmp_path / "m.f").stat().st_size == 16 * 4
    assert np.array_equal(v[0], tri[1]) and np.array_equal(v[2], tri[0])  # sorted by colour, stable
    assert f.tolist() == [[0, 1, 2, 2], [3, 4, 5, 5], [0, 1, 2, 2], [3, 4, 5, 5]]
    assert worker.write_mesh(str(tmp_path), "none", None, None) is None


def test_tree_sizes_types_terrain_and_grounds_come_together(tmp_path: Path) -> None:
    site = Site(16.37, 48.2, 0.0, (0.0, 0.0, 0.0), 0.001)
    square = [[[0, 0, 0], [10000, 0, 0], [10000, 10000, 0], [0, 10000, 0]]]
    epw = tmp_path / "own.epw"
    epw.write_text("x")
    raw = {"buildings": {"a": [0, 0, 0, 1000, 0, 0, 0, 1000, 0]}, "terrain": {"t": [0, 0, 0, 1000, 0, 0, 0, 1000, 0]},
           "trees": [["p", 0, 0, 0], ["c", 0, 0, 0, 1500]], "tree_height": [12], "tree_type": ["conifer", "Quercus robur"],
           "ground": [square], "materials": ["water"], "ground_sets": {"water": [square], "asphalt": [square]},
           "epw": '"%s"' % epw, "skipped": 2, "terrain_skipped": 1}
    buildings, own, notes = own_inputs.assemble(raw, site)
    assert buildings["a"] == own["terrain_m"]["t"] == pytest.approx([0, 0, 0, 1, 0, 0, 0, 1, 0])
    assert own["trees_m"][0] == pytest.approx((0, 0, 12.0, None, "conifer"))
    assert own["trees_m"][1][2:] == (12.0, pytest.approx(3.0), "Quercus robur")  # the crown stays of the circle
    assert {m: len(r) for m, r in own["ground_m"].items()} == {"water": 2, "asphalt": 1}
    assert own["epw"] == str(epw) and len(notes) == 2
    for wrong, message in (({"tree_height": [1, 2, 3]}, "3 value"), ({"tree_crown": [-1]}, "above 0"),
                           ({"epw": "C:/none.epw"}, "no file")):
        with pytest.raises(ValueError, match=message):
            own_inputs.assemble(dict(raw, **wrong), site)


def _job(tmp_path: Path, command: str) -> Path:
    np.asarray(BOX_V, dtype="<f4").tofile(tmp_path / "buildings.v")
    np.asarray(BOX_F, dtype="<i4").tofile(tmp_path / "buildings.f")
    request = {"mode": "preview", "command": command, "buildings": [{"name": "gh-0", "nv": 8, "nf": 12}],
               "skipped": 1, "describe": "2 item(s)", "anchor": ANCHOR, "trees": [], "ground": [],
               "materials": [], "key": "k"}
    (tmp_path / "request.json").write_text(json.dumps(request))
    return tmp_path


def test_the_buildings_files_give_the_triangles(tmp_path: Path) -> None:
    job = _job(tmp_path, "svf")
    soups = worker.read_meshes(str(job), "buildings", [{"name": "gh-0", "nv": 8, "nf": 12}])
    xyz = np.asarray(soups["gh-0"]).reshape(-1, 3, 3)
    assert xyz.shape == (12, 3, 3) and xyz[0].tolist() == [[0, 0, 0], [20, 0, 0], [20, 20, 0]]


def test_a_preview_answers_with_lines_and_flags(tmp_path: Path, monkeypatch: Any) -> None:
    seen: List[Dict[str, Any]] = []

    def run(surface: str, analysis: str, buildings: Any, lon: float, lat: float, **kw: Any) -> Dict[str, Any]:
        seen.append({"surface": surface, "buildings": buildings, **kw})
        return {"status": "Preview only: 1 tile(s), 1 job(s), about 10 tokens. Add the word run to the "
                          "command to run it.",
                "warnings": ["Warning: a test warning."], "tokens": 10, "ran": False}

    monkeypatch.setattr("ir_dynamo.run.run_analysis", run)
    monkeypatch.setattr("ir_rhino.entry.LOG_FILE", str(tmp_path / "runs.log"))
    job = _job(tmp_path, "svf")
    assert worker.main(str(job), str(tmp_path / "state")) == 0
    response = json.loads((job / "response.json").read_text())
    assert seen[0]["surface"] == "ground" and seen[0]["preview_only"]
    assert len(seen[0]["buildings"]["gh-0"]) == 12 * 9
    assert response["tokens"] == 10 and response["message"] == "preview: 10 tokens"
    assert "Left out 1 input(s) of geometry: not a solid or mesh." in response["lines"]
    assert ["warning", "[ground] Warning: a test warning."] in response["flags"]
    assert "[gh7] preview" in (tmp_path / "runs.log").read_text()


def test_a_bad_command_is_an_error_line(tmp_path: Path) -> None:
    job = _job(tmp_path, "svf facdes")
    response = worker.handle(json.loads((job / "request.json").read_text()), str(job), str(tmp_path))
    assert response["message"] == "error" and response["lines"][0].startswith("Command error")
    assert worker.flags(response["lines"])[0][0] == "error"


def test_a_paid_result_is_saved_and_never_paid_twice(tmp_path: Path, monkeypatch: Any) -> None:
    paid: List[str] = []

    def run(surface: str, analysis: str, buildings: Any, lon: float, lat: float, **kw: Any) -> Dict[str, Any]:
        out = {"status": "Done.", "warnings": [], "tokens": 10, "ran": False, "title": "SVF", "unit": "%",
               "analysis_type": "sky-view-factors"}
        if not kw["preview_only"]:
            paid.append(surface)
            kw["on_status"]("job ids: abc, def")
            out.update(ran=True, result={"kind": "points", "points": [[0, 0, 0], [1, 0, 0]], "values": [10.0, 60.0],
                                         "cell_m": 1.0, "legend_min": 10.0, "legend_max": 60.0})
        return out

    monkeypatch.setattr("ir_dynamo.run.run_analysis", run)
    monkeypatch.setattr("ir_rhino.entry.LOG_FILE", str(tmp_path / "runs.log"))
    monkeypatch.setattr("ir_rhino.saved.FOLDER", str(tmp_path / "results"))

    def solve(command: str, mode: str, state: str) -> Dict[str, Any]:
        job = _job(tmp_path, command)
        request = dict(json.loads((job / "request.json").read_text()), mode=mode, button=True)
        return worker.handle(request, str(job), str(tmp_path / state))

    first = solve("svf", "preview", "one")
    assert not paid and "is_result" not in first
    done = solve("svf run", "run", "one")
    assert paid == ["ground"] and done["is_result"] and done["complete"]
    assert "[ground] Jobs: abc, def" in done["lines"]
    table = next((tmp_path / "results").glob("*-ground.csv")).read_text(encoding="utf-8-sig").splitlines()
    assert table == ["x,y,z,value (%)", "0.0000,0.0000,0.0000,10", "1.0000,0.0000,0.0000,60"]
    # The same inputs: the kept result, also in a new component (its own state), with a new legend.
    for command, mode, state in (("svf run", "run", "one"), ("svf", "preview", "one"), ("svf run", "run", "two"),
                                 ("svf legend 0-80", "preview", "two"), ("show-last", "preview", "three")):
        again = solve(command, mode, state)
        assert again["is_result"] and again["values"]["count"] == 2, command
    assert paid == ["ground"]
    # Its file deleted: the same inputs run again.
    for path in (tmp_path / "results").iterdir():
        path.unlink()
    solve("svf run", "run", "one")
    assert paid == ["ground", "ground"]


def test_a_note_is_a_remark_and_not_a_warning() -> None:
    assert worker.flags(["[ground] Note: the ground materials (water 1) are not used here."])[0][0] == "remark"
