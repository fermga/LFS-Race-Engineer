"""Patching cfg.txt must change only what it has to (ERR-56)."""

from __future__ import annotations

from pathlib import Path

import pytest

from lfs_telemetry import lfs_config
from lfs_telemetry.lfs_config import (
    REQUIRED_SETTINGS,
    LfsRunningError,
    patch_cfg,
    preview_cfg_patch,
)


@pytest.fixture(autouse=True)
def _lfs_not_running(monkeypatch):
    monkeypatch.setattr(lfs_config, "is_lfs_running", lambda: False)


def _lfs_dir(tmp_path: Path, content: bytes) -> Path:
    (tmp_path / "cfg.txt").write_bytes(content)
    return tmp_path


def _complete(eol: bytes = b"\r\n") -> bytes:
    return eol.join(f"{k} {v}".encode("latin-1") for k, v in REQUIRED_SETTINGS.items()) + eol


def test_bytes_that_splitlines_would_break_on_are_preserved(tmp_path):
    # 0x85 is NEL in latin-1; str.splitlines() cut this line in two.
    odd = b"Player Name ab\x85cd\x0bef\x1cgh"
    original = b"// cfg\r\n" + odd + b"\r\nOutSim Mode 0\r\n"
    lfs = _lfs_dir(tmp_path, original)

    patch_cfg(lfs)

    out = (lfs / "cfg.txt").read_bytes()
    assert odd + b"\r\n" in out
    assert out.count(b"Player Name") == 1
    assert b"\r\ncd" not in out


@pytest.mark.parametrize("eol", [b"\r\n", b"\n"])
def test_line_endings_and_every_other_line_are_kept(tmp_path, eol):
    original = (
        eol.join([b"Sound Lag 0.12", b"OutSim Mode 0", b"OutSim Port 4123", b"Wheel Turn 720"])
        + eol
    )
    lfs = _lfs_dir(tmp_path, original)

    result = patch_cfg(lfs)

    out = (lfs / "cfg.txt").read_bytes()
    lines = out.split(eol)
    assert lines[0] == b"Sound Lag 0.12"
    assert lines[1] == b"OutSim Mode 2"
    assert lines[2] == b"OutSim Port 30000"
    assert lines[3] == b"Wheel Turn 720"
    if eol == b"\n":
        assert b"\r" not in out
    else:
        assert out.count(b"\n") == out.count(b"\r\n")
    assert set(result.updated) == {"OutSim Mode", "OutSim Port"}
    assert "OutGauge Mode" in result.added
    assert out.endswith(eol)


def test_second_run_changes_nothing_and_does_not_rewrite(tmp_path):
    lfs = _lfs_dir(tmp_path, b"OutSim Mode 0\r\n")
    patch_cfg(lfs)
    cfg = lfs / "cfg.txt"
    first = cfg.read_bytes()
    stamp = cfg.stat().st_mtime_ns
    backup_stamp = (lfs / "cfg.txt.bak").stat().st_mtime_ns

    result = patch_cfg(lfs)

    assert result.updated == [] and result.added == []
    assert cfg.read_bytes() == first
    assert cfg.stat().st_mtime_ns == stamp
    assert (lfs / "cfg.txt.bak").stat().st_mtime_ns == backup_stamp


def test_already_correct_file_is_left_untouched_with_no_backup(tmp_path):
    lfs = _lfs_dir(tmp_path, _complete())
    result = patch_cfg(lfs)
    assert result.updated == [] and result.added == []
    assert (lfs / "cfg.txt").read_bytes() == _complete()
    assert not (lfs / "cfg.txt.bak").exists()
    assert result.backup_path is None


def test_backup_holds_the_file_as_it_was_before_the_change(tmp_path):
    original = b"OutSim Mode 0\r\nOutGauge Mode 0\r\n"
    lfs = _lfs_dir(tmp_path, original)
    result = patch_cfg(lfs)
    assert result.backup_path == lfs / "cfg.txt.bak"
    assert (lfs / "cfg.txt.bak").read_bytes() == original
    assert not (lfs / "cfg.txt.tmp").exists()


def test_ports_can_follow_the_capture_tab(tmp_path):
    lfs = _lfs_dir(tmp_path, _complete())
    result = patch_cfg(lfs, {"OutSim Port": "30010", "OutGauge Port": "30011"})
    out = (lfs / "cfg.txt").read_bytes()
    assert b"OutSim Port 30010\r\n" in out and b"OutGauge Port 30011\r\n" in out
    assert result.final_values["OutSim Port"] == "30010"
    assert preview_cfg_patch(lfs, {"OutSim Port": "30010"})["OutSim Port"] == ("30010", "30010")
    with pytest.raises(KeyError):
        patch_cfg(lfs, {"InSim Port": "29999"})


def test_file_without_final_newline_and_empty_file(tmp_path):
    lfs = _lfs_dir(tmp_path, b"OutSim Mode 2")
    patch_cfg(lfs)
    out = (lfs / "cfg.txt").read_bytes()
    assert out.startswith(b"OutSim Mode 2\n") and out.endswith(b"OutGauge ID 0\n")

    empty = tmp_path / "empty"
    empty.mkdir()
    (empty / "cfg.txt").write_bytes(b"")
    result = patch_cfg(empty)
    assert set(result.added) == set(REQUIRED_SETTINGS)


def test_refuses_to_patch_while_lfs_is_running(tmp_path, monkeypatch):
    original = b"OutSim Mode 0\r\n"
    lfs = _lfs_dir(tmp_path, original)
    monkeypatch.setattr(lfs_config, "is_lfs_running", lambda: True)

    with pytest.raises(LfsRunningError):
        patch_cfg(lfs)
    assert (lfs / "cfg.txt").read_bytes() == original

    patch_cfg(lfs, allow_running=True)
    assert (lfs / "cfg.txt").read_bytes() != original


def test_preview_reports_missing_wrong_and_correct_keys(tmp_path):
    lfs = _lfs_dir(tmp_path, b"OutSim Mode 2\r\nOutSim Port 1\r\n")
    preview = preview_cfg_patch(lfs)
    assert preview["OutSim Mode"] == ("2", "2")
    assert preview["OutSim Port"] == ("1", "30000")
    assert preview["OutGauge Mode"] == (None, "1")


def test_missing_cfg_is_a_clear_error(tmp_path):
    with pytest.raises(FileNotFoundError):
        patch_cfg(tmp_path)


def test_is_lfs_running_survives_undecodable_tasklist_output(monkeypatch):
    """tasklist answers in the OEM code page; a localised message must not crash."""
    import subprocess
    import sys

    monkeypatch.undo()  # use the real is_lfs_running
    monkeypatch.setattr(sys, "platform", "win32")

    class _Done:
        def __init__(self, stdout):
            self.stdout = stdout

    outputs = iter(
        [
            _Done(b"INFORMACI\xa2N: no hay tareas ejecutando.\r\n"),
            _Done(b'"LFS.exe","4321","Console","1","210.000 KB"\r\n'),
            _Done(None),
        ]
    )
    monkeypatch.setattr(subprocess, "run", lambda *a, **k: next(outputs))

    assert lfs_config.is_lfs_running() is False
    assert lfs_config.is_lfs_running() is True
    assert lfs_config.is_lfs_running() is False
