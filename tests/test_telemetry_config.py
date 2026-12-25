"""Opt-in setup must be reversible without keeping or replacing unrelated settings."""

from __future__ import annotations

import os
from pathlib import Path
from unittest.mock import Mock

import pytest

from lfs_telemetry import lfs_config, user_dirs
from lfs_telemetry.app import replay_launch
from lfs_telemetry.app import telemetry_config as backend
from lfs_telemetry.app.telemetry_config import (
    ConfigError,
    apply_config,
    inspect_config,
    undo_config,
)

_PRIVATE = b"Example Private \xe9-test\r\n"
_CFG = _PRIVATE + b"OutSim  Mode\t0  \r\nOutGauge Port 4000\nUnknown value"
_PORTS = {"outsim_port": 31000, "outgauge_port": 31001}


@pytest.fixture
def game(tmp_path, monkeypatch):
    root = tmp_path.resolve()
    monkeypatch.setenv(user_dirs.ENV_HOME, str(root / "studio"))
    monkeypatch.setattr(replay_launch, "_running", Mock(return_value=False))
    exe = root / "fake" / "LFS.exe"
    exe.parent.mkdir()
    exe.write_bytes(b"fixture")
    exe.with_name("cfg.txt").write_bytes(_CFG)
    return exe, exe.with_name("cfg.txt")


def _backup():
    (path,) = user_dirs.data_dir().glob("telemetry-*.json")
    return path


@pytest.mark.parametrize("bom", [b"", b"\xef\xbb\xbf"])
def test_inspect_apply_and_undo_preserve_unowned_bytes(game, bom):
    exe, cfg = game
    cfg.write_bytes(bom + _CFG)
    preview = inspect_config(exe, **_PORTS)
    assert not preview.can_undo
    assert preview.changes == tuple(lfs_config.REQUIRED_SETTINGS)
    assert "Private" not in repr(preview) and str(exe) not in repr(preview)
    assert not user_dirs.data_dir().exists()
    assert cfg.read_bytes() == bom + _CFG
    apply_config(preview)
    data = cfg.read_bytes()
    assert data.startswith(bom + _PRIVATE)
    assert data.endswith(b"OutSim  Mode\t2  \r\nOutGauge Port 31001\nUnknown value")
    assert b"OutSim Port 31000\r\n" in data
    assert b"InSim" not in data
    assert b"Private" not in _backup().read_bytes()
    assert b"Unknown" not in _backup().read_bytes()
    assert len(list(cfg.parent.iterdir())) == 2

    checked = inspect_config(exe, **_PORTS)
    assert checked.can_undo and not checked.changes
    apply_config(checked)
    cfg.write_bytes(data.replace(b"Unknown value", b"Other value"))
    undo_config(inspect_config(exe, outsim_port=30000, outgauge_port=30001))
    assert cfg.read_bytes() == bom + _CFG.replace(b"Unknown value", b"Other value")
    assert not inspect_config(exe, **_PORTS).can_undo


def test_changed_ports_and_two_installations_have_independent_single_undo(game):
    exe, cfg = game
    other = exe.parent.parent / "other" / "LFS.exe"
    other.parent.mkdir()
    other.touch()
    other.with_name("cfg.txt").write_bytes(_CFG)
    apply_config(inspect_config(exe, **_PORTS))
    first = cfg.read_bytes()
    second = inspect_config(exe, outsim_port=31000, outgauge_port=31002)
    assert second.changes == ("OutGauge Port",)
    apply_config(second)
    assert not inspect_config(other, **_PORTS).can_undo
    apply_config(inspect_config(other, **_PORTS))
    undo_config(inspect_config(exe, **_PORTS))
    assert cfg.read_bytes() == first
    assert not inspect_config(exe, **_PORTS).can_undo
    assert inspect_config(other, **_PORTS).can_undo


