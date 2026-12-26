"""Version and build record (ERR-59)."""

from __future__ import annotations

import json
import sys
from importlib.metadata import version as dist_version

import pytest

import lfs_telemetry
from lfs_telemetry import build_info


def test_version_comes_from_the_installed_distribution():
    assert lfs_telemetry.__version__ == dist_version("lfs-race-engineer")
    assert lfs_telemetry.__version__ != "0.0.0+local"


def test_source_checkout_reports_the_version_only():
    info = build_info.get_build_info()
    assert info.version == lfs_telemetry.__version__
    assert info.commit is None
    assert info.describe() == lfs_telemetry.__version__


def test_packaged_build_reports_commit_and_date(tmp_path, monkeypatch):
    record = {
        "version": "9.9.9",
        "commit": "0123456789abcdef0123456789abcdef01234567",
        "built_utc": "2026-12-16T10:00:00Z",
        "dirty": False,
    }
    (tmp_path / build_info.BUILD_INFO_FILENAME).write_text(json.dumps(record), encoding="utf-8")
    monkeypatch.setattr(sys, "_MEIPASS", str(tmp_path), raising=False)

    info = build_info.get_build_info()

    assert info.version == "9.9.9"
    assert info.short_commit == "0123456"
    assert info.describe() == "9.9.9 (build 0123456, 2026-12-16)"


def test_unreadable_build_record_falls_back(tmp_path, monkeypatch):
    (tmp_path / build_info.BUILD_INFO_FILENAME).write_text("not json", encoding="utf-8")
    monkeypatch.setattr(sys, "_MEIPASS", str(tmp_path), raising=False)
    assert build_info.get_build_info().commit is None


def test_self_test_builds_the_window_and_writes_a_report(tmp_path, monkeypatch):
    import os

    import pyqtgraph as pg
    from shiboken6 import isValid

    from lfs_telemetry.studio.__main__ import main

    profile = tmp_path / "existing"
    monkeypatch.setenv("LFS_RACE_ENGINEER_HOME", str(profile))
    report_path = tmp_path / "self_test.json"
    previous_views = set(pg.ViewBox.AllViews)
    code = main(["--self-test", str(report_path)])

    report = json.loads(report_path.read_text(encoding="utf-8"))
    assert code == 0, report.get("error")
    assert report["ok"] is True
    assert report["version"] == lfs_telemetry.__version__
    assert report["languages"] == ["en", "es", "fr", "de", "it", "pt", "ru", "zh", "tr"]
    assert report["racing_line_found"] and report["track_image_found"]
    assert report["connection"] is True
    assert report["layout_upgrade"] is True
    assert os.environ["LFS_RACE_ENGINEER_HOME"] == str(profile)
    assert not profile.exists()
    assert len(report["tabs"]) == 13
    # pyqtgraph warns at exit for every registered ViewBox still alive.
    assert not [v for v in pg.ViewBox.AllViews if v not in previous_views and isValid(v)]


def test_observer_media_encodes_without_a_display_or_game():
    pytest.importorskip("windows_capture")
    pytest.importorskip("aiortc")
    from lfs_telemetry.studio.__main__ import _check_observer_media

    assert _check_observer_media() == {"vp8": True, "opus": True}


@pytest.mark.parametrize(("stuck", "missing"), [(720, "1920x1080"), (1080, "1280x720")])
def test_observer_media_detects_a_stuck_video_profile(monkeypatch, stuck, missing):
    pytest.importorskip("windows_capture")
    pytest.importorskip("aiortc")
    from lfs_telemetry.app.observer_native import _Vp8
    from lfs_telemetry.studio.__main__ import _check_observer_media

    monkeypatch.setattr(_Vp8, "_limit", lambda self, bitrate, now: stuck)
    with pytest.raises(RuntimeError, match=missing):
        _check_observer_media()


def test_windowed_launcher_supplies_missing_streams_only(monkeypatch):
    from lfs_telemetry.studio.__main__ import _ensure_output_streams

    real_stdout = sys.stdout
    with monkeypatch.context() as patch:
        patch.setattr(sys, "stderr", None)
        patch.setattr(sys, "__stderr__", None)
        _ensure_output_streams()
        stream = sys.stderr
        try:
            assert sys.stdout is real_stdout
            assert stream is sys.__stderr__
            stream.write("Windowed graphics diagnostic\n")
            _ensure_output_streams()
            assert sys.stderr is stream
        finally:
            stream.close()
