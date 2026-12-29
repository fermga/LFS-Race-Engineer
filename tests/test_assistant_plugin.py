"""The plugin for assistants: its files agree, and its starter finds the installed program."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

from lfs_telemetry.app.assistant_apps import ASSISTANTS
from lfs_telemetry.app.assistant_link import NAME

ROOT = Path(__file__).resolve().parent.parent
PLUGIN = ROOT / "plugin"
STARTER = PLUGIN / "start.cmd"
PLACE = r"Software\Microsoft\Windows\CurrentVersion\App Paths"
#: All that the common format lets a manifest say. One field more and some refuse it.
FIELDS = {"$schema", "name", "version", "description", "author"}
FIELDS |= {"homepage", "repository", "license", "keywords"}


def _read(*path: str) -> dict:
    return json.loads(ROOT.joinpath(*path).read_text(encoding="utf-8"))


def test_every_assistant_is_told_the_same():
    common, claude = (
        _read("plugin", "plugin.json"),
        _read("plugin", ".claude-plugin", "plugin.json"),
    )
    assert set(common) == FIELDS
    own = {field: claude.pop(field) for field in set(claude) - FIELDS}
    assert claude == {field: common[field] for field in FIELDS - {"$schema"}}
    assert own == {
        "displayName": "LFS Race Engineer",
        "mcpServers": {NAME: {"command": "${CLAUDE_PLUGIN_ROOT}/start.cmd"}},
    }
    assert _read("plugin", "mcp.json")["mcpServers"] == {
        NAME: {"type": "stdio", "command": "./start.cmd"}
    }

    (listed,) = _read(".claude-plugin", "marketplace.json")["plugins"]
    assert (listed["name"], listed["description"]) == (common["name"], common["description"])
    assert (ROOT / listed["source"]).resolve() == PLUGIN
    icon = PLUGIN / ".claude-plugin" / "icon.png"
    assert icon.read_bytes() == (ROOT / "assets" / "source" / "icon.png").read_bytes()


def test_the_steps_name_the_assistants_and_the_plugin_as_they_are_called():
    steps = (PLUGIN / "README.md").read_text(encoding="utf-8")
    for assistant in ASSISTANTS.values():
        assert assistant.name in " ".join(steps.split())
    market = _read(".claude-plugin", "marketplace.json")["name"]
    assert steps.count(f"plugin install {NAME}@{market}`") == 2  # Claude Code and Copilot
    assert steps.count(f"plugin add {NAME}@{market}`") == 1  # Codex
    assert steps.count("plugin marketplace add fermga/LFS-Race-Engineer`") == 3


def test_setup_writes_where_the_starter_looks():
    setup = (ROOT / "installer" / "lfs-race-engineer.iss").read_text(encoding="utf-8")
    entry = f'Root: HKA; Subkey: "{PLACE}\\{{#MyAppExeName}}"; ValueType: string; '
    assert f'{entry}ValueName: "Path"; ValueData: "{{app}}"; Flags: uninsdeletekey\n' in setup
    assert '#define MyAppExeName    "lfs-race-engineer.exe"\n' in setup
    starter = STARTER.read_bytes()
    assert starter.count(b"\n") == starter.count(b"\r\n")
    assert f'set "PLACE={PLACE}\\lfs-race-engineer.exe"\r\n' in starter.decode("ascii")


# With the registry and the program replaced: the ones of this PC are never asked or started.


def _start(folder: Path, written: dict[str, Path]) -> subprocess.CompletedProcess:
    registry = folder / "registry.cmd"
    asked = f'%2=="%%r\\{PLACE}\\lfs-race-engineer.exe" if "%3 %4"=="/v Path"'
    registry.write_text(
        "@echo off\n"
        f'for %%r in (HKCU HKLM) do if {asked} if exist "%~dp0%%r.txt" (\n'
        '  type "%~dp0%%r.txt"\n'
        "  exit /b 0\n"
        ")\n"
        "echo ERROR: not there 1>&2\n"
        "exit /b 1\n",
        encoding="ascii",
        newline="\r\n",
    )
    for root in ("HKCU", "HKLM"):
        answer = folder / f"{root}.txt"
        answer.unlink(missing_ok=True)
        if root in written:
            said = f"\n{root}\\{PLACE}\\lfs-race-engineer.exe\n    Path    REG_SZ    {written[root]}\n\n"
            answer.write_text(said, encoding="oem", newline="\r\n")
    text = STARTER.read_bytes().decode("ascii")
    for real, stand_in in (
        ("%SystemRoot%\\System32\\reg.exe query", f'call "{registry}" query'),
        ('if exist "%%b\\lfs-race-engineer.exe"', 'if exist "%%b\\program.cmd"'),
        ('"%FOLDER%\\lfs-race-engineer.exe" --mcp', '"%FOLDER%\\program.cmd" --mcp'),
    ):
        assert text.count(real) == 1
        text = text.replace(real, stand_in)
    starter = folder / "start.cmd"
    starter.write_bytes(text.encode("oem"))
    return subprocess.run([starter], input=b"a question\r\n", capture_output=True, timeout=30)


def _program(folder: Path) -> Path:
    """What stands for the program: says how it was called and gives back what it reads."""
    folder.mkdir(parents=True)
    (folder / "program.cmd").write_bytes(
        b'@echo off\r\necho %~nx0 %*\r\n%SystemRoot%\\System32\\findstr.exe "^"\r\nexit /b 5\r\n'
    )
    return folder


@pytest.mark.skipif(sys.platform != "win32", reason="the program only installs on Windows")
def test_the_starter_finds_the_program_wherever_it_was_installed(tmp_path):
    mine = _program(tmp_path / "Año & más (x86)" / "lfs-race-engineer")
    everyone = _program(tmp_path / "Program Files" / "lfs-race-engineer")
    gone = tmp_path / "removed by hand"
    for written in (
        {"HKCU": mine},
        {"HKLM": everyone},
        {"HKCU": gone, "HKLM": everyone},
    ):
        done = _start(tmp_path, written)
        assert (done.returncode, done.stderr) == (5, b"")
        assert done.stdout.split(b"\r\n")[:2] == [b"program.cmd --mcp", b"a question"]


@pytest.mark.skipif(sys.platform != "win32", reason="the program only installs on Windows")
def test_the_starter_says_what_is_missing(tmp_path):
    for written in ({}, {"HKCU": tmp_path / "removed by hand"}):
        done = _start(tmp_path, written)
        assert (done.returncode, done.stdout) == (1, b"")
        assert b"0.8.0 or later is not on this PC" in done.stderr
