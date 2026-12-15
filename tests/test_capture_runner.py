"""Studio can launch the capture CLI outside the frozen exe (ERR-40)."""

from __future__ import annotations

import subprocess
import sys

import pytest

from lfs_telemetry.app.capture_runner import cli_launch_prefix


def test_cli_launch_prefix_matches_the_runtime():
    assert cli_launch_prefix(frozen=False) == ["-m", "lfs_telemetry"]
    assert cli_launch_prefix(frozen=True) == ["--cli"]


@pytest.mark.parametrize("module", ["lfs_telemetry", "lfs_telemetry.cli"])
def test_capture_help_runs_through_python_dash_m(module):
    """Studio spawns ``python -m lfs_telemetry capture ...``; it must start."""
    proc = subprocess.run(
        [sys.executable, "-m", module, "capture", "--help"],
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert proc.returncode == 0, proc.stderr
    assert "--insim-host" in proc.stdout
