"""Connecting an assistant: only its own entry changes in the settings of another program."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tomllib
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import pytest

from lfs_telemetry import user_dirs
from lfs_telemetry.app import assistant_apps as apps
from lfs_telemetry.app.assistant_link import NAME

QUESTION = "¿Dónde pierdo tiempo en la vuelta 7? Ruedas & frenos, 100 %"


@pytest.fixture
def home(tmp_path, monkeypatch) -> Path:
    """A PC with nothing installed: no test may see the real settings."""
    for name in ("HOME", "USERPROFILE"):
        monkeypatch.setenv(name, str(tmp_path))
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "local"))
    monkeypatch.setenv("APPDATA", str(tmp_path / "roaming"))
    monkeypatch.setenv("PATH", str(tmp_path / "nothing"))
    for name in ("CODEX_HOME", "CLAUDE_CONFIG_DIR"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setattr(apps, "_registered", lambda scheme: True)
    return tmp_path


@pytest.fixture
def program(monkeypatch) -> str:
    """The packaged program, in a folder with what Windows allows in a name."""
    path = r"C:\Programs\LFS Race Engineer\ñu's\lfs-race-engineer.exe"
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "executable", path)
    return path


def test_the_command_is_the_program_itself_without_its_window(monkeypatch, program):
    assert apps.server_command() == [program, "--mcp"]
    monkeypatch.setattr(sys, "frozen", False)
    assert apps.server_command() == [program, "-m", "lfs_telemetry.studio", "--mcp"]


def test_a_profile_kept_elsewhere_is_told_to_the_server(monkeypatch, program):
    monkeypatch.delenv(user_dirs.ENV_HOME, raising=False)
    assert "env" not in apps.server_entry()
    monkeypatch.setenv(user_dirs.ENV_HOME, "D:/portable")
    assert apps.server_entry()["env"] == {user_dirs.ENV_HOME: str(Path("D:/portable"))}


def test_the_entry_to_copy_is_the_one_that_is_written(program):
    assert json.loads(apps.entry_to_copy()) == {"mcpServers": {NAME: apps.server_entry()}}


# ----------------------------------------------------------------------
# The Claude app
# ----------------------------------------------------------------------

SETTINGS = """{
  "preferences": {
    "language": "español",
    "zoom": 1.0,
    "folders": []
  },
  "mcpServers": {
    "files": {
      "command": "npx",
      "args": [
        "-y",
        "files"
      ],
      "env": {
        "KEY": "secret"
      }
    }
  }
}"""


def _claude(folder: Path, text: str | None = SETTINGS) -> Path:
    folder.mkdir(parents=True)
    path = folder / "claude_desktop_config.json"
    if text is not None:
        path.write_bytes(text.encode("utf-8"))
    return path


def test_connecting_claude_leaves_the_rest_of_its_settings_alone(home, program):
    path = _claude(home / "roaming" / "Claude")
    claude = apps.ClaudeApp()
    assert claude.installed()
    assert claude.state() == ""

    claude.connect()

    after = json.loads(path.read_text(encoding="utf-8"))
    assert after["mcpServers"].pop(NAME) == apps.server_entry()
    assert after == json.loads(SETTINGS)
    assert claude.state() == "here"
    # As it was before, and nothing of the way it is written.
    copy = path.with_name(f"{path.name}.before-{NAME}")
    assert copy.read_bytes() == SETTINGS.encode("utf-8")
    assert sorted(path.parent.iterdir()) == [path, copy]

    claude.disconnect()
    assert path.read_bytes() == SETTINGS.encode("utf-8")
    assert claude.state() == ""


def test_claude_without_settings_yet_gets_them(home, program):
    path = _claude(home / "roaming" / "Claude", None)
    claude = apps.ClaudeApp()

    claude.connect()
    assert json.loads(path.read_text(encoding="utf-8")) == {
        "mcpServers": {NAME: apps.server_entry()}
    }

    claude.disconnect()
    assert json.loads(path.read_text(encoding="utf-8")) == {}


@pytest.mark.parametrize("text", ["{ not json", "[]", '{"mcpServers": []}', '{"a": "\udcff"}'])
def test_settings_of_claude_that_are_not_understood_are_not_touched(home, program, text):
    path = _claude(home / "roaming" / "Claude", None)
    path.write_bytes(text.encode("utf-8", "surrogateescape"))
    before = path.read_bytes()

    with pytest.raises(apps.ConnectError) as failed:
        apps.ClaudeApp().connect()

    assert failed.value.kind == "settings"
    assert path.read_bytes() == before
    assert [entry.name for entry in path.parent.iterdir()] == [path.name]
    assert apps.ClaudeApp().state() == ""


def test_the_packaged_claude_reads_its_own_folder_and_not_the_one_its_button_opens(home, program):
    documented = _claude(home / "roaming" / "Claude")
    package = home / "local" / "Packages" / "Claude_abc123" / "LocalCache" / "Roaming" / "Claude"
    private = _claude(package)
    claude = apps.ClaudeApp()

    claude.connect()
    assert NAME in private.read_text(encoding="utf-8")
    assert NAME not in documented.read_text(encoding="utf-8")
    claude.disconnect()

    # What the package keeps today, whichever of them was written last.
    moved = _claude(home / "local" / "Claude-Data" / "claude_abc123")
    os.utime(moved, (1, 1))
    claude.connect()
    assert NAME in moved.read_text(encoding="utf-8")
    assert NAME not in private.read_text(encoding="utf-8")


def test_a_folder_left_by_a_claude_that_is_gone_is_not_an_assistant(home, monkeypatch):
    _claude(home / "roaming" / "Claude")
    monkeypatch.setattr(apps, "_registered", lambda scheme: False)
    assert not apps.ClaudeApp().installed()


def test_settings_that_cannot_be_written_are_said_so(home, program, monkeypatch):
    path = _claude(home / "roaming" / "Claude")

    def refuse(target: Path, content: bytes) -> None:
        raise PermissionError(13, "in use")

    monkeypatch.setattr(apps, "put", refuse)
    with pytest.raises(apps.ConnectError) as failed:
        apps.ClaudeApp().connect()
    assert failed.value.kind == "write"
    assert path.read_bytes() == SETTINGS.encode("utf-8")


# ----------------------------------------------------------------------
# Codex
# ----------------------------------------------------------------------

TOML = """# my settings
model = "gpt"   # the one I like
notify = ["a", "b"]

