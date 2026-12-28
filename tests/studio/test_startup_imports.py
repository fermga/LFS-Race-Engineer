"""What Studio loads before its window can appear (OPT-08)."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

pytest.importorskip("PySide6")

SRC = Path(__file__).resolve().parents[2] / "src"


def _modules_loaded_by(statement: str) -> set[str]:
    env = dict(os.environ)
    env["PYTHONPATH"] = os.pathsep.join([str(SRC), env.get("PYTHONPATH", "")]).rstrip(os.pathsep)
    env.setdefault("QT_QPA_PLATFORM", "offscreen")
    code = f"{statement}; import sys, json; print(json.dumps(sorted(sys.modules)))"
    done = subprocess.run(
        [sys.executable, "-c", code], env=env, capture_output=True, text=True, timeout=120
    )
    assert done.returncode == 0, done.stderr[-2000:]
    return set(json.loads(done.stdout.splitlines()[-1]))


def test_importing_the_main_window_does_not_load_scipy():
    """scipy is only needed to place a lap on a track: it must wait for one."""
    loaded = _modules_loaded_by("import lfs_telemetry.studio.main_window")
    scipy = sorted(m for m in loaded if m == "scipy" or m.startswith("scipy."))
    assert scipy == []
    assert "lfs_telemetry.studio.main_window" in loaded


def test_the_director_of_cameras_needs_no_widget():
    """The page of Observer imports it: with both ways, the one that comes first fails."""
    loaded = _modules_loaded_by("import lfs_telemetry.studio.camera_director")
    assert "lfs_telemetry.studio.widgets" not in loaded


def test_the_track_projection_still_finds_scipy_when_it_needs_it():
    loaded = _modules_loaded_by(
        "from lfs_telemetry.telemetry.track.projection import PathProjector; "
        "import numpy as np; PathProjector(np.array([[0.0, 0.0], [1.0, 0.0], [1.0, 1.0]]))"
    )
    assert "scipy.spatial" in loaded
