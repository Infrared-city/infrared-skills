"""The site maths and the lines of a preview, without Rhino and without the API."""

from __future__ import annotations

import math
from typing import Any, Dict, List

import numpy as np
import pytest
from boxes import box_soup

from ir_dynamo import command
from ir_rhino import core
from ir_rhino.site import Site, model_to_site_m, north_rad, site_m_to_model


def test_north_on_plus_y_is_no_turn_and_east_is_a_quarter() -> None:
    assert north_rad(0.0, 1.0) == pytest.approx(0.0)
    # True north along the model +x: the model turns a quarter counter-clockwise.
    assert north_rad(1.0, 0.0) == pytest.approx(math.pi / 2)
    assert north_rad(0.0, 0.0) == 0.0


def test_model_and_site_frames_go_both_ways() -> None:
    # A model in millimetres, the EarthAnchorPoint at (1000, 2000, 0), true north along +x.
    site = Site(16.37, 48.2, north_rad(1.0, 0.0), (1000.0, 2000.0, 0.0), 0.001, "rhino")
    model = [1000.0 + 5000.0, 2000.0, 3000.0]  # 5 m along the model +x, which is north
    out = model_to_site_m(model, site)
    assert out == pytest.approx([0.0, 5.0, 3.0])
    assert site_m_to_model(out, site) == pytest.approx(model)


def _fake_run(seen: List[Dict[str, Any]]) -> Any:
    def run(surface: str, analysis: str, buildings: Any, lon: float, lat: float, **kw: Any) -> Dict[str, Any]:
        seen.append({"surface": surface, "analysis": analysis, "lon": lon, **kw})
        return {
            "status": "Preview only: 1 tile(s), 1 job(s), about 10 tokens. Add the word run to the command to run it.",
            "warnings": ["Area: 80 x 80 m (the selection and a margin of 30 m)."],
            "cost": "1 tile(s)",
            "tokens": 10,
            "ran": False,
        }

    return run


def test_a_preview_gives_the_revit_lines() -> None:
    seen: List[Dict[str, Any]] = []
    cmd = command.parse("svf both")
    site = Site(16.37, 48.2)
    own = {"b1": box_soup(-10, -10, 0, 20, 20, 15)}
    lines, outs = core.analyse(cmd, own, site, run=_fake_run(seen))
    assert [s["surface"] for s in seen] == ["ground", "facades"]
    assert all(s["preview_only"] for s in seen) and seen[0]["lon"] == 16.37
    assert lines[0].startswith("Location: lon 16.37000, lat 48.20000 (rhino)")
    assert any(line.startswith("Preview of both targets:") for line in lines)
    out = core.finish(cmd, lines)
    assert out[0] == "Command: svf both preview"
    assert out[-1] == "To run it (paid): svf both run"


def test_an_error_on_one_target_is_a_line() -> None:
    def fail(*args: Any, **kw: Any) -> Dict[str, Any]:
        raise ValueError("No building has a usable triangle above the ground.")

    cmd = command.parse("svf run")
    lines, outs = core.analyse(cmd, {"b": box_soup(0, 0, -20, 1, 1, 1)}, Site(16.37, 48.2), run=fail)
    assert outs == {} and lines[-1] == "Error on ground: No building has a usable triangle above the ground."
    assert np.isfinite(len(lines))


def test_margin_is_not_set_in_rhino() -> None:
    seen: List[Dict[str, Any]] = []
    cmd = command.parse("svf margin 50")
    lines, outs = core.analyse(cmd, {"b1": box_soup(-10, -10, 0, 20, 20, 15)}, Site(16.37, 48.2), run=_fake_run(seen))
    assert "buffer_m" not in seen[0]
    assert "Warning: margin is not in the Rhino version; the default area is used." in lines


def test_trees_and_ground_go_to_every_target() -> None:
    seen: List[Dict[str, Any]] = []
    trees = [(1.0, 2.0, None, None)]
    ground = {"water": [[(0.0, 0.0), (5.0, 0.0), (5.0, 5.0)]]}
    core.analyse(command.parse("svf both"), {"b1": box_soup(-10, -10, 0, 20, 20, 15)}, Site(16.37, 48.2),
                 trees_m=trees, ground_m=ground, run=_fake_run(seen))
    assert [s["trees_m"] for s in seen] == [trees, trees]
    assert all(s["ground_m"] == ground for s in seen)


