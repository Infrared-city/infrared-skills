"""The export for the platform upload: the files and their lines, without Rhino and without the API."""

from __future__ import annotations

import json
import os
from typing import Any, Dict

import pytest
from boxes import box_soup
from ir_dynamo import command
from ir_rhino import platform_files as pf

LON, LAT = 16.3738, 48.2082


def _own(**kw: Any) -> Dict[str, Any]:
    return dict({"trees_m": [], "ground_m": {}, "terrain_m": {}, "epw": ""}, **kw)


def _l_shape() -> Dict[str, Any]:
    # Two boxes that touch: one L-shaped building, 12 m high, and one free box 30 m high.
    return {"a": box_soup(0, 0, 0, 20, 10, 12) + box_soup(0, 10, 0, 10, 10, 12), "b": box_soup(40, 0, 0, 10, 10, 30)}


def test_the_buildings_are_one_obj_object_and_the_lines_give_the_place() -> None:
    out = pf.build(_l_shape(), _own(), LON, LAT, "site")
    assert list(out.texts) == ["site-buildings.obj"]
    text = out.texts["site-buildings.obj"]
    assert text.count("\no building_model") == 1 and "\nv " in text
    assert any("drag it to lon 16.37" in line for line in out.lines)


def test_geojson_writes_one_footprint_per_building_with_its_height() -> None:
    out = pf.build(_l_shape(), _own(), LON, LAT, "site", geojson=True)
    data = json.loads(out.texts["site-buildings.geojson"])
    heights = sorted(f["properties"]["height_m"] for f in data["features"])
    assert heights == [12.0, 30.0]  # the two boxes of "a" are one outline
    ring = next(f for f in data["features"] if f["properties"]["height_m"] == 12.0)["geometry"]["coordinates"][0]
    assert ring[0] == ring[-1] and len(ring) == 7  # an L: 6 corners, closed
    assert all(abs(lon - LON) < 0.01 and abs(lat - LAT) < 0.01 for lon, lat in ring)
    assert all("material" not in f["properties"] for f in data["features"])  # else it is ground


def test_trees_have_both_sizes_and_ground_has_its_material() -> None:
    trees = [(5.0, 5.0, None, None), (8.0, 2.0, 12.0, 6.0, "conifer"), (9.0, 9.0, 40.0, 6.0, "Quercus robur")]
    ground = {"water": [[(0, 0), (10, 0), (10, 10), (0, 10)]]}
    out = pf.build({}, _own(trees_m=trees, ground_m=ground), LON, LAT, "site")
    assert sorted(out.texts) == ["site-ground.geojson", "site-trees.geojson"]
    props = [f["properties"] for f in json.loads(out.texts["site-trees.geojson"])["features"]]
    assert props[0] == {"height": 6.0, "crownDiameter": 4.0}  # the defaults of a run
    assert props[1]["archetype"] == "conical" and props[2]["species"] == "Quercus robur"
    assert any("1 tree(s)" in line and "8 m and 5 m" in line for line in out.lines)  # 40 m is too high
    feature = json.loads(out.texts["site-ground.geojson"])["features"][0]
    assert feature["properties"] == {"material": "water"}
    assert feature["geometry"]["coordinates"][0][0] == feature["geometry"]["coordinates"][0][-1]


def test_nothing_to_export_is_an_error() -> None:
    with pytest.raises(ValueError, match="Nothing to export"):
        pf.build({}, _own(), LON, LAT, "site")


def test_write_makes_the_folder_and_copies_the_weather(tmp_path: Any) -> None:
    epw = tmp_path / "vienna.epw"
    epw.write_text("LOCATION,Vienna\n")
    out = pf.build(_l_shape(), _own(epw=str(epw)), LON, LAT, "site")
    folder = str(tmp_path / "out")
    lines = pf.write(out, folder)
    assert sorted(os.listdir(folder)) == ["site-buildings.obj", "site-weather.epw"]
    assert lines[0].startswith("Wrote 2 file(s)")


def test_the_export_words() -> None:
    assert command.parse("export geojson").export_format == "geojson"
    assert command.parse("export run").paid  # the run button of Grasshopper writes the files
    assert command.parse("export geojson run").text == "export-obj geojson run"
    with pytest.raises(ValueError, match="geojson goes with export"):
        command.parse("svf geojson")


def test_safe_stem() -> None:
    assert pf.safe_stem(r"C:\work\Vienna site v2.gh") == "Vienna_site_v2"
    assert pf.safe_stem("") == "rhino"


def test_a_dense_ground_outline_is_simplified() -> None:
    import math

    circle = [(9 * math.cos(a), 9 * math.sin(a)) for a in (2 * math.pi * k / 8192 for k in range(8192))]
    out = pf.build({}, _own(ground_m={"water": [circle]}), LON, LAT, "site")
    ring = json.loads(out.texts["site-ground.geojson"])["features"][0]["geometry"]["coordinates"][0]
    assert 20 < len(ring) < 200 and ring[0] == ring[-1]


def test_the_rhino_call_writes_the_buildings(monkeypatch: Any, tmp_path: Any) -> None:
    from ir_rhino import entry, rhino_doc
    from ir_rhino.site import Site

    site = Site(LON, LAT, 0.0, (0.0, 0.0, 0.0), 1.0, "command")
    monkeypatch.setattr(rhino_doc, "read_site", lambda doc, lat, lon: site)
    monkeypatch.setattr(rhino_doc, "collect", lambda doc, items, scope: ({"b": box_soup(0, 0, 0, 10, 10, 20)}, []))
    monkeypatch.setattr(pf, "FOLDER", str(tmp_path))
    monkeypatch.setattr("ir_dynamo.env.setup", lambda *a, **k: "")
    lines = entry._export(command.parse("export geojson"), None, type("Doc", (), {"Path": r"C:\x\tower.3dm"})())
    assert lines[0].startswith("Wrote 1 file(s)") and "tower-buildings.geojson" in lines[0]
    (folder,) = os.listdir(str(tmp_path))
    assert os.listdir(os.path.join(str(tmp_path), folder)) == ["tower-buildings.geojson"]
