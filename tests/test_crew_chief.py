"""Crew Chief is found, left alone when open, and started with LFS chosen.

Nothing here starts a program: the process functions are replaced.
"""

from __future__ import annotations

import sys
from contextlib import nullcontext
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from lfs_telemetry.app import crew_chief, replay_launch
from lfs_telemetry.app.crew_chief import Result, _start, find, launch

_READ, _VIEW_32, _VIEW_64 = 0x20019, 0x0200, 0x0100


def _registry(monkeypatch, folders: dict[int, str]) -> list[int]:
    """A Windows registry where the installer wrote ``folders``, by view."""
    asked: list[int] = []

    def open_key(root, path, access=0):
        assert (root, path) == ("HKLM", r"SOFTWARE\Britton IT Ltd\InstalledProducts\CrewChiefV4")
        view = access & ~_READ
        asked.append(view)
        if view not in folders:
            raise FileNotFoundError(path)
        return nullcontext(view)

    def query(key, name):
        assert name == "InstallLocation"
        return folders[key], 1

    fake = SimpleNamespace(
        HKEY_LOCAL_MACHINE="HKLM",
        KEY_READ=_READ,
        KEY_WOW64_32KEY=_VIEW_32,
        KEY_WOW64_64KEY=_VIEW_64,
        OpenKey=open_key,
        QueryValueEx=query,
    )
    monkeypatch.setitem(sys.modules, "winreg", fake)
    monkeypatch.setattr(crew_chief, "sys", SimpleNamespace(platform="win32"))
    return asked


@pytest.fixture
def installed(tmp_path):
    folder = tmp_path / "Crew Chief & friends"
    folder.mkdir()
    exe = folder / "CrewChiefV4.exe"
    exe.touch()
    return exe


@pytest.mark.parametrize("view", [_VIEW_32, _VIEW_64])
def test_the_folder_its_installer_wrote_down_is_where_it_is(monkeypatch, installed, view):
    asked = _registry(monkeypatch, {view: f"{installed.parent}/"})
    assert find() == installed
    assert asked == ([_VIEW_32] if view == _VIEW_32 else [_VIEW_32, _VIEW_64])


def test_no_installation_a_deleted_one_and_another_system_are_all_none(monkeypatch, installed):
    _registry(monkeypatch, {})
    assert find() is None
    _registry(monkeypatch, {_VIEW_32: str(installed.parent)})
    installed.unlink()
    assert find() is None
    _registry(monkeypatch, {_VIEW_32: "relative"})
    assert find() is None
    monkeypatch.setattr(crew_chief, "sys", SimpleNamespace(platform="linux"))
    assert find() is None


@pytest.mark.parametrize(
    ("running", "outcome", "started"),
    [
        (False, Result.OPENED, True),
        (True, Result.ALREADY_OPEN, False),
        # Without a list of processes a second instance could be started.
        (OSError("no process list"), Result.FAILED, False),
    ],
)
def test_it_is_started_only_when_it_is_known_to_be_closed(
    monkeypatch, installed, running, outcome, started
):
    start = Mock()
    look = Mock(side_effect=running if isinstance(running, OSError) else [running])
    monkeypatch.setattr(crew_chief, "find", lambda: installed)
    monkeypatch.setattr(crew_chief, "_running", look)
    monkeypatch.setattr(crew_chief, "_start", start)
    assert crew_chief.open_for_lfs() is outcome
    look.assert_called_once_with("CrewChiefV4.exe")
    if started:
        start.assert_called_once_with(installed)
    else:
        start.assert_not_called()


def test_missing_and_a_start_that_fails_are_told_apart(monkeypatch, installed):
    assert crew_chief.open_for_lfs() is Result.MISSING
    assert crew_chief.main([]) == Result.MISSING
    monkeypatch.setattr(crew_chief, "find", lambda: installed)
    monkeypatch.setattr(crew_chief, "_running", lambda image: False)
    monkeypatch.setattr(crew_chief, "_start", Mock(side_effect=PermissionError("blocked")))
    assert crew_chief.open_for_lfs() is Result.FAILED


def test_it_starts_with_lfs_chosen_and_is_not_waited_for(monkeypatch, installed):
    process = Mock()
    monkeypatch.setattr(crew_chief.subprocess, "Popen", process)
    _start(installed)
    assert process.call_args.args == ([str(installed), "-game", "LFS"],)
    assert process.call_args.kwargs["cwd"] == installed.parent
    process.return_value.wait.assert_not_called()


def test_the_helper_is_a_hidden_process_of_its_own(monkeypatch):
    process = Mock()
    monkeypatch.setattr(replay_launch.subprocess, "Popen", process)
    monkeypatch.delattr(sys, "frozen", raising=False)
    assert launch() is process.return_value
    argv = process.call_args.args[0]
    assert argv == [sys.executable, "-m", "lfs_telemetry.studio", "--open-crew-chief"]
    assert process.call_args.kwargs["stdout"] == replay_launch.subprocess.DEVNULL


def test_the_process_list_is_searched_for_the_program_asked_for(monkeypatch):
    listing = b'"System","4","Services"\r\n"crewchiefv4.exe","77","Console"\r\n'
    monkeypatch.setattr(replay_launch.sys, "platform", "win32")
    monkeypatch.setenv("SYSTEMROOT", "C:/Windows")
    monkeypatch.setattr(replay_launch.subprocess, "CREATE_NO_WINDOW", 0, raising=False)
    monkeypatch.setattr(replay_launch.subprocess, "check_output", lambda *a, **k: listing)
    assert replay_launch._running("CrewChiefV4.exe")
    assert not replay_launch._running()  # LFS, as before


def test_help_works_without_opening_anything(capsys):
    with pytest.raises(SystemExit) as ended:
        crew_chief.main(["--help"])
    assert ended.value.code == 0 and "Crew Chief" in capsys.readouterr().out
