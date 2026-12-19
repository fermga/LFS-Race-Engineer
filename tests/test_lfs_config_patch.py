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


# ---------------------------------------------------------------------------
# InSim at every start: LFS's start-up script
# ---------------------------------------------------------------------------

# The script as LFS 0.8D ships it.
_STOCK_AUTOEXEC = (
    b"// This script is run when LFS reaches the main entry screen\r\n"
    b"// You can use it for initialisations, running scripts, etc.\r\n"
)


def _with_autoexec(tmp_path: Path, content: bytes | None) -> Path:
    if content is not None:
        script = lfs_config.autoexec_path_for(tmp_path)
        script.parent.mkdir(parents=True)
        script.write_bytes(content)
    return tmp_path


def test_insim_line_is_added_to_the_stock_script_and_nothing_else_changes(tmp_path):
    lfs = _with_autoexec(tmp_path, _STOCK_AUTOEXEC)
    assert lfs_config.insim_autostart_port(lfs) is None

    result = lfs_config.enable_insim_autostart(lfs)

    script = lfs / "data" / "script" / "autoexec.lfs"
    assert result.changed and result.port == 29999 and result.path == script
    assert script.read_bytes() == (
        _STOCK_AUTOEXEC
        + b"\r\n// Added by LFS Race Engineer: open InSim at every start\r\n/insim 29999\r\n"
    )
    assert result.backup_path is not None and result.backup_path.read_bytes() == _STOCK_AUTOEXEC
    assert lfs_config.insim_autostart_port(lfs) == 29999
    assert not list(script.parent.glob("*.tmp"))


def test_a_second_run_changes_nothing_and_writes_nothing(tmp_path):
    lfs = _with_autoexec(tmp_path, _STOCK_AUTOEXEC)
    lfs_config.enable_insim_autostart(lfs)
    script = lfs_config.autoexec_path_for(lfs)
    before = (script.read_bytes(), script.stat().st_mtime_ns)

    again = lfs_config.enable_insim_autostart(lfs)

    assert (again.changed, again.backup_path, again.port) == (False, None, 29999)
    assert (script.read_bytes(), script.stat().st_mtime_ns) == before


@pytest.mark.parametrize("existing", [b"/insim 30123", b"  /insim=30123  ", b"/INSIM 30123"])
def test_a_line_of_the_user_is_set_in_place_not_duplicated(tmp_path, existing):
    content = b"// mine\n/shift f8\n" + existing + b"\n/window 1280 720\n"
    lfs = _with_autoexec(tmp_path, content)
    assert lfs_config.insim_autostart_port(lfs) == 30123

    result = lfs_config.enable_insim_autostart(lfs, 29999)

    assert result.changed
    assert lfs_config.autoexec_path_for(lfs).read_bytes() == (
        b"// mine\n/shift f8\n/insim 29999\n/window 1280 720\n"
    )


def test_a_commented_line_does_not_count(tmp_path):
    lfs = _with_autoexec(tmp_path, b"// /insim 29999\r\n")
    assert lfs_config.insim_autostart_port(lfs) is None
    lfs_config.enable_insim_autostart(lfs, 29999)
    assert lfs_config.autoexec_path_for(lfs).read_bytes().count(b"/insim 29999") == 2
    assert lfs_config.insim_autostart_port(lfs) == 29999


def test_bytes_of_the_script_are_kept_as_they_are(tmp_path):
    # A comment in the user's code page; 0x85 would be a line break for str.splitlines.
    odd = b"// r\xe9glage \x85 mando\r\n/axis 1 steer\r\n"
    lfs = _with_autoexec(tmp_path, odd)

    lfs_config.enable_insim_autostart(lfs, 29998)

    out = lfs_config.autoexec_path_for(lfs).read_bytes()
    assert out.startswith(odd) and out.endswith(b"/insim 29998\r\n")


@pytest.mark.parametrize("content", [None, b"", b"\r\n"])
def test_a_missing_or_empty_script_is_created(tmp_path, content):
    lfs = _with_autoexec(tmp_path, content)

    result = lfs_config.enable_insim_autostart(lfs)

    assert result.changed and lfs_config.insim_autostart_port(lfs) == 29999
    assert lfs_config.autoexec_path_for(lfs).read_bytes() == (
        b"// Added by LFS Race Engineer: open InSim at every start\r\n/insim 29999\r\n"
    )
    assert (result.backup_path is None) == (content is None)


def test_disabling_puts_the_stock_script_back(tmp_path):
    lfs = _with_autoexec(tmp_path, _STOCK_AUTOEXEC)
    lfs_config.enable_insim_autostart(lfs)

    result = lfs_config.disable_insim_autostart(lfs)

    assert result.changed and result.port is None
    assert lfs_config.autoexec_path_for(lfs).read_bytes() == _STOCK_AUTOEXEC
    assert lfs_config.insim_autostart_port(lfs) is None
    assert lfs_config.disable_insim_autostart(lfs).changed is False
    assert lfs_config.disable_insim_autostart(tmp_path / "nowhere").changed is False


def test_a_port_that_is_not_one_is_refused(tmp_path):
    lfs = _with_autoexec(tmp_path, _STOCK_AUTOEXEC)
    for port in (0, 70_000, -1):
        with pytest.raises(ValueError, match="not a TCP port"):
            lfs_config.enable_insim_autostart(lfs, port)
    assert lfs_config.autoexec_path_for(lfs).read_bytes() == _STOCK_AUTOEXEC


def test_the_command_line_can_enable_it(tmp_path, capsys):
    lfs = _with_autoexec(_lfs_dir(tmp_path, _complete()), _STOCK_AUTOEXEC)

    assert lfs_config.main(["--insim-autostart", str(lfs)]) == 0
    assert lfs_config.insim_autostart_port(lfs) == 29999
    assert "now opens InSim on port 29999" in capsys.readouterr().out

    assert lfs_config.main([str(lfs), "--insim-autostart=30500"]) == 0
    assert lfs_config.insim_autostart_port(lfs) == 30500
    assert lfs_config.main([str(lfs), "--insim-autostart=abc"]) == 1
