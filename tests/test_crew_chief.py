"""Crew Chief is found, left alone when open, and started with LFS chosen.

Nothing here starts a program: the process functions are replaced.
"""

from __future__ import annotations

import ctypes
import json
import os
import sys
from contextlib import nullcontext
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from lfs_telemetry.app import crew_chief, crew_chief_profile, replay_launch
from lfs_telemetry.app.crew_chief import (
    Result,
    _image,
    _on_the_network,
    _start,
    find,
    launch,
    look,
    show,
)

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


@pytest.fixture
def saved(tmp_path, monkeypatch):
    """The profile Crew Chief left the last time it was open, with no LFS in its games."""
    path = tmp_path / "Profiles" / "defaultSettings.json"
    path.parent.mkdir()
    settings = {"enable_spotter": True, "limit_available_games": "ACC,RF2"}
    path.write_text(json.dumps({"userSettings": settings}, indent=2), encoding="utf-8")
    monkeypatch.setattr(crew_chief_profile, "folder", lambda: path.parent)
    return path


@pytest.mark.parametrize("view", [_VIEW_32, _VIEW_64])
def test_the_folder_its_installer_wrote_down_is_where_it_is(monkeypatch, installed, view):
    asked = _registry(monkeypatch, {view: f"{installed.parent}/"})
    assert find() == installed
    assert asked == ([_VIEW_32] if view == _VIEW_32 else [_VIEW_32, _VIEW_64])


def test_a_copy_the_user_chose_goes_first_while_it_is_there(monkeypatch, installed, tmp_path):
    asked = _registry(monkeypatch, {_VIEW_32: str(installed.parent)})
    remote: list[Path] = []
    monkeypatch.setattr(crew_chief, "_on_the_network", lambda exe: exe in remote)
    copy = tmp_path / "another copy" / "crewchiefv4.EXE"
    copy.parent.mkdir()
    copy.touch()
    assert find(str(copy)) == copy
    assert not asked, "there is nothing to look up"

    other = copy.with_name("notepad.exe")
    other.touch()
    monkeypatch.chdir(copy.parent)
    for wrong in (other, copy.parent, copy.name, tmp_path / "gone" / copy.name):
        assert find(str(wrong)) == installed, wrong
    remote.append(copy)
    assert find(str(copy)) == installed, "Studio would wait for a server"
    copy.unlink()
    assert find(str(copy)) == installed


@pytest.mark.skipif(sys.platform != "win32", reason="asks Windows for the kind of drive")
def test_a_share_is_on_the_network_and_the_disk_of_windows_is_not():
    assert _on_the_network(Path(r"\\server\share\CrewChiefV4.exe"))
    assert not _on_the_network(Path(os.environ["SYSTEMROOT"]) / "CrewChiefV4.exe")


def test_no_installation_a_deleted_one_and_another_system_are_all_none(monkeypatch, installed):
    _registry(monkeypatch, {})
    assert find() is None
    _registry(monkeypatch, {_VIEW_32: str(installed.parent)})
    installed.unlink()
    assert find() is None
    _registry(monkeypatch, {_VIEW_32: "relative"})
    assert find() is None
    monkeypatch.setattr(crew_chief, "sys", SimpleNamespace(platform="linux"))
    assert find() is None and find(str(installed)) is None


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
    monkeypatch, installed, saved, running, outcome, started
):
    start = Mock()
    look = Mock(side_effect=running if isinstance(running, OSError) else [running])
    monkeypatch.setattr(crew_chief, "find", lambda _preferred="": installed)
    monkeypatch.setattr(crew_chief, "_running", look)
    monkeypatch.setattr(crew_chief, "_start", start)
    assert crew_chief.open_for_lfs() is outcome
    look.assert_called_once_with("CrewChiefV4.exe")
    games = crew_chief_profile.read(saved)["limit_available_games"]
    if started:
        start.assert_called_once_with(installed)
        assert games == "ACC,RF2,LFS", "or Crew Chief would keep the last game"
    else:
        start.assert_not_called()
        assert games == "ACC,RF2"


