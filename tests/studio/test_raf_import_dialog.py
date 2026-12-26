"""File > Import RAF... runs off the GUI thread, with progress and cancel (OPT-16)."""

from __future__ import annotations

import sys
import threading
import time
from pathlib import Path

import pytest

pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

from PySide6.QtCore import QEventLoop, QTimer
from PySide6.QtWidgets import QFileDialog, QMessageBox, QProgressDialog, QPushButton

from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.i18n import tr
from lfs_telemetry.studio.main_window import MainWindow
from lfs_telemetry.studio.widgets import raf_import_dialog
from lfs_telemetry.studio.widgets.raf_import_dialog import RafImportJob
from lfs_telemetry.telemetry.raf import STAGE_WRITE
from tests.raf_builders import synthetic_lap
from tests.studio._workbook_fixtures import dispose


@pytest.fixture(scope="module")
def qapp():
    return create_app([sys.argv[0]])


@pytest.fixture
def messages(monkeypatch):
    """Record the closing message boxes instead of showing them."""
    shown: list[tuple[str, str]] = []
    monkeypatch.setattr(
        QMessageBox, "information", lambda _p, _t, text, *a, **k: shown.append(("info", text))
    )
    monkeypatch.setattr(
        QMessageBox, "warning", lambda _p, _t, text, *a, **k: shown.append(("warning", text))
    )
    return shown


def _wait_for(job: RafImportJob, timeout_ms: int = 20_000) -> None:
    """Run the event loop until ``job`` says it is done."""
    loop = QEventLoop()
    job.done.connect(loop.quit)
    timer = QTimer()
    timer.setSingleShot(True)
    timer.timeout.connect(loop.quit)
    timer.start(timeout_ms)
    loop.exec()
    assert timer.isActive(), "the import did not finish in time"
    timer.stop()


def test_import_runs_on_a_worker_thread_and_reports_the_lap(qapp, tmp_path, messages, monkeypatch):
    raf = synthetic_lap(lap_time_s=6.0, car="FBM").write(tmp_path / "lap.raf")
    out_dir = tmp_path / "out"
    threads: list[int] = []
    real_import = raf_import_dialog.import_raf

    def recording_import(*args, **kwargs):
        threads.append(threading.get_ident())
        return real_import(*args, **kwargs)

    monkeypatch.setattr(raf_import_dialog, "import_raf", recording_import)
    job = RafImportJob(raf, out_dir)
    imported: list[list[Path]] = []
    job.imported.connect(imported.append)

    job.start()

    assert job.running
    assert imported == [], "start() returns before the lap is there"
    assert messages == []
    _wait_for(job)

    assert threads and threads[0] != threading.get_ident(), "not on the GUI thread"
    assert not job.running
    assert imported == [[out_dir / "raf_Tester_BL1_FBM_lap01.csv"]]
    assert imported[0][0].is_file()
    assert messages == [("info", tr("Imported {0} lap(s) into {1}.").format(1, out_dir))]


def test_progress_reaches_the_dialog(qapp, tmp_path, messages):
    raf = synthetic_lap(lap_time_s=6.0).write(tmp_path / "lap.raf")
    job = RafImportJob(raf, tmp_path / "out")
    seen: list[tuple[float, str]] = []
    job._signals.progress.connect(lambda fraction, stage: seen.append((fraction, stage)))

    job.start()
    dialog = job._dialog
    assert isinstance(dialog, QProgressDialog)
    assert dialog.maximum() == 100
    _wait_for(job)

    assert seen[0][0] == 0.0
    assert seen[-1][0] == 1.0
    assert STAGE_WRITE in {stage for _, stage in seen}
    assert job._dialog is None, "the progress dialog is gone when the job is"


def test_cancel_stops_the_import_and_leaves_nothing(qapp, tmp_path, messages, monkeypatch):
    raf = synthetic_lap(lap_time_s=6.0).write(tmp_path / "lap.raf")
    out_dir = tmp_path / "out"
    real_import = raf_import_dialog.import_raf
    job = RafImportJob(raf, out_dir)

    def slow_import(*args, progress, cancelled, **kwargs):
        # Hold the worker until the user has pressed Cancel.
        deadline = time.monotonic() + 10.0
        while not cancelled() and time.monotonic() < deadline:
            time.sleep(0.005)
        return real_import(*args, progress=progress, cancelled=cancelled, **kwargs)

    monkeypatch.setattr(raf_import_dialog, "import_raf", slow_import)
    imported: list[list[Path]] = []
    job.imported.connect(imported.append)

    job.start()
    cancel_button = job._dialog.findChild(QPushButton)
    assert cancel_button.text() == tr("Cancel")
    cancel_button.click()
    _wait_for(job)

    assert imported == []
    assert messages == [], "cancelling is not an error and needs no message"
    assert not out_dir.exists()


def test_a_file_that_is_not_a_raf_is_reported(qapp, tmp_path, messages):
    bogus = tmp_path / "bogus.raf"
    bogus.write_bytes(b"x" * 4096)
    job = RafImportJob(bogus, tmp_path / "out")

    job.start()
    _wait_for(job)

    assert len(messages) == 1
    kind, text = messages[0]
    assert kind == "warning"
    assert text.startswith(tr("Failed to read RAF: {0}").format(""))
    assert "LFSRAF" in text


def test_the_menu_reports_a_file_that_is_not_a_raf(qapp, tmp_path, messages, monkeypatch):
    workspace = tmp_path / "captures"
    workspace.mkdir()
    bogus = tmp_path / "bogus.raf"
    bogus.write_bytes(b"x" * 10)
    monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *a, **k: (str(bogus), ""))
    win = MainWindow(workspace)
    try:
        win._action_import_raf()
        _wait_for(win.findChild(RafImportJob))
        assert [kind for kind, _text in messages] == ["warning"]
        assert list(workspace.iterdir()) == []
    finally:
        dispose(win)


def test_a_file_without_a_whole_lap_is_reported(qapp, tmp_path, messages):
    raf = synthetic_lap(lap_time_s=8.0, blocks_written=1_000).write(tmp_path / "part.raf")
    job = RafImportJob(raf, tmp_path / "out")

    job.start()
    _wait_for(job)

    assert messages == [("info", tr("No full lap recovered from this RAF."))]


def test_menu_action_imports_into_the_workspace_and_refreshes_the_captures(
    qapp, tmp_path, messages, monkeypatch
):
    workspace = tmp_path / "captures"
    workspace.mkdir()
    raf = synthetic_lap(lap_time_s=6.0, car="FBM").write(tmp_path / "friend.raf")
    monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *a, **k: (str(raf), ""))
    win = MainWindow(workspace)
    try:
        refreshes: list[bool] = []
        real_refresh = win._captures.refresh
        monkeypatch.setattr(
            win._captures, "refresh", lambda: (refreshes.append(True), real_refresh())[1]
        )

        win._action_import_raf()

        job = win.findChild(RafImportJob)
        assert job is not None
        assert refreshes == [], "the action returned with the import still running"
        _wait_for(job)

        # With the laps of that car on that circuit, by the name of the RAF.
        expected = workspace / "BL1" / "FBM" / "friend" / "raf_Tester_BL1_FBM_lap01.csv"
        assert expected.is_file()
        assert refreshes == [True]
        assert expected in [info.path for info in win._workspace.captures]
        assert messages[-1][0] == "info"
    finally:
        monkeypatch.setattr(
            QMessageBox, "question", lambda *a, **k: QMessageBox.StandardButton.Discard
        )
        dispose(win)
