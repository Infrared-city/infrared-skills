"""The SDK version is written in one place (env.PINNED_SDK) and the tests run on it."""

from __future__ import annotations

import importlib.util
import os

import pytest

from ir_dynamo import env

APP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _build_libs():
    spec = importlib.util.spec_from_file_location("build_libs", os.path.join(APP, "build_libs.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_the_tests_run_on_the_pinned_sdk() -> None:
    infrared_sdk = pytest.importorskip("infrared_sdk")
    assert infrared_sdk.__version__ == env.PINNED_SDK
    assert env.setup() == env.PINNED_SDK


def test_the_lock_file_pins_the_same_sdk() -> None:
    build_libs = _build_libs()
    with open(build_libs.LOCK, encoding="utf-8") as handle:
        text = handle.read()
    assert build_libs.locked_sdk(text) == env.PINNED_SDK
    assert build_libs.REQUIREMENT == "infrared-sdk[geodata]==%s" % env.PINNED_SDK
    # Every line of a package has its hash: pip installs in hash-checking mode.
    packages = [line for line in text.splitlines() if "==" in line and not line.startswith("#")]
    assert packages and text.count("--hash=sha256:") == len(packages)


def test_a_release_candidate_adds_testpypi() -> None:
    build_libs = _build_libs()
    assert build_libs.is_prerelease("1.3.0rc6")
    assert not build_libs.is_prerelease("1.3.0")