def test_it_opens_even_if_lfs_cannot_join_its_games_or_it_has_no_settings_yet(
    monkeypatch, installed, saved
):
    start = Mock()
    monkeypatch.setattr(crew_chief, "find", lambda _preferred="": installed)
    monkeypatch.setattr(crew_chief, "_running", lambda image: False)
    monkeypatch.setattr(crew_chief, "_start", start)
    saved.write_text("broken", encoding="utf-8")
    assert crew_chief.open_for_lfs() is Result.OPENED
    saved.unlink()
    assert crew_chief.open_for_lfs() is Result.FIRST_TIME
    assert start.call_count == 2 and not saved.exists()


@pytest.fixture
def program(monkeypatch, installed, saved):
    """A stand-in for the program: open or closed, and what it finds when it starts."""
    state = SimpleNamespace(open=True, closes=True, starts=[], asked=[])

    def run(argv, **options):
        state.asked.append(argv)
        assert options["timeout"] and options["cwd"] == installed.parent
        state.open = state.open and not state.closes

    def start(exe):
        assert exe == installed and not state.open
        state.starts.append(crew_chief_profile.read(saved)["enable_spotter"])
        state.open = True

    monkeypatch.setattr(crew_chief, "find", lambda _preferred="": installed)
    monkeypatch.setattr(crew_chief, "_running", lambda image: state.open)
    monkeypatch.setattr(crew_chief, "_start", start)
    monkeypatch.setattr(crew_chief.subprocess, "run", run)
    monkeypatch.setattr(crew_chief, "_CLOSING_S", 0.05)
    monkeypatch.setattr(crew_chief.time, "sleep", lambda _s: None)
    return state


def test_an_open_one_is_closed_before_its_settings_change_and_opened_after(
    program, installed, saved
):
    assert crew_chief.apply({"enable_spotter": False}) is Result.RESTARTED
    assert program.asked == [[str(installed), "-c_exit"]]
    assert program.starts == [False], "opened once, with the new settings already there"


def test_a_closed_one_stays_closed(program, saved):
    program.open = False
    assert crew_chief.apply({"enable_spotter": False}) is Result.SAVED
    assert crew_chief_profile.read(saved)["enable_spotter"] is False
    assert not program.asked and not program.starts


def test_one_that_does_not_close_keeps_its_settings(program, saved):
    program.closes = False
    assert crew_chief.apply({"enable_spotter": False}) is Result.FAILED
    assert crew_chief_profile.read(saved)["enable_spotter"] is True and not program.starts


def test_settings_that_cannot_be_saved_do_not_leave_the_driver_without_it(program, saved):
    assert crew_chief.apply({"enable_spotter": 3}) is Result.FAILED
    assert program.open and program.starts == [True]


def test_one_that_does_not_open_again_has_its_settings_saved(program, saved, monkeypatch):
    monkeypatch.setattr(crew_chief, "_start", Mock(side_effect=PermissionError("blocked")))
    assert crew_chief.apply({"enable_spotter": False}) is Result.SAVED
    assert crew_chief_profile.read(saved)["enable_spotter"] is False


def test_nothing_is_closed_when_it_is_not_known_to_be_open_or_there_is_no_profile(
    program, saved, monkeypatch
):
    monkeypatch.setattr(crew_chief, "_running", Mock(side_effect=OSError("no process list")))
    assert crew_chief.apply({"enable_spotter": False}) is Result.FAILED
    saved.unlink()
    assert crew_chief.apply({"enable_spotter": False}) is Result.MISSING
    assert not program.asked and not program.starts


