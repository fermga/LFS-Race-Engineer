"""The local spectator launcher never opens a real executable in these tests."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from unittest.mock import Mock

import pytest

from lfs_telemetry.app import replay_launch as launch
from lfs_telemetry.app.replay_launch import Result

PORT = 31999
CONFIG = (
    b"Driver \x80\xff\r\nOutGauge IP 10.1.2.3\r\nOutGauge Port 31123\r\n"
    b"OutGauge Mode 1\r\nOutSim Mode 2\r\nOutGauge ID 99"
)


@pytest.fixture
def game(tmp_path, monkeypatch):
    folder = tmp_path.resolve() / "Live For Speed"
    folder.mkdir()
    exe = folder / "LFS.exe"
    exe.touch()
    cfg = folder / "cfg.txt"
    cfg.write_bytes(CONFIG)
    monkeypatch.setattr(launch, "_running", Mock(return_value=False))
    monkeypatch.setattr(launch, "_start", Mock())
    return exe, cfg


def _pending(exe, mode="1"):
    path = launch.journal(legacy=True)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"exe": str(exe), "mode": mode}), encoding="utf-8")
    return path


@pytest.mark.parametrize("with_config", [False, True])
def test_launch_without_pedals_never_opens_or_validates_settings(game, with_config, monkeypatch):
    exe, cfg = game
    if not with_config:
        cfg.unlink()

    def guard(method):
        def checked(path, *args, **kwargs):
            assert path != cfg
            return method(path, *args, **kwargs)

        return checked

    def play():
        assert not launch.journal().exists()
        assert launch.supervise(exe, PORT) == Result.SUPERVISED

    launch._start.return_value.wait.side_effect = play
    with monkeypatch.context() as patch:
        patch.setattr(Path, "open", guard(Path.open))
        patch.setattr(Path, "stat", guard(Path.stat))
        assert launch.main([str(exe), "--insim", str(PORT)]) == Result.OK
    launch._start.assert_called_once_with(exe, PORT, None)
    assert not launch.journal().exists()
    assert set(exe.parent.iterdir()) == ({exe, cfg} if with_config else {exe})
    if with_config:
        assert cfg.read_bytes() == CONFIG


def test_pedals_toggle_restores_only_the_bit_even_if_lfs_rewrites_cfg(game):
    exe, cfg = game
    before = b"Screen Flags 14729730\r\n" + CONFIG
    cfg.write_bytes(before)

    def play():
        assert cfg.read_bytes() == before.replace(b"14729730", b"14729858")
        assert set(exe.parent.iterdir()) == {cfg, exe}
        assert json.loads(launch.journal().read_text(encoding="utf-8")) == {
            "exe": str(exe),
            "show_pedals": False,
        }
        assert not launch.journal(legacy=True).exists()
        cfg.write_bytes(CONFIG + b"\nNew setting 17\nScreen Flags 14729859")

    launch._start.return_value.wait.side_effect = play
    assert launch.main([str(exe), "--insim", str(PORT), "--show-pedals"]) == Result.OK
    assert cfg.read_bytes() == CONFIG + b"\nNew setting 17\nScreen Flags 14729731"
    assert not launch.has_pending()


@pytest.mark.parametrize("mirror_first", [False, True])
@pytest.mark.parametrize("pedals", [False, True])
def test_chase_mirror_preserves_cockpit_and_unrelated_settings(game, pedals, mirror_first):
    exe, cfg = game
    flags = b"Screen Flags 0\r\n"
    mirror = b"Mirror Follow 1\r\n"
    other = b"Mirror Internal 1\r\nAA 4\r\n" + CONFIG
    cfg.write_bytes((mirror + flags if mirror_first else flags + mirror) + other)
    args = [str(exe), "--insim", str(PORT), "--hide-chase-mirror"]
    record = {"exe": str(exe), "mirror_follow": True}
    if pedals:
        args.append("--show-pedals")
        flags = b"Screen Flags 128\r\n"
        record["show_pedals"] = False

    def play():
        temporary = b"Mirror Follow 0\r\n"
        assert (
            cfg.read_bytes() == (temporary + flags if mirror_first else flags + temporary) + other
        )
        assert json.loads(launch.journal().read_text(encoding="utf-8")) == record
        cfg.write_bytes(other.replace(b"Internal 1", b"Internal 0") + b"\n" + flags + temporary)

    launch._start.return_value.wait.side_effect = play
    assert launch.main(args) == Result.OK
    assert not launch.has_pending()
    assert cfg.read_bytes() == (
        other.replace(b"Internal 1", b"Internal 0") + b"\nScreen Flags 0\r\n" + mirror
    )


@pytest.mark.parametrize(
    "line",
    [
        b"Mirror Internal 1",
        b"Mirror Follow 0",
        b"Mirror Follow 2",
        b"Mirror Follow 01",
        b"Mirror Follow 1 extra",
        b"Mirror Follow 1\r\nMirror Follow 0",
        b"Mirror Follow 1\nmirror follow invalid",
    ],
)
def test_missing_hidden_or_invalid_chase_mirror_never_overrides_other_settings(game, line):
    exe, cfg = game
    before = b"Screen Flags 0\r\n" + line + b"\r\n" + CONFIG
    cfg.write_bytes(before)

    def play():
        assert cfg.read_bytes() == before.replace(b"Screen Flags 0", b"Screen Flags 128")
        assert json.loads(launch.journal().read_text(encoding="utf-8")) == {
            "exe": str(exe),
            "show_pedals": False,
        }

    launch._start.return_value.wait.side_effect = play
    assert launch.supervise(exe, PORT, show_pedals=True, hide_chase_mirror=True) == Result.OK
    assert cfg.read_bytes() == before and not launch.has_pending()


def test_chase_mirror_restore_skips_a_manual_change_back_to_one(game, monkeypatch):
    exe, cfg = game
    write = Mock(wraps=launch._write_display)
    monkeypatch.setattr(launch, "_write_display", write)
    before = b"Mirror Follow 1\r\nMirror Internal 1\r\nScreen Flags 14729858"
    cfg.write_bytes(before)

    def play():
        assert cfg.read_bytes() == before.replace(b"Follow 1", b"Follow 0")
        assert json.loads(launch.journal().read_text(encoding="utf-8")) == {
            "exe": str(exe),
            "mirror_follow": True,
        }
        cfg.write_bytes(before.replace(b"Internal 1", b"Internal 0"))

    launch._start.return_value.wait.side_effect = play
    assert launch.supervise(exe, PORT, show_pedals=True, hide_chase_mirror=True) == Result.OK
    assert not launch.has_pending()
    assert cfg.read_bytes() == before.replace(b"Internal 1", b"Internal 0")
    write.assert_called_once()


def test_launch_failure_restores_both_display_options(game):
    exe, cfg = game
    before = b"Screen Flags 14729730\nMirror Follow 1\n" + CONFIG
    cfg.write_bytes(before)
    launch._start.side_effect = OSError("failed")
    assert launch.supervise(exe, PORT, show_pedals=True, hide_chase_mirror=True) == Result.START
    assert cfg.read_bytes() == before and not launch.has_pending()


@pytest.mark.parametrize("missing", ["mirror_follow", "show_pedals"])
def test_partial_recovery_only_retries_the_missing_setting(game, missing):
    exe, cfg = game
    before = b"Mirror Follow 1\nScreen Flags 14729730"
    cfg.write_bytes(before)

    def play():
        assert cfg.read_bytes() == b"Mirror Follow 0\nScreen Flags 14729858"
        cfg.write_bytes(
            b"Screen Flags 14729859" if missing == "mirror_follow" else b"Mirror Follow 0"
        )

    launch._start.return_value.wait.side_effect = play
    assert launch.supervise(exe, PORT, show_pedals=True, hide_chase_mirror=True) == Result.RESTORE
    assert cfg.read_bytes() == (
        b"Screen Flags 14729731" if missing == "mirror_follow" else b"Mirror Follow 1"
    )
    assert json.loads(launch.journal().read_text(encoding="utf-8")) == {
        "exe": str(exe),
        missing: missing == "mirror_follow",
    }
    # One option is now deliberately set by the user. Retry only the other.
    cfg.write_bytes(b"Mirror Follow 0\nScreen Flags 14729859")
    assert launch.main([str(exe), "--recover"]) == Result.OK
    assert cfg.read_bytes() == (
        b"Mirror Follow 1\nScreen Flags 14729859"
        if missing == "mirror_follow"
        else b"Mirror Follow 0\nScreen Flags 14729731"
    )
    assert not launch.has_pending()


@pytest.mark.parametrize(
    "entry", [{"mirror_follow": False}, {"mirror_follow": 1}, {"mirror_internal": True}]
)
def test_invalid_mirror_record_is_never_applied(game, entry):
    exe, cfg = game
    before = b"Mirror Follow 0\nMirror Internal 0\nScreen Flags 14729858"
    cfg.write_bytes(before)
    pending = launch.journal()
    pending.parent.mkdir(parents=True, exist_ok=True)
    pending.write_text(
        json.dumps({"exe": str(exe), "show_pedals": False, **entry}), encoding="utf-8"
    )
    assert launch.supervise(exe, recover=True) == Result.RESTORE
    assert cfg.read_bytes() == before and pending.exists()
    launch._start.assert_not_called()


def test_pedals_restore_on_start_failure_and_retry_if_process_check_failed(game):
    exe, cfg = game
    before = b"Screen Flags 14729730\r\n" + CONFIG
    cfg.write_bytes(before)
    launch._start.side_effect = OSError("failed")
    assert launch.supervise(exe, PORT, show_pedals=True) == Result.START
    assert cfg.read_bytes() == before
    assert not launch.has_pending()
    launch._running.side_effect = [False, OSError("unavailable"), False]
    assert launch.supervise(exe, PORT, show_pedals=True) == Result.RESTORE
    assert launch.has_pending()
    assert cfg.read_bytes() == before.replace(b"14729730", b"14729858")
    assert launch.supervise(exe, PORT) == Result.RESTORE
    assert launch.supervise(exe.parent / "Other.exe", recover=True) == Result.RESTORE
    assert launch.main([str(exe), "--recover"]) == Result.OK
    assert not launch.has_pending()
    assert cfg.read_bytes() == before


@pytest.mark.parametrize(
    "line",
    [
        b"",
        b"Screen Flags 14729858",
        b"Screen Flags -1",
        b"Screen Flags 0xff",
        b"Screen Flags 4294967296",
        b"Screen Flags 0\x00",
        b"Screen Flags \xef\xbc\x90",
        b"Screen Flags 0x",
        b"Screen Flags 1\r\nScreen Flags 2",
        b"Screen Flags 0\rscreen flags invalid",
        b"Screen Flags ??\nScreen Flags 0",
    ],
)
def test_pedals_skip_active_missing_or_ambiguous_line(game, line):
    exe, cfg = game
    before = CONFIG + b"\n" + line
    cfg.write_bytes(before)
    mtime = cfg.stat().st_mtime_ns

    def play():
        assert not launch.has_pending()
        assert cfg.read_bytes() == before

    launch._start.return_value.wait.side_effect = play
    assert launch.supervise(exe, PORT, show_pedals=True) == Result.OK
    launch._start.assert_called_once_with(exe, PORT, None)
    assert cfg.stat().st_mtime_ns == mtime
    assert cfg.read_bytes() == before


def test_pedals_never_create_cfg_or_change_a_hard_link(game):
    exe, cfg = game
    cfg.unlink()
    assert launch.supervise(exe, PORT, show_pedals=True) == Result.OK
    assert not cfg.exists()
    other = exe.parent / "other"
    original = b"Screen Flags 14729730"
    other.write_bytes(original)
    cfg.hardlink_to(other)
    assert launch.supervise(exe, PORT, show_pedals=True) == Result.OK
    assert other.read_bytes() == original
    assert launch._start.call_count == 2 and not launch.has_pending()


@pytest.mark.parametrize("override", [True, False])
def test_pedals_handle_digit_width_changes_and_a_manual_override(game, override):
    exe, cfg = game
    before = b"\tScreen  Flags\t0  \r\n" + CONFIG
    cfg.write_bytes(before)

    def play():
        assert cfg.read_bytes() == before.replace(b"\t0 ", b"\t128 ")
        if override:
            cfg.write_bytes(before.replace(b"\t0 ", b"\t2 "))

    launch._start.return_value.wait.side_effect = play
    assert launch.supervise(exe, PORT, show_pedals=True) == Result.OK
    assert not launch.has_pending()
    assert cfg.read_bytes() == (before.replace(b"\t0 ", b"\t2 ") if override else before)


def test_pedal_recovery_retries_only_with_one_valid_setting(game):
    exe, cfg = game
    cfg.write_bytes(b"Screen Flags 0")
    launch._start.return_value.wait.side_effect = cfg.unlink
    assert launch.supervise(exe, PORT, show_pedals=True) == Result.RESTORE
    assert not cfg.exists()
    duplicate = b"Screen Flags 128\nScreen Flags 130"
    cfg.write_bytes(duplicate)
    assert launch.supervise(exe, recover=True) == Result.RESTORE
    assert launch.has_pending() and cfg.read_bytes() == duplicate
    cfg.write_bytes(b"Screen Flags 130")
    assert launch.supervise(exe, recover=True) == Result.OK
    assert cfg.read_bytes() == b"Screen Flags 2" and not launch.has_pending()


@pytest.mark.parametrize("step", ["journal", "enable", "restore"])
def test_pedals_write_failure_keeps_original_or_a_recoverable_record(game, monkeypatch, step):
    exe, cfg = game
    before = b"Screen Flags 0\n" + CONFIG
    cfg.write_bytes(before)
    calls = [None] * ["journal", "enable", "restore"].index(step)
    with monkeypatch.context() as patch:
        patch.setattr(launch.os, "fsync", Mock(side_effect=[*calls, OSError(), None]))
        result = launch.supervise(exe, PORT, show_pedals=True)
    if step == "restore":
        assert result == Result.RESTORE
        assert launch.has_pending() and cfg.read_bytes() == b"Screen Flags 128\n" + CONFIG
        assert launch.supervise(exe, recover=True) == Result.OK
    else:
        assert result == Result.START
        launch._start.assert_not_called()
    assert cfg.read_bytes() == before and not launch.has_pending()


def test_process_receives_the_chosen_path_and_only_the_insim_port(tmp_path, monkeypatch):
    exe = tmp_path / "Live For Speed" / "LFS.exe"
    process = Mock()
    monkeypatch.setattr(launch.subprocess, "Popen", process)
    monkeypatch.delattr(launch.sys, "frozen", raising=False)
    assert launch._start(exe, PORT) is process.return_value
    assert process.call_args.args == ([str(exe), "/insim=31999"],)
    assert process.call_args.kwargs["cwd"] == exe.parent


@pytest.mark.parametrize("value", ["yes", "no"])
def test_display_override_is_a_launch_argument_only(tmp_path, monkeypatch, value):
    exe = tmp_path.resolve() / "LFS.exe"
    exe.touch()
    process = Mock()
    monkeypatch.setattr(launch, "_running", lambda: False)
    monkeypatch.setattr(launch.subprocess, "Popen", process)
    assert launch.main([str(exe), "--insim", str(PORT), "--windowed", value]) == Result.OK
    assert process.call_args.args == ([str(exe), f"/insim={PORT}", f"/windowed={value}"],)
    assert not exe.with_name("cfg.txt").exists()


@pytest.mark.parametrize("extra", [["--recover"], ["--outgauge", "30001"], ["--windowed", "bad"]])
def test_cli_refuses_to_mix_new_launches_with_the_old_options(game, extra):
    exe, _ = game
    with pytest.raises(SystemExit) as failure:
        launch.main([str(exe), "--insim", str(PORT), *extra])
    assert failure.value.code == 2
    launch._start.assert_not_called()


@pytest.mark.parametrize("running", [True, OSError(), subprocess.TimeoutExpired("tasklist", 5)])
def test_running_or_uncertain_never_starts_another_process(game, running):
    exe, cfg = game
    launch._running.side_effect = [running]
    assert launch.supervise(exe, PORT) == (Result.BUSY if running is True else Result.CHECK)
    launch._start.assert_not_called()
    assert not launch.journal().exists()
    assert cfg.read_bytes() == CONFIG


def test_invalid_executable_or_insim_port_never_starts(game):
    exe, cfg = game
    for invalid in (cfg, Path("LFS.exe"), exe.parent / "missing" / "LFS.exe"):
        assert launch.supervise(invalid, PORT) == Result.CONFIG
    for port in (0, -1, 65536):
        assert launch.supervise(exe, port) == Result.CONFIG
    launch._start.assert_not_called()


def test_start_failure_leaves_no_recovery_to_do(game):
    exe, cfg = game
    launch._start.side_effect = OSError("failed")
    assert launch.supervise(exe, PORT) == Result.START
    assert cfg.read_bytes() == CONFIG
    assert not launch.journal().exists()


@pytest.mark.parametrize("old", ["0", "1"])
@pytest.mark.parametrize("spacing", [b"OutGauge Mode ", b"\tOutGauge  Mode\t"])
def test_only_explicit_recovery_restores_the_original_digit_and_preserves_other_bytes(
    game, old, spacing
):
    exe, cfg = game
    before = b"New setting 17\r\n" + CONFIG.replace(b"OutGauge Mode 1", spacing + b"2  ")
    cfg.write_bytes(before)
    pending = _pending(exe, old)
    assert launch.supervise(exe, PORT) == Result.RESTORE
    assert pending.exists() and cfg.read_bytes() == before
    assert launch.main([str(exe), "--recover"]) == Result.OK
    assert cfg.read_bytes() == before.replace(spacing + b"2", spacing + old.encode())
    assert not pending.exists()
    launch._start.assert_not_called()


@pytest.mark.parametrize("mode, expected", [(b"0", Result.CHANGED), (b"1", Result.OK)])
def test_legacy_recovery_preserves_a_manual_override_or_completed_restore(game, mode, expected):
    exe, cfg = game
    manual = CONFIG.replace(b"Mode 1", b"Mode " + mode)
    cfg.write_bytes(manual)
    pending = _pending(exe)
    assert launch.supervise(exe, recover=True) == expected
    assert cfg.read_bytes() == manual
    assert not pending.exists()
    launch._start.assert_not_called()


def test_legacy_recovery_waits_for_the_original_exe_to_be_closed(game, monkeypatch):
    exe, cfg = game
    before = CONFIG.replace(b"Mode 1", b"Mode 2")
    cfg.write_bytes(before)
    pending = _pending(exe)
    assert launch.supervise(exe.parent / "Other.exe", recover=True) == Result.RESTORE
    launch._running.side_effect = [OSError("unavailable"), True, False]
    assert launch.supervise(exe, recover=True) == Result.RESTORE
    assert pending.exists()

    def check_wait(seconds):
        assert cfg.read_bytes() == before

    wait = Mock(side_effect=check_wait)
    monkeypatch.setattr(launch.time, "sleep", wait)
    assert launch.main([str(exe), "--recover"]) == Result.OK
    wait.assert_called_once()
    assert cfg.read_bytes() == CONFIG
    assert not pending.exists()
    assert launch.supervise(exe, recover=True) == Result.OK
    launch._start.assert_not_called()


@pytest.mark.parametrize("mode", [b"", b"10", b"2 extra", b"2\nOutGauge Mode 2"])
def test_legacy_recovery_leaves_missing_or_ambiguous_values_untouched(game, mode):
    exe, cfg = game
    raw = CONFIG.replace(b"Mode 1", b"Mode " + mode)
    cfg.write_bytes(raw)
    pending = _pending(exe)
    assert launch.supervise(exe, recover=True) == Result.RESTORE
    assert cfg.read_bytes() == raw and pending.exists()


def test_legacy_recovery_never_creates_a_config_or_follows_a_hard_link(game):
    exe, cfg = game
    pending = _pending(exe)
    cfg.unlink()
    assert launch.supervise(exe, recover=True) == Result.RESTORE
    assert not cfg.exists()
    other = exe.parent / "other"
    before = CONFIG.replace(b"Mode 1", b"Mode 2")
    other.write_bytes(before)
    cfg.hardlink_to(other)
    assert launch.supervise(exe, recover=True) == Result.RESTORE
    assert other.read_bytes() == before and pending.exists()


@pytest.mark.parametrize("text", ["malformed", '["foo"]', '{"mode": "0"}'])
def test_unreadable_journal_never_starts_or_overwrites(game, text):
    exe, cfg = game
    pending = _pending(exe)
    pending.write_text(text, encoding="utf-8")
    assert launch.supervise(exe, PORT) == Result.RESTORE
    assert launch.supervise(exe, recover=True) == Result.RESTORE
    assert pending.read_text(encoding="utf-8") == text
    assert cfg.read_bytes() == CONFIG
    launch._start.assert_not_called()