[mcp_servers.files]
command = "npx"
args = [
  "-y",
  "files",
]

[mcp_servers.files.env]
KEY = "secret"

[projects."C:\\\\work"]
trust_level = "trusted"
"""


def _codex(home: Path, text: str | None = TOML) -> Path:
    folder = home / ".codex"
    folder.mkdir()
    path = folder / "config.toml"
    if text is not None:
        path.write_bytes(text.encode("utf-8"))
    return path


@pytest.mark.parametrize("end", ["\n", "\r\n"])
def test_connecting_codex_adds_its_table_at_the_end_and_nothing_else(home, program, end):
    text = TOML.replace("\n", end)
    path = _codex(home, text)
    codex = apps.Codex()
    assert codex.installed()
    assert codex.state() == ""

    codex.connect()

    after = path.read_bytes().decode("utf-8")
    assert after.startswith(text)
    assert after.count("\n") == after.count(end)
    entry = tomllib.loads(after)["mcp_servers"][NAME]
    # Its first question loads the analysis: ten seconds may not be enough.
    assert entry == {**apps.server_entry(), "startup_timeout_sec": 30}
    assert codex.state() == "here"
    assert path.with_name(f"{path.name}.before-{NAME}").read_bytes() == text.encode("utf-8")

    codex.disconnect()
    assert path.read_bytes() == text.encode("utf-8")
    assert codex.state() == ""


def test_connecting_codex_again_leaves_one_table(home, program, monkeypatch):
    monkeypatch.setenv(user_dirs.ENV_HOME, "D:/portable")
    path = _codex(home)
    codex = apps.Codex()
    codex.connect()
    once = path.read_bytes()
    codex.connect()
    assert path.read_bytes() == once
    assert codex.state() == "here"

    # What Codex notes of its own about the server goes with it.
    own = f'\n[mcp_servers.{NAME}.tools.lap_report]\napproval_mode = "approve"\n\n[after]\nx = 1\n'
    path.write_bytes(once + own.encode())
    codex.disconnect()
    assert path.read_text(encoding="utf-8") == TOML + "\n[after]\nx = 1\n"


def test_codex_without_settings_yet_gets_them(home, program):
    path = _codex(home, None)
    codex = apps.Codex()
    codex.disconnect()
    assert not path.exists()

    codex.connect()
    assert set(tomllib.loads(path.read_text(encoding="utf-8"))) == {"mcp_servers"}
    codex.disconnect()
    assert path.read_bytes() == b""


@pytest.mark.parametrize(
    "text",
    [
        "model = ",
        'mcp_servers = { files = { command = "npx" } }\n',
        f'[mcp_servers]\n"{NAME}" = {{ command = "other" }}\n',
    ],
)
def test_settings_of_codex_that_are_not_understood_are_not_touched(home, program, text):
    path = _codex(home, text)
    with pytest.raises(apps.ConnectError) as failed:
        apps.Codex().connect()
    assert failed.value.kind == "settings"
    assert path.read_bytes() == text.encode("utf-8")


def test_a_server_switched_off_in_codex_is_not_connected(home, program):
    path = _codex(home)
    codex = apps.Codex()
    codex.connect()
    text = path.read_text(encoding="utf-8")
    wait = "startup_timeout_sec = 30\n"
    path.write_text(text.replace(wait, f"{wait}enabled = false\n"), encoding="utf-8")
    assert codex.state() == ""
    codex.connect()
    assert codex.state() == "here"


# ----------------------------------------------------------------------
# Claude Code
# ----------------------------------------------------------------------


class _Command:
    """What ``claude mcp`` does with its own settings."""

    def __init__(self, home: Path) -> None:
        self.settings = home / ".claude.json"
        self.asked: list[list[str]] = []
        self.fails = ""

    def __call__(self, command, **options) -> subprocess.CompletedProcess[str]:
        self.asked.append(command)
        assert options["stdin"] == subprocess.DEVNULL
        assert options["timeout"] > 0
        if self.fails:
            return subprocess.CompletedProcess(command, 1, "", self.fails + "\n")
        settings = json.loads(self.settings.read_text()) if self.settings.exists() else {}
        servers = settings.setdefault("mcpServers", {})
        verb = command[2]
        if verb == "remove":
            assert command[3:] == [NAME, "--scope", "user"]
            del servers[NAME]
        else:
            assert verb == "add"
            split = command.index("--")
            assert command[split - 1] == NAME
            assert NAME not in servers
            options_given = command[3 : split - 1]
            env = {}
            if "--env" in options_given:
                name, _, value = options_given[options_given.index("--env") + 1].partition("=")
                env[name] = value
            servers[NAME] = {
                "type": "stdio",
                "command": command[split + 1],
                "args": command[split + 2 :],
                "env": env,
            }
        self.settings.write_text(json.dumps(settings))
        return subprocess.CompletedProcess(command, 0, "done", "")


@pytest.fixture
def command(home, monkeypatch) -> _Command:
    fake = _Command(home)
    monkeypatch.setattr(apps.subprocess, "run", fake)
    return fake


def _extension(home: Path, version: str, editor: str = ".vscode") -> Path:
    folder = home / editor / "extensions" / f"anthropic.claude-code-{version}-win32-x64"
    path = folder / "resources" / "native-binary" / "claude.exe"
    path.parent.mkdir(parents=True)
    path.write_bytes(b"")
    return path


@pytest.mark.parametrize("portable", [None, "D:/portable = here"])
def test_claude_code_is_asked_with_its_own_command(home, program, command, monkeypatch, portable):
    if portable is None:
        monkeypatch.delenv(user_dirs.ENV_HOME, raising=False)
    else:
        monkeypatch.setenv(user_dirs.ENV_HOME, portable)
    code = apps.ClaudeCode()
    assert not code.installed()
    _extension(home, "2.1.99")
    newest = _extension(home, "2.1.358")
    assert code.installed()
    assert code.state() == ""

    code.connect()
    assert code.state() == "here"
    assert [asked[0] for asked in command.asked] == [str(newest)]
    # Options go before the name, and another one after the variables, which take all they find.
    asked = command.asked[-1]
    if portable is not None:
        assert asked[asked.index("--env") + 2].startswith("--")

    # A name it has is refused: the old one goes first.
    code.connect()
    assert [asked[2] for asked in command.asked] == ["add", "remove", "add"]

    code.disconnect()
    assert code.state() == ""
    code.disconnect()
    assert len(command.asked) == 4


def test_what_claude_code_says_of_a_failure_is_kept(home, program, command):
    _extension(home, "2.1.358")
    command.fails = "Error: not today"
    with pytest.raises(apps.ConnectError, match="not today") as failed:
        apps.ClaudeCode().connect()
    assert failed.value.kind == "command"


def test_claude_code_installed_by_itself_goes_first(home):
    _extension(home, "2.1.358")
    own = home / ".local" / "bin" / "claude.exe"
    own.parent.mkdir(parents=True)
    own.write_bytes(b"")
    assert apps.ClaudeCode()._program() == own


def test_a_script_of_npm_is_not_given_a_path_its_interpreter_would_read(home, monkeypatch):
    folder = home / "npm"
    folder.mkdir()
    (folder / "claude.cmd").write_bytes(b"")
    monkeypatch.setenv("PATH", os.pathsep.join(["", "relative", str(folder)]))
    monkeypatch.setattr(sys, "executable", r"C:\Programs\lfs.exe")
    assert apps.ClaudeCode()._program() == folder / "claude.cmd"
    monkeypatch.setattr(sys, "executable", r"C:\Tools & more\lfs.exe")
    assert apps.ClaudeCode()._program() is None


# ----------------------------------------------------------------------
# All of them
# ----------------------------------------------------------------------


def test_another_copy_of_the_program_is_told_apart(home, program, command, monkeypatch):
    _claude(home / "roaming" / "Claude")
    _codex(home)
    _extension(home, "2.1.358")
    for assistant in apps.ASSISTANTS.values():
        assistant.connect()
    assert apps.survey() == {"claude": "here", "claude-code": "here", "codex": "here"}

    monkeypatch.setattr(sys, "executable", program.replace("LFS Race Engineer", "Beta"))
    assert apps.survey() == {"claude": "other", "claude-code": "other", "codex": "other"}
    for assistant in apps.ASSISTANTS.values():
        assistant.connect()
    assert apps.survey() == {"claude": "here", "claude-code": "here", "codex": "here"}


def test_a_pc_without_assistants_has_none(home, command):
    assert apps.survey() == {}
    assert command.asked == []


def test_each_one_opens_with_the_question_as_it_was_typed(home, monkeypatch):
    _extension(home, "2.1.358")
    found = {key: each.address(QUESTION) for key, each in apps.ASSISTANTS.items()}
    assert {key: address.partition("?")[0] for key, address in found.items()} == {
        "claude": "claude://claude.ai/new",
        "claude-code": "vscode://anthropic.claude-code/open",
        "codex": "codex://threads/new",
    }
    for address in found.values():
        assert address.isascii()
        [value] = parse_qs(urlsplit(address).query).values()
        assert value == [QUESTION]


def test_claude_code_opens_where_it_is_installed(home, monkeypatch):
    code = apps.ClaudeCode()
    assert code.address("hi") == "claude-cli://open?q=hi"
    _extension(home, "2.1.358", ".cursor")
    assert code.address("hi") == "cursor://anthropic.claude-code/open?prompt=hi"


def test_no_address_when_windows_would_not_open_it(home, monkeypatch):
    claude = apps.ClaudeApp()
    assert claude.address("a" * 1900) is not None
    assert claude.address("ñ" * 1900) is None
    monkeypatch.setattr(apps, "_registered", lambda scheme: False)
    assert claude.address("hi") is None


@pytest.mark.skipif(sys.platform != "win32", reason="the addresses of Windows")
def test_the_addresses_that_windows_opens_are_asked_to_windows():
    assert not apps._registered("lfs-race-engineer-nobody-has-this")
    assert not apps._registered("txtfile")  # a type of file, not of address