def test_missing_and_a_start_that_fails_are_told_apart(monkeypatch, installed):
    assert crew_chief.open_for_lfs() is Result.MISSING
    assert crew_chief.main([]) == Result.MISSING
    monkeypatch.setattr(crew_chief, "find", lambda _preferred="": installed)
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

    # The same process saves settings: what it is given is what it applies.
    changes = {"enable_spotter": False, "frequency_of_pearls_of_wisdom": 3}
    assert launch(changes) is process.return_value
    assert process.call_args.args[0][:4] == argv
    applied = Mock(return_value=Result.SAVED)
    monkeypatch.setattr(crew_chief, "apply", applied)
    assert crew_chief.main(process.call_args.args[0][4:]) == Result.SAVED
    applied.assert_called_once_with(changes, "")
    assert crew_chief.main(["--apply", "[1]"]) == Result.FAILED


def test_the_helper_is_told_which_copy_the_user_chose(monkeypatch, installed):
    process, opened, applied = Mock(), Mock(return_value=0), Mock(return_value=0)
    monkeypatch.setattr(replay_launch.subprocess, "Popen", process)
    monkeypatch.setattr(crew_chief, "open_for_lfs", opened)
    monkeypatch.setattr(crew_chief, "apply", applied)
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    copy = str(installed)
    launch(preferred=copy)
    assert process.call_args.args[0][1:4] == ["--open-crew-chief", "--exe", copy]
    crew_chief.main(process.call_args.args[0][2:])
    opened.assert_called_once_with(copy)
    launch({"use_metric": True}, preferred=copy)
    crew_chief.main(process.call_args.args[0][2:])
    applied.assert_called_once_with({"use_metric": True}, copy)


def test_the_copy_the_user_chose_is_the_one_opened_and_closed(monkeypatch, installed, saved):
    asked, start, close = Mock(return_value=installed), Mock(), Mock(return_value=True)
    monkeypatch.setattr(crew_chief, "find", asked)
    monkeypatch.setattr(crew_chief, "_start", start)
    monkeypatch.setattr(crew_chief, "_close", close)
    monkeypatch.setattr(crew_chief, "_running", lambda image: False)
    assert crew_chief.open_for_lfs("chosen") is Result.OPENED
    monkeypatch.setattr(crew_chief, "_running", lambda image: True)
    assert crew_chief.apply({"enable_spotter": False}, "chosen") is Result.RESTARTED
    assert [call.args for call in asked.call_args_list] == [("chosen",), ("chosen",)]
    close.assert_called_once_with(installed)
    assert [call.args for call in start.call_args_list] == [(installed,), (installed,)]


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


@pytest.mark.skipif(sys.platform != "win32", reason="looks at the windows of the desktop")
def test_an_open_one_is_seen_by_its_windows(monkeypatch):
    """With tiny windows of this process, off the screen, as if it were Crew Chief."""
    assert _image(os.getpid()).lower() == Path(sys.executable).name.lower()
    assert _image(0) == ""
    this = os.getpid()
    monkeypatch.setattr(crew_chief, "_image", lambda pid: "CREWCHIEFV4.EXE" if pid == this else "")
    user = ctypes.WinDLL("user32")
    user.CreateWindowExW.restype = ctypes.c_void_p
    never_active, popup, visible = 0x08000080, 0x80000000, 0x10000000
    ours = []

    def window(style: int, title: str) -> int:
        corner = (-32000, -32000, 1, 1)
        handle = user.CreateWindowExW(
            never_active, "STATIC", title, popup | style, *corner, None, None, None, None
        )
        assert handle
        ours.append(handle)
        return handle

    try:
        window(0, "in the notification area")
        assert look() == (True, 0)
        window(visible, "")
        assert look() == (True, 0), "a window without a title is not the main one"
        main = window(visible, "Crew Chief")
        assert look() == (True, main)
    finally:
        for handle in ours:
            user.DestroyWindow(ctypes.c_void_p(handle))
    show(0)  # a window that is gone


def test_other_systems_have_no_crew_chief_to_look_at(monkeypatch):
    monkeypatch.setattr(crew_chief, "sys", SimpleNamespace(platform="linux"))
    assert look() == (False, 0) and _image(os.getpid()) == ""
    show(1)
