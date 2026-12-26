"""Only an explicit click in local Studio can start spectator LFS."""

from __future__ import annotations

import sys
from unittest.mock import Mock

import pytest

pytest.importorskip("PySide6")

from lfs_telemetry.app import crew_chief, replay_launch
from lfs_telemetry.app.crew_chief import launch as open_crew_chief
from lfs_telemetry.lfs_paths import settings
from lfs_telemetry.studio import __main__ as studio
from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.widgets import replay_launcher as ui
from tests.studio._live_fixtures import dispose


@pytest.fixture(scope="module")
def qapp():
    return create_app([sys.argv[0]])


@pytest.fixture
def local(qapp, tmp_path, monkeypatch):
    exe = str(tmp_path / "Live For Speed" / "LFS.exe")
    browse = Mock(return_value=(exe, ""))
    worker = Mock()
    worker.return_value.poll.return_value = None
    monkeypatch.setattr(ui.QFileDialog, "getOpenFileName", browse)
    monkeypatch.setattr(ui, "_supervisor", worker)
    widget = ui.SpectatorLauncher(Mock(return_value=False))
    try:
        yield widget, exe, browse, worker
    finally:
        dispose(widget)


def test_target_is_passive_and_click_uses_saved_executable_and_current_insim_port(local):
    widget, exe, browse, worker = local
    widget.set_target("localhost", 29999)
    assert "InSim" in widget._note.text() and "OutGauge" not in widget._note.text()
    assert widget._pedals.isChecked()
    assert widget._mirror.isChecked()
    assert "cfg.txt" in widget._note.text() and "TV" in widget._note.text()
    worker.assert_not_called()
    browse.assert_not_called()
    widget._start.click()
    worker.assert_called_once_with(exe, "--insim", "29999", "--show-pedals", "--hide-chase-mirror")
    assert not widget._pedals.isEnabled()
    assert not widget._mirror.isEnabled()
    assert settings().value(ui._KEY) == exe
    assert not widget._start.isEnabled() and not widget._choose.isEnabled()
    widget._finish()
    widget._start.click()
    assert worker.call_count == 1
    worker.return_value.poll.return_value = ui.Result.OK
    widget._finish()
    assert widget._start.isEnabled() and not widget._poll.isActive()
    assert widget._status.isHidden()
    widget.set_target("127.0.0.1", 31702)
    widget._start.click()
    browse.assert_called_once()
    worker.assert_called_with(exe, "--insim", "31702", "--show-pedals", "--hide-chase-mirror")


@pytest.mark.parametrize("pedals,mirror", [(True, False), (False, True), (False, False)])
def test_display_choices_persist_independently(local, pedals, mirror):
    widget, exe, _, worker = local
    widget.set_target("localhost", 29999)
    widget._pedals.setChecked(pedals)
    widget._mirror.setChecked(mirror)
    assert ("cfg.txt" in widget._note.text()) == (pedals or mirror)
    later = ui.SpectatorLauncher(lambda: False)
    try:
        later.set_target("localhost", 29999)
        assert later._pedals.isChecked() == pedals
        assert later._mirror.isChecked() == mirror
        later._start.click()
        args = ["--show-pedals"] if pedals else []
        if mirror:
            args.append("--hide-chase-mirror")
        worker.assert_called_once_with(exe, "--insim", "29999", *args)
    finally:
        dispose(later)


def test_capture_remote_or_cancelled_selection_does_not_launch(local):
    widget, exe, browse, worker = local
    widget.set_target("192.0.2.1", 29999)
    widget._start.click()
    assert not widget._start.isEnabled()
    widget.set_target("127.0.0.1", 29999)
    widget._capturing.return_value = True
    widget._start.click()
    browse.assert_not_called()
    widget._capturing.return_value = False
    for path in ("", exe + ".txt", "LFS.exe"):
        browse.return_value = (path, "")
        widget._start.click()
    worker.assert_not_called()
    assert not settings().contains(ui._KEY)


def test_choose_does_not_launch_and_a_start_error_can_be_retried(local):
    widget, exe, _browse, worker = local
    widget.set_target("127.0.0.1", 29999)
    widget._choose.click()
    worker.assert_not_called()
    assert settings().value(ui._KEY) == exe
    worker.side_effect = OSError()
    widget._start.click()
    assert widget._start.isEnabled() and not widget._poll.isActive()
    assert not widget._status.isHidden()


@pytest.mark.parametrize("code", [ui.Result.CONFIG, ui.Result.START, 99])
def test_new_launch_errors_never_suggest_editing_game_settings(local, code):
    widget, _, _, worker = local
    widget.set_target("localhost", 29999)
    worker.return_value.poll.return_value = code
    widget._start.click()
    widget._finish()
    assert widget._start.isEnabled() and not widget._status.isHidden()
    assert "LFS.exe" in widget._status.text() and "OutGauge" not in widget._status.text()


@pytest.mark.skipif(sys.platform != "win32", reason="Only Studio on Windows launches LFS")
def test_startup_with_pending_mode_only_recovers_never_relaunches(local):
    widget, exe, _browse, worker = local
    widget.set_target("localhost", 29999)
    widget._choose.click()
    replay_launch.journal().write_text("pending")
    later = ui.SpectatorLauncher(lambda: False)
    try:
        later.set_target("localhost", 29999)
        later.set_target("localhost", 31002)
        worker.return_value.poll.return_value = ui.Result.OK
        later._finish()
        assert "LFS" in later._status.text()
        assert not later._status.isHidden()
        worker.assert_called_once_with(exe, "--recover")
    finally:
        dispose(later)


def test_frozen_studio_opens_crew_chief_before_loading_qt(monkeypatch):
    process, main, hold = Mock(), Mock(return_value=crew_chief.Result.ALREADY_OPEN), Mock()
    monkeypatch.setattr(ui.subprocess, "Popen", process)
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    open_crew_chief()
    argv = process.call_args.args[0]
    assert argv == [sys.executable, "--open-crew-chief"]
    assert process.call_args.kwargs["env"]["PYINSTALLER_RESET_ENVIRONMENT"] == "1"
    monkeypatch.setattr(crew_chief, "main", main)
    monkeypatch.setattr(studio, "_hold_app_mutex", hold)
    assert studio.main(argv[1:]) == crew_chief.Result.ALREADY_OPEN
    main.assert_called_once_with([])
    hold.assert_called_once()


@pytest.mark.parametrize("args", [["--recover"], ["--insim", "31123"]])
def test_frozen_child_dispatch_skips_qt_and_does_not_use_pipes(monkeypatch, tmp_path, args):
    exe = str(tmp_path / "Live For Speed" / "LFS.exe")
    process = Mock()
    monkeypatch.setattr(ui.subprocess, "Popen", process)
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    ui._supervisor(exe, *args)
    argv = process.call_args.args[0]
    assert argv == [sys.executable, "--replay-launch", exe, *args]
    assert process.call_args.kwargs["env"]["PYINSTALLER_RESET_ENVIRONMENT"] == "1"
    assert process.call_args.kwargs["stdout"] == ui.subprocess.DEVNULL
    main = Mock(return_value=ui.Result.RESTORE)
    hold = Mock()
    monkeypatch.setattr(replay_launch, "main", main)
    monkeypatch.setattr(studio, "_hold_app_mutex", hold)
    assert studio.main(argv[1:]) == ui.Result.RESTORE
    main.assert_called_once_with([exe, *args])
    hold.assert_called_once()
