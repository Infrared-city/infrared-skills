"""Build the libs folder for Dynamo in Revit 2026 (Python 3.9, Windows x64).

Run on any machine that has pip:

    python build_libs.py

It installs the wheels of ``requirements-lock.txt`` (``infrared-sdk[geodata]`` at
``ir_dynamo.env.PINNED_SDK`` and its dependencies, each with a fixed version and
sha256 hash) into ``build/libs`` as wheels for Python 3.9 on win_amd64, copies
``ir_dynamo``, ``ir_revit`` and ``dynamo`` (the ``.dyn`` files) beside them, and
writes ``build/infrared-dynamo-libs.zip``. The zip has no top folder: the user
unzips it into one folder (the libs folder) and gives that folder to the Dynamo
script. ``build/`` is not committed.

To move to another SDK version, change ``PINNED_SDK`` in ``ir_dynamo/env.py``
(the only place of the version), then write the lock file again:

    python build_libs.py --lock

The lock step needs pip 22.2 or later. It refuses a wheel from TestPyPI other
than infrared-sdk itself.
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path
from typing import List

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from ir_dynamo.env import PINNED_SDK  # noqa: E402

BUILD = HERE / "build"
LIBS = BUILD / "libs"
ZIP = BUILD / "infrared-dynamo-libs.zip"
LOCK = HERE / "requirements-lock.txt"
REQUIREMENT = "infrared-sdk[geodata]==%s" % PINNED_SDK
OWN_FOLDERS = ["ir_dynamo", "ir_revit", "dynamo"]
TEST_PYPI = "https://test.pypi.org/simple/"
PYPI = "https://pypi.org/simple/"
TEST_PYPI_FILES = "test-files.pythonhosted.org"
WINDOWS_PY39 = [
    "--python-version",
    "3.9",
    "--platform",
    "win_amd64",
    "--only-binary=:all:",
    "--implementation",
    "cp",
]


def is_prerelease(version: str) -> bool:
    """True for a release candidate (or alpha, beta, dev): it is on TestPyPI only."""
    return re.search(r"(a|b|rc|dev)\d*$", version) is not None


def index_args() -> List[str]:
    """The package indexes. A release candidate adds TestPyPI; the hashes fix every file."""
    if is_prerelease(PINNED_SDK):
        return ["--index-url", TEST_PYPI, "--extra-index-url", PYPI]
    return []


def locked_sdk(text: str) -> str:
    """The infrared-sdk version that a lock file pins, or "" when it has none."""
    found = re.search(r"^infrared-sdk==(\S+)", text, re.MULTILINE)
    return found.group(1) if found else ""


def check_lock() -> None:
    """Stop when the lock file is missing or pins another SDK than ``PINNED_SDK``."""
    if not LOCK.is_file():
        raise SystemExit("No %s. Run: python build_libs.py --lock" % LOCK.name)
    found = locked_sdk(LOCK.read_text(encoding="utf-8"))
    if found != PINNED_SDK:
        raise SystemExit(
            "%s pins infrared-sdk %s, ir_dynamo/env.py pins %s. Run: python build_libs.py --lock"
            % (LOCK.name, found or "(none)", PINNED_SDK)
        )


def write_lock() -> None:
    """Resolve the wheels for Windows x64 Python 3.9 and write their versions and hashes."""
    with tempfile.TemporaryDirectory() as work:
        report = Path(work) / "report.json"
        command = [sys.executable, "-m", "pip", "install", "--dry-run", "--ignore-installed"]
        command += ["--quiet", "--report", str(report), "--target", str(Path(work) / "t")]
        command += WINDOWS_PY39 + index_args() + [REQUIREMENT]
        subprocess.run(command, check=True)
        items = json.loads(report.read_text(encoding="utf-8"))["install"]
    lines = [
        "# Written by: python build_libs.py --lock (do not edit by hand).",
        "# The wheels of %s for Python 3.9 on win_amd64." % REQUIREMENT,
    ]
    for item in sorted(items, key=lambda i: i["metadata"]["name"].lower()):
        name, version = item["metadata"]["name"], item["metadata"]["version"]
        url = item["download_info"]["url"]
        if TEST_PYPI_FILES in url and name != "infrared-sdk":
            raise SystemExit("%s %s comes from TestPyPI: refused." % (name, version))
        digest = item["download_info"]["archive_info"]["hashes"]["sha256"]
        lines.append("%s==%s \\\n    --hash=sha256:%s" % (name, version, digest))
    LOCK.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("Wrote %s (%d wheels)" % (LOCK, len(items)))


def pip_install() -> None:
    """Install the locked wheels of Python 3.9 for Windows x64, binary only, hashes checked."""
    command = [sys.executable, "-m", "pip", "install", "--target", str(LIBS)]
    command += WINDOWS_PY39 + index_args()
    command += ["--no-compile", "--no-deps", "--require-hashes", "-r", str(LOCK)]
    subprocess.run(command, check=True)


def wheel_tags() -> List[str]:
    """The tags of every installed wheel, from the ``WHEEL`` files."""
    tags = set()
    for wheel_file in LIBS.glob("*.dist-info/WHEEL"):
        for line in wheel_file.read_text(encoding="utf-8").splitlines():
            if line.startswith("Tag:"):
                tags.add("%s  %s" % (wheel_file.parent.name, line[4:].strip()))
    return sorted(tags)


def copy_own_code() -> None:
    for name in OWN_FOLDERS:
        source = HERE / name
        if source.is_dir():
            shutil.copytree(
                source,
                LIBS / name,
                ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
            )


def make_zip() -> None:
    with zipfile.ZipFile(ZIP, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(LIBS.rglob("*")):
            if path.is_file():
                archive.write(path, path.relative_to(LIBS))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--lock", action="store_true", help="write requirements-lock.txt")
    if parser.parse_args().lock:
        write_lock()
        return
    check_lock()
    if BUILD.exists():
        shutil.rmtree(BUILD)
    LIBS.mkdir(parents=True)
    pip_install()
    copy_own_code()
    make_zip()
    print("Wheel tags:")
    print("\n".join(wheel_tags()))
    print("Zip: %s (%.1f MB)" % (ZIP, ZIP.stat().st_size / 1e6))


if __name__ == "__main__":
    main()