@pytest.mark.parametrize("change", [b"Other setting 12", b"OutGauge Port 9090"])
def test_stale_preview_and_modified_target_never_overwrite(game, change):
    exe, cfg = game
    preview = inspect_config(exe, **_PORTS)
    cfg.write_bytes(_CFG.replace(b"OutGauge Port 4000", change))
    with pytest.raises(ConfigError, match="conflict"):
        apply_config(preview)
    apply_config(inspect_config(exe, **_PORTS))
    previous = inspect_config(exe, **_PORTS)
    edited = cfg.read_bytes().replace(b"OutGauge Port 31001", b"OutGauge Port 20001")
    cfg.write_bytes(edited)
    with pytest.raises(ConfigError, match="conflict"):
        undo_config(previous)
    latest = inspect_config(exe, **_PORTS)
    assert not latest.can_undo
    with pytest.raises(ConfigError, match="conflict"):
        undo_config(latest)
    assert cfg.read_bytes() == edited


@pytest.mark.parametrize("ports", [(0, 1), (12, 12), (1, 65536), (1, -1)])
def test_bad_ports_are_refused(game, ports):
    with pytest.raises(ConfigError, match="invalid"):
        inspect_config(game[0], outsim_port=ports[0], outgauge_port=ports[1])


@pytest.mark.parametrize(
    "data",
    [
        b"",
        b"Unrelated settings\n",
        _CFG + b"\x00",
        _CFG + b"\nOutSim Mode 1",
        _CFG + b"\nOUTSIM MODE broken",
        _CFG + b"\nOutGauge Mode 7",
        _CFG + b"\nOutSim IP localhost extra",
        _CFG + b"\nOutSim IP 999.0.0.1",
        _CFG + b"\nOutSim Delay",
        _CFG + b"\nOutSim ID-1",
        _CFG + b"\nOutSim Port 70000",
    ],
)
def test_malformed_or_ambiguous_data_is_not_touched(game, data):
    exe, cfg = game
    cfg.write_bytes(data)
    with pytest.raises(ConfigError, match="invalid"):
        inspect_config(exe, **_PORTS)
    assert cfg.read_bytes() == data


def test_missing_or_linked_files_and_profile_in_game_are_rejected(game, monkeypatch):
    exe, cfg = game
    with pytest.raises(ConfigError, match="invalid"):
        inspect_config(cfg, **_PORTS)
    cfg.unlink()
    with pytest.raises(ConfigError, match="invalid"):
        inspect_config(exe, **_PORTS)
    cfg.write_bytes(_CFG)
    alias = cfg.with_name("alias")
    os.link(cfg, alias)
    with pytest.raises(ConfigError, match="invalid"):
        inspect_config(exe, **_PORTS)
    alias.unlink()
    monkeypatch.setenv(user_dirs.ENV_HOME, str(exe.parent / "profile"))
    with pytest.raises(ConfigError, match="invalid"):
        inspect_config(exe, **_PORTS)


def test_running_and_pending_spectator_recovery_are_rejected(game, monkeypatch):
    exe, cfg = game
    monkeypatch.setattr(replay_launch, "_running", Mock(return_value=True))
    with pytest.raises(ConfigError, match="busy"):
        inspect_config(exe, **_PORTS)
    monkeypatch.setattr(replay_launch, "_running", Mock(side_effect=OSError))
    with pytest.raises(ConfigError, match="failed"):
        inspect_config(exe, **_PORTS)
    monkeypatch.setattr(replay_launch, "_running", Mock(return_value=False))
    preview = inspect_config(exe, **_PORTS)
    pending = replay_launch.journal(legacy=True)
    pending.parent.mkdir()
    pending.write_bytes(b"unfinished")
    with pytest.raises(ConfigError, match="busy"):
        apply_config(preview)
    assert pending.read_bytes() == b"unfinished"
    assert cfg.read_bytes() == _CFG


