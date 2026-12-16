"""Every paid result, saved on disk: a file to draw it again for free, and a CSV of its values.

The folder is ``~/.infrared/results``. One run writes

* ``<time>-<key>.json.gz``: the result, the context and the lines (``load`` reads it back);
* ``<time>-<key>-<target>.csv``: one row per ground cell or facade triangle: x, y, z in model
  units and the value.

``key`` is the key of the inputs (``gh._key``): the same geometry, command and SDK version find
their file again (``find``). Nothing is deleted here; delete old files by hand. No Rhino import.
"""

from __future__ import annotations

import csv
import datetime
import glob
import gzip
import json
import os
from dataclasses import asdict
from typing import Any, Dict, List, Optional

import numpy as np

from .site import Site, site_m_to_model

FOLDER = os.path.join(os.path.expanduser("~"), ".infrared", "results")
FORMAT = 1  # change it when the file changes shape: other formats are not read
ENDING = ".json.gz"


def _plain(value: Any) -> Any:
    """numpy -> JSON types (``default`` of ``json.dump``)."""
    if hasattr(value, "tolist"):
        return value.tolist()
    raise TypeError("%s is not saved" % type(value).__name__)


def save(kept: Dict[str, Any], site: Site) -> List[str]:
    """Write one kept result (``gh_results.keep``). The lines for the log; a disk error is a line."""
    try:
        os.makedirs(FOLDER, exist_ok=True)
        stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
        name = os.path.join(FOLDER, "%s-%s" % (stamp, str(kept["key"])[:12]))
        data = {k: kept.get(k) for k in ("key", "text", "results", "context", "layers", "lines", "complete")}
        data.update(format=FORMAT, site=asdict(site))
        with gzip.open(name + ENDING + ".tmp", "wt", encoding="utf-8") as handle:
            json.dump(data, handle, default=_plain)
        os.replace(name + ENDING + ".tmp", name + ENDING)
        lines = ["Saved: %s (the command show-last draws the last one again, free)." % (name + ENDING)]
        for surface, result, _, unit in kept["results"]:
            path = "%s-%s.csv" % (name, surface)
            _write_csv(path, result, unit, site)
            lines.append("Values of %s: %s" % (surface, path))
        kept["file"] = name + ENDING
        return lines
    except (OSError, TypeError, ValueError) as error:  # the result is still on the screen
        return ["Warning: the result could not be saved in %s: %s" % (FOLDER, error)]


def _write_csv(path: str, result: Dict[str, Any], unit: str, site: Site) -> None:
    if result["kind"] == "points":
        at = np.asarray(result["points"], dtype=np.float64).reshape(-1, 3)
    else:
        at = np.asarray(result["triangles"], dtype=np.float64).reshape(-1, 3, 3).mean(axis=1)
    xyz = site_m_to_model(at.reshape(-1), site).reshape(-1, 3)
    with open(path, "w", encoding="utf-8-sig", newline="") as handle:  # the BOM: Excel reads the unit
        out = csv.writer(handle)
        out.writerow(["x", "y", "z", "value (%s)" % unit if unit else "value"])
        for (x, y, z), value in zip(xyz.tolist(), result["values"]):
            out.writerow(["%.4f" % x, "%.4f" % y, "%.4f" % z, "%.6g" % value])


def newest() -> Optional[str]:
    """The file of the last paid result; None when there is none."""
    files = sorted(glob.glob(os.path.join(FOLDER, "*" + ENDING)))
    return files[-1] if files else None


def find(key: str) -> Optional[str]:
    """The newest file of a run with this key; None when there is none."""
    files = sorted(glob.glob(os.path.join(FOLDER, "*-%s%s" % (key[:12], ENDING))))
    return files[-1] if files else None


def load(path: str) -> Optional[Dict[str, Any]]:
    """``{"kept": ..., "site": Site}`` of a saved file, not coloured yet; None when it cannot be read."""
    try:
        with gzip.open(path, "rt", encoding="utf-8") as handle:
            data = json.load(handle)
        if data.pop("format", None) != FORMAT:
            return None
        where = data.pop("site")
        site = Site(**dict(where, base=tuple(where["base"])))
        data["results"] = [tuple(r) for r in data["results"]]
        if data.get("context") is not None:
            data["context"] = np.asarray(data["context"], dtype=np.float64).reshape(-1, 3, 3)
        layers = data.get("layers")
        if layers:
            layers["trees"] = np.asarray(layers["trees"], dtype=np.float64).reshape(-1, 5)
            layers["ground"] = {
                m: [[np.asarray(r, dtype=np.float64) for r in rings] for rings in polygons]
                for m, polygons in layers["ground"].items()
            }
        return {"kept": dict(data, file=path), "site": site}
    except (OSError, EOFError, KeyError, TypeError, ValueError):
        return None
