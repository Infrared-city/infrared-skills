"""Install the Infrared Dynamo script for Revit 2026 into the libs folder.

Run it on the Windows machine that has Revit, with any Python 3.9 or later:

    python install_dynamo.py

It gets the app folder ``cookbook/apps/revit-dynamo`` from GitHub, at the release tag
of this plugin, runs its ``build_libs.py`` (the wheels of its ``requirements-lock.txt``:
``infrared-sdk[geodata]`` and its dependencies for Python 3.9 on Windows x64, each with
a sha256 hash, about 60 MB) and unzips the result into
``%APPDATA%\\Infrared\\revit-dynamo``. The zip holds ``ir_revit``, ``ir_dynamo``,
``dynamo`` and the SDK packages, so one folder holds all of it.

Then the user opens ``dynamo\\IR_Analysis.dyn`` in Dynamo. Close Dynamo and Revit
first: an open graph holds the files of an earlier install.

Revit is a Windows program. On macOS or Linux there is no libs folder to write, so the
script only builds the zip and writes it in the current folder. The user then copies it to
the Windows machine and unzips it into ``%APPDATA%\\Infrared\\revit-dynamo``. The wheels are
Windows wheels on every host, so a build on macOS is the same zip.

Options:
    --ref REF       tag, branch or commit of infrared-skills (default: the release tag of
                    this plugin, ``v`` + the version in ``.claude-plugin/plugin.json``)
    --source PATH   a local ``revit-dynamo`` folder; no download
    --zip PATH      a built ``infrared-dynamo-libs.zip``; no download, no pip
    --target PATH   another libs folder (default: ``%APPDATA%\\Infrared\\revit-dynamo``)
    --build-only    write the zip and stop, also on Windows
    --zip-out PATH  where --build-only writes the zip (default: ./infrared-dynamo-libs.zip)
    --force         replace a target folder that is not an Infrared install
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
import zipfile
from pathlib import Path
from typing import Iterator, Optional

ARCHIVE_URL = "https://github.com/Infrared-city/infrared-skills/archive/%s.tar.gz"
APP_PATH = "cookbook/apps/revit-dynamo"
ZIP_NAME = "infrared-dynamo-libs.zip"
MARKERS = ("ir_revit", "ir_dynamo", "dynamo")
ENTRY = Path("dynamo") / "IR_Analysis.dyn"
STAMP = ".infrared-dynamo-install"
IGNORE = shutil.ignore_patterns("build", "__pycache__", "*.pyc", "tests")
# scripts -> use-infrared -> skills -> the plugin folder.
PLUGIN_JSON = Path(__file__).resolve().parents[3] / ".claude-plugin" / "plugin.json"


def say(message: str) -> None:
    print(message, flush=True)


def _inside(path: Path, folder: Path) -> bool:
    """True when path lies in folder (the target that clear_target deletes)."""
    try:
        path.resolve().relative_to(folder.resolve())
    except (ValueError, OSError):
        return False
    return True


# --- the target folder ------------------------------------------------------


def windows_appdata() -> Optional[Path]:
    """APPDATA of Windows, also when this runs in WSL."""
    value = os.environ.get("APPDATA")
    if value:
        return Path(value)
    if not Path("/mnt/c").is_dir():
        return None
    try:
        shell = subprocess.run(
            ["cmd.exe", "/c", "echo %APPDATA%"],
            capture_output=True,
            text=True,
            timeout=60,
        )
        windows_path = shell.stdout.strip()
        if not windows_path or windows_path.startswith("%"):
            return None
        linux = subprocess.run(
            ["wslpath", "-u", windows_path], capture_output=True, text=True, timeout=60
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return Path(linux.stdout.strip()) if linux.stdout.strip() else None


def default_target() -> Optional[Path]:
    """The folder that the .dyn stub reads. None on a host without Revit."""
    named = os.environ.get("INFRARED_DYNAMO_LIBS")
    if named:
        return Path(named)
    appdata = windows_appdata()
    return None if appdata is None else appdata / "Infrared" / "revit-dynamo"


# --- the app folder ---------------------------------------------------------


def default_ref() -> str:
    """The release tag of this plugin: ``v`` + the version of its plugin.json.

    The default is a fixed tag, not a branch: the code that runs here is the code
    of the plugin version that the user installed.
    """
    try:
        version = json.loads(PLUGIN_JSON.read_text(encoding="utf-8"))["version"]
    except (OSError, ValueError, KeyError):
        raise SystemExit("No version in %s. Give --ref <tag>." % PLUGIN_JSON)
    return "v%s" % version


def safe_members(archive: tarfile.TarFile, prefix: str) -> Iterator[tarfile.TarInfo]:
    """The files of the app folder, with no path that leaves the folder."""
    for member in archive.getmembers():
        if not member.isfile() or prefix not in member.name:
            continue
        inside = member.name.split(prefix, 1)[1].lstrip("/")
        if not inside or inside.startswith("/") or ".." in Path(inside).parts:
            continue
        member.name = inside
        yield member


def download_app(ref: str, into: Path) -> Path:
    """Write cookbook/apps/revit-dynamo of one ref into ``into``."""
    import urllib.error
    import urllib.request

    url = ARCHIVE_URL % ref
    say("Download %s" % url)
    tar_path = into / "repo.tar.gz"
    try:
        with urllib.request.urlopen(url, timeout=300) as response:
            tar_path.write_bytes(response.read())
    except urllib.error.HTTPError as error:
        raise SystemExit(
            "GitHub has no ref %s (HTTP %d). Give --ref <tag or branch>." % (ref, error.code)
        )
    app = into / "revit-dynamo"
    app.mkdir()
    with tarfile.open(tar_path) as archive:
        members = list(safe_members(archive, "/%s/" % APP_PATH))
        if not members:
            raise SystemExit("The archive of %s holds no %s." % (ref, APP_PATH))
        archive.extractall(app, members=members)
    tar_path.unlink()
    return app


def build_zip(app: Path) -> Path:
    """Run build_libs.py in the app folder and give the zip it writes."""
    script = app / "build_libs.py"
    if not script.is_file():
        raise SystemExit("No build_libs.py in %s." % app)
    say("Build the libs zip (this downloads about 60 MB of wheels)")
    subprocess.run([sys.executable, "build_libs.py"], cwd=str(app), check=True)
    zip_path = app / "build" / ZIP_NAME
    if not zip_path.is_file():
        raise SystemExit("build_libs.py wrote no %s." % zip_path)
    return zip_path


# --- the install ------------------------------------------------------------


def is_install(target: Path) -> bool:
    """True only for a folder that this script wrote, or a full libs folder.

    One marker name is not enough: other work also has a folder named "dynamo", and this
    function says what clear_target is allowed to delete.
    """
    if (target / STAMP).is_file():
        return True
    return (target / "ir_revit").is_dir() and (target / ENTRY).is_file()


def check_target(target: Path, force: bool) -> None:
    """Stop before the work when the target folder is not ours to delete."""
    if not target.exists():
        return
    if not is_install(target) and any(target.iterdir()) and not force:
        raise SystemExit(
            "%s is not an Infrared install and it holds files. Give another --target, or "
            "--force to delete the folder." % target
        )


def clear_target(target: Path, force: bool) -> None:
    """Delete an earlier install. Old modules stay if you do not."""
    if not target.exists():
        return
    check_target(target, force)
    say("Delete the earlier install in %s" % target)
    try:
        shutil.rmtree(target)
    except PermissionError:
        raise SystemExit("%s is in use. Close Dynamo and Revit, then run this again." % target)


def check_zip(zip_path: Path) -> None:
    """Read the zip before the earlier install goes.

    A zip that is damaged or short would leave the user with no install at all.
    """
    try:
        with zipfile.ZipFile(zip_path) as archive:
            bad = archive.testzip()
            if bad is not None:
                raise SystemExit("The zip is damaged at %s: build it again." % bad)
            names = archive.namelist()
            for name in names:
                if name.startswith("/") or ".." in Path(name).parts:
                    raise SystemExit("The zip holds an unsafe path: %s" % name)
            wanted = ["ir_revit/", "ir_dynamo/", ENTRY.as_posix()]
            missing = [w for w in wanted if not any(n.startswith(w) for n in names)]
            if missing:
                raise SystemExit("The zip has no %s: build it again." % ", ".join(missing))
    except zipfile.BadZipFile:
        raise SystemExit("%s is not a zip file: build it again." % zip_path)


def unzip(zip_path: Path, target: Path) -> None:
    target.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path) as archive:
        archive.extractall(target)
    # The next run of this script knows that the folder is its own.
    (target / STAMP).write_text("infrared-dynamo libs\n", encoding="utf-8")


def verify(target: Path) -> None:
    missing = [name for name in MARKERS if not (target / name).is_dir()]
    if missing or not (target / ENTRY).is_file():
        raise SystemExit(
            "The install is not complete in %s (missing: %s)."
            % (target, ", ".join(missing) or ENTRY)
        )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ref")
    parser.add_argument("--source", type=Path)
    parser.add_argument("--zip", dest="zip_path", type=Path)
    parser.add_argument("--target", type=Path)
    parser.add_argument("--build-only", action="store_true")
    parser.add_argument("--zip-out", dest="zip_out", type=Path)
    parser.add_argument("--force", action="store_true")
    options = parser.parse_args()

    target = options.target or default_target()
    build_only = options.build_only or target is None
    if build_only and options.zip_path is not None:
        raise SystemExit("--zip gives a built zip and there is no libs folder to write.")

    with tempfile.TemporaryDirectory(prefix="infrared-dynamo-") as work:
        if options.zip_path is not None:
            zip_path = options.zip_path
            if not zip_path.is_file():
                raise SystemExit("No zip at %s." % zip_path)
            if target is not None and _inside(zip_path, target):
                # clear_target would delete the zip with the earlier install.
                safe = Path(work) / zip_path.name
                shutil.copy2(zip_path, safe)
                zip_path = safe
        else:
            if options.source is not None:
                if not options.source.is_dir():
                    raise SystemExit("No app folder at %s." % options.source)
                app = Path(work) / "revit-dynamo"
                shutil.copytree(options.source, app, ignore=IGNORE)
            else:
                app = download_app(options.ref or default_ref(), Path(work))
            zip_path = build_zip(app)
        if build_only:
            out = options.zip_out or Path.cwd() / ZIP_NAME
            out.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(zip_path, out)
            say("")
            say("This machine has no Windows libs folder. The zip is here:")
            say("    %s" % out)
            say("Copy it to the Windows machine that has Revit and unzip it into")
            say("%APPDATA%\\Infrared\\revit-dynamo (delete an earlier install first).")
            say("Then open dynamo\\IR_Analysis.dyn in Dynamo.")
            return
        say("Unzip %s into %s" % (zip_path.name, target))
        check_zip(zip_path)
        check_target(target, options.force)
        # The new libs are unzipped beside the old ones and take their place at the end.
        # An unzip that stops (a full disk) leaves the install that works. The folder is
        # made here and has its own name, so no folder of the user and no other run of
        # this script is touched.
        target.parent.mkdir(parents=True, exist_ok=True)
        staging = Path(tempfile.mkdtemp(prefix=target.name + ".new-", dir=str(target.parent)))
        try:
            unzip(zip_path, staging)
            verify(staging)
            clear_target(target, options.force)
            staging.rename(target)
        finally:
            if staging.exists():
                shutil.rmtree(staging, ignore_errors=True)
    verify(target)
    say("")
    say("Done. Open this file in Dynamo (Revit: Manage > Dynamo):")
    say("    %s" % (target / ENTRY))
    say("Then type set-key in the command node and press Run.")


if __name__ == "__main__":
    main()
