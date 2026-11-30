"""Build the libs zip of the Grasshopper component for one Rhino (Windows x64).

Run on any machine that has pip:

    python build_libs.py 7        # Rhino 7 and 8: CPython 3.9, with a bundled Python for Rhino 7
    python build_libs.py 8        # Rhino 8 only: CPython 3.9
    python build_libs.py 9        # Rhino 9: CPython 3.13

It installs ``infrared-sdk[geodata]==1.0.0`` and its dependencies into
``build/rhino<N>/libs`` as wheels for the Python of that Rhino on win_amd64,
copies ``ir_rhino``, ``ir_rhino7``, ``grasshopper`` and, from ``../revit-dynamo``, the
shared core ``ir_dynamo`` and ``ir_revit`` (only its pure ``result_mesh`` is used) beside
them, and writes ``build/infrared-grasshopper-rhino<N>.zip``. Rhino 7 has only
IronPython, which cannot load the SDK: its zip also holds the embeddable CPython 3.9 of
python.org in ``python/``, which the Rhino 7 component starts (``ir_rhino7``). That zip
serves Rhino 8 as well.
The zip has no top folder: the user unzips it into
``%APPDATA%\\Infrared\\rhino-grasshopper\\py<XY>`` (``py39`` or ``py313``), the folder
the component reads. ``build/`` is not committed.

Windows only, as the old .NET plugin: no macOS wheels are built.
"""

from __future__ import annotations

import shutil
import subprocess
import sys
import urllib.request
import zipfile
from pathlib import Path
from typing import Dict, List

HERE = Path(__file__).resolve().parent
APPS = HERE.parent
REQUIREMENT = "infrared-sdk[geodata]==1.0.0"
# Rhino version -> the Python version of its script components.
PYTHONS: Dict[str, str] = {"7": "3.9", "8": "3.9", "9": "3.13"}
OWN_FOLDERS = [
    HERE / "ir_rhino",
    HERE / "ir_rhino7",
    HERE / "grasshopper",
    APPS / "revit-dynamo" / "ir_dynamo",
    APPS / "revit-dynamo" / "ir_revit",
]
# The last 3.9 release with Windows binaries; the same Python as Rhino 8 (3.9).
EMBED_URL = "https://www.python.org/ftp/python/3.9.13/python-3.9.13-embed-amd64.zip"


def pip_install(libs: Path, python: str) -> None:
    """Download the wheels of ``python`` for Windows x64, binary only."""
    command = [
        sys.executable, "-m", "pip", "install",
        "--target", str(libs),
        "--python-version", python,
        "--platform", "win_amd64",
        "--only-binary=:all:",
        "--implementation", "cp",
        "--no-compile",
        REQUIREMENT,
    ]
    subprocess.run(command, check=True)


def wheel_tags(libs: Path) -> List[str]:
    """The tags of every installed wheel, from the ``WHEEL`` files."""
    tags = set()
    for wheel_file in libs.glob("*.dist-info/WHEEL"):
        for line in wheel_file.read_text(encoding="utf-8").splitlines():
            if line.startswith("Tag:"):
                tags.add("%s  %s" % (wheel_file.parent.name, line[4:].strip()))
    return sorted(tags)


def copy_own_code(libs: Path) -> None:
    for source in OWN_FOLDERS:
        shutil.copytree(
            source,
            libs / source.name,
            ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
        )


def bundle_python(libs: Path) -> None:
    """The embeddable Python of python.org in ``libs/python`` (Rhino 7), downloaded once."""
    cache = HERE / "build" / EMBED_URL.rsplit("/", 1)[1]
    if not cache.exists():
        print("Downloading %s" % EMBED_URL)
        urllib.request.urlretrieve(EMBED_URL, cache)
    with zipfile.ZipFile(cache) as archive:
        archive.extractall(libs / "python")


def make_zip(libs: Path, target: Path) -> None:
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(libs.rglob("*")):
            if path.is_file():
                archive.write(path, path.relative_to(libs))


def build(rhino: str) -> Path:
    python = PYTHONS[rhino]
    out = HERE / "build" / ("rhino" + rhino)
    libs = out / "libs"
    target = HERE / "build" / ("infrared-grasshopper-rhino%s.zip" % rhino)
    if out.exists():
        shutil.rmtree(out)
    libs.mkdir(parents=True)
    pip_install(libs, python)
    copy_own_code(libs)
    if rhino == "7":
        bundle_python(libs)
    make_zip(libs, target)
    print("Wheel tags (Python %s):" % python)
    print("\n".join(wheel_tags(libs)))
    print("Zip: %s (%.1f MB), unzip into %%APPDATA%%\\Infrared\\rhino-grasshopper\\py%s"
          % (target, target.stat().st_size / 1e6, python.replace(".", "")))
    return target


def main() -> None:
    versions = sys.argv[1:] or sorted(PYTHONS)
    unknown = [v for v in versions if v not in PYTHONS]
    if unknown:
        sys.exit("Unknown Rhino version %s; use %s." % (", ".join(unknown), " or ".join(sorted(PYTHONS))))
    for rhino in versions:
        build(rhino)


if __name__ == "__main__":
    main()