def test_last_moment_start_preserves_existing_backup(game, monkeypatch):
    exe, cfg = game
    apply_config(inspect_config(exe, **_PORTS))
    first = cfg.read_bytes()
    backup = _backup().read_bytes()
    preview = inspect_config(exe, outsim_port=31100, outgauge_port=31101)
    monkeypatch.setattr(replay_launch, "_running", Mock(side_effect=[False, True]))
    with pytest.raises(ConfigError, match="busy"):
        apply_config(preview)
    assert cfg.read_bytes() == first
    assert _backup().read_bytes() == backup
    assert len(list(cfg.parent.iterdir())) == 2


def test_failed_replace_and_forged_undo_never_write_a_partial_file(game, monkeypatch):
    exe, cfg = game
    replace = Path.replace

    def fail(source, target):
        if target == cfg:
            raise OSError
        return replace(source, target)

    with monkeypatch.context() as patch:
        patch.setattr(Path, "replace", fail)
        with pytest.raises(ConfigError, match="failed"):
            apply_config(inspect_config(exe, **_PORTS))
    assert cfg.read_bytes() == _CFG
    assert not list(user_dirs.data_dir().glob("telemetry-*.json"))
    apply_config(inspect_config(exe, **_PORTS))
    original = cfg.read_bytes()
    _backup().write_bytes(
        b'{"before":{"OutSim Mode":"0\\nInjected 1"},"after":{"OutSim Mode":"2"}}'
    )
    with pytest.raises(ConfigError, match="conflict"):
        inspect_config(exe, **_PORTS)
    assert cfg.read_bytes() == original


def test_undo_requires_the_game_to_stay_closed(game, monkeypatch):
    exe, cfg = game
    apply_config(inspect_config(exe, **_PORTS))
    preview = inspect_config(exe, **_PORTS)
    data = cfg.read_bytes()
    backup = _backup().read_bytes()
    monkeypatch.setattr(replay_launch, "_running", Mock(side_effect=[False, True]))
    with pytest.raises(ConfigError, match="busy"):
        undo_config(preview)
    assert cfg.read_bytes() == data and _backup().read_bytes() == backup


def test_spectator_lock_and_external_edit_during_write_are_respected(game, monkeypatch):
    exe, cfg = game
    preview = inspect_config(exe, **_PORTS)
    with backend._lock(), pytest.raises(ConfigError, match="busy"):
        apply_config(preview)
    assert cfg.read_bytes() == _CFG
    calls = 0

    def edit():
        nonlocal calls
        calls += 1
        if calls == 2:
            cfg.write_bytes(_CFG + b"\nNew setting 1")
        return False

    monkeypatch.setattr(replay_launch, "_running", edit)
    with pytest.raises(ConfigError, match="conflict"):
        apply_config(preview)
    assert cfg.read_bytes().endswith(b"New setting 1")
    assert not list(user_dirs.data_dir().glob("telemetry-*"))


@pytest.mark.parametrize("committed", [True, False])
def test_interrupted_second_update_keeps_the_correct_undo(game, monkeypatch, committed):
    exe, cfg = game
    apply_config(inspect_config(exe, **_PORTS))
    first = cfg.read_bytes()
    replace = Path.replace
    backup = _backup()

    def interrupt(source, target):
        if target == backup:
            raise PermissionError
        return replace(source, target)

    with monkeypatch.context() as patch:
        patch.setattr(Path, "replace", interrupt)
        apply_config(inspect_config(exe, outsim_port=31100, outgauge_port=31101))
    assert backup.with_suffix(".pending").exists()
    if not committed:
        # Simulate the other possible interruption, immediately before the cfg swap.
        cfg.write_bytes(first)
    preview = inspect_config(exe, **_PORTS)
    assert preview.can_undo
    undo_config(preview)
    assert cfg.read_bytes() == (first if committed else _CFG)
    assert not list(user_dirs.data_dir().glob("telemetry-*"))
