"""The background lap loader (ERR-55, OPT-11)."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

pytest.importorskip("PySide6")

from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.i18n import tr
from lfs_telemetry.studio.models import LapLoader
from lfs_telemetry.studio.models.lap_loader import _LoaderTask
from lfs_telemetry.studio.workspace_state import WorkspaceState
from tests.lap_builders import drive, write_capture


@pytest.fixture(scope="module")
def qapp():
    return create_app([sys.argv[0]])


def test_a_capture_without_samples_is_reported_as_failed_not_loaded(qapp, tmp_path: Path):
    header_only = write_capture(
        tmp_path / "empty_lap01.csv", drive(start_m=0.0, end_m=5.0).iloc[:0]
    )
    zero_bytes = tmp_path / "zero_lap02.csv"
    zero_bytes.write_bytes(b"")
    good = write_capture(tmp_path / "good_lap03.csv", drive(start_m=0.0, end_m=50.0))

    loader = LapLoader(WorkspaceState(tmp_path))
    loaded: list[Path] = []
    failed: dict[Path, str] = {}
    loader.lap_loaded.connect(lambda path, lap: loaded.append(path))
    loader.lap_failed.connect(lambda path, message: failed.update({path: message}))
    try:
        # Run the worker's job here: same code, no thread to wait for.
        for path in (header_only, zero_bytes, good, tmp_path / "missing.csv"):
            _LoaderTask(loader, path).run()
    finally:
        loader.shutdown()

    assert loaded == [good]
    assert failed[header_only] == tr("The file has no telemetry samples.")
    assert failed[zero_bytes] == tr("The file has no telemetry samples.")
    assert failed[tmp_path / "missing.csv"]  # the reason the file could not be read