def test_without_a_legend_word_the_range_is_the_sdk_default() -> None:
    from ir_rhino import shapes

    assert shapes.with_look(command.parse("utci run"), "utci run").legend == "exact"
    assert shapes.with_look(command.parse("utci legend platform"), "utci legend platform").legend == "platform"
    assert shapes.with_look(command.parse("utci trimmed"), "utci trimmed").legend == "trimmed"
    # A new legend or gradient keeps the same result: no new run.
    a = shapes.with_look(command.parse("utci run"), "utci run")
    b = shapes.with_look(command.parse("utci gradient legend trimmed run"), "utci gradient legend trimmed run")
    assert shapes.without_look(a) == shapes.without_look(b) and a != b
    assert shapes.without_look(a) != shapes.without_look(command.parse("utci months jul run"))


def test_the_legend_bar_stands_west_of_the_result_and_its_context_highest_on_top() -> None:
    from ir_dynamo.colors import Bin, Legend
    from ir_rhino.shapes import CHAR_WIDTH, legend_bar

    bins = [Bin((0, 0, 255), 0.0, 0.5), Bin((255, 0, 0), 0.5, 1.0)]
    legend = Legend("sky-view-factors", bins, np.array([0.0, 1.0]), np.array([0, 1]), "registry")
    extent = np.array([[0.0, 0.0, 1.5], [100.0, 50.0, 1.5]])  # 100 m east-west, 50 m north-south
    bar = legend_bar(legend, "", "sky-view-factors, ground", extent)
    assert bar["tri"].shape == (4, 3, 3)  # two triangles per bin
    # East edge of the bar: 4 % of the width west of the result, and room for the tags ("0.5").
    room = (0.3 + CHAR_WIDTH * 3) * bar["size"]
    assert bar["tri"][:, :, 0].max() == pytest.approx(-4.0 - room)
    assert all(t[0] < 0.0 for t in bar["texts"][:-1])  # the tags stay off the result
    assert bar["tri"][:, :, 1].max() == pytest.approx(50.0) and bar["tri"][:, :, 1].min() == pytest.approx(35.0)
    top = bar["tri"][bar["tri"][:, :, 1].mean(axis=1).argmax()]
    assert tuple(bar["rgb"][bar["tri"][:, :, 1].mean(axis=1).argmax()]) == (255, 0, 0) and top[:, 2].max() > 1.5
    assert [t[3] for t in bar["texts"]] == ["0", "0.5", "1", "sky-view-factors, ground"]
    second = legend_bar(legend, "m/s", "wind, facades", extent, slot=1, z=0.0)
    assert second["tri"][:, :, 0].max() == pytest.approx(-26.0 - room) and second["texts"][-1][3] == "wind, facades (m/s)"
    # Context buildings further west: the bar stays west of them too, so they do not hide it.
    beyond = legend_bar(legend, "", "sky-view-factors, ground", extent, west=-30.0)
    assert beyond["tri"][:, :, 0].max() == pytest.approx(-34.0 - room)
    classes = Legend("pedestrian-wind-comfort", bins, np.array([0.0, 1.0]), np.array([0, 1]), "registry",
                     ("A", "B"))
    assert [t[3] for t in legend_bar(classes, "", "pwc, ground", extent)["texts"]] == ["A", "B", "pwc, ground"]


def test_the_new_inputs_reach_the_run_and_the_words_are_of_rhino() -> None:
    seen: List[Dict[str, Any]] = []
    own = {"b1": box_soup(-10, -10, 0, 20, 20, 15)}
    site = Site(16.37, 48.2)
    lines, _ = core.analyse(command.parse("svf facades grid 1"), own, site, epw="a.epw", terrain_m={"t": [0.0] * 9},
                            run=_fake_run(seen))
    assert seen[0]["grid_m"] == 1.0 and seen[0]["terrain_m"] and seen[0]["epw"] == ""
    assert any(line.startswith("Note: the epw file is not used here") for line in lines)
    core.analyse(command.parse("utci"), own, site, epw="a.epw", run=_fake_run(seen))
    core.analyse(command.parse("svf radius 300"), {}, site, run=_fake_run(seen))
    assert seen[1]["epw"] == "a.epw" and seen[1]["radius_m"] is None and seen[2]["radius_m"] == 300.0
    assert "Toposolid" not in core.rhino_words("above it. Model the site as a Toposolid to place them on it.")


def test_the_help_is_about_rhino() -> None:
    from ir_rhino.help_text import help_lines

    text = "\n".join(help_lines())
    assert "Revit" not in text and "radius 300" in text and "pwc" in text and "legend 0-20" in text
