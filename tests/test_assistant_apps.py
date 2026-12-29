"""Connecting an assistant: only its own entry changes in the settings of another program."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tomllib
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
from uuid import UUID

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
    for name in ("CODEX_HOME", "CLAUDE_CONFIG_DIR", "COPILOT_HOME"):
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
# Those that keep their servers in a JSON file
# ----------------------------------------------------------------------

#: Their file, and what their entries say besides the command.
IN_JSON = {
    "claude": ("roaming/Claude/claude_desktop_config.json", {}),
    "antigravity": (".gemini/config/mcp_config.json", {}),
    "copilot": (".copilot/mcp-config.json", {"type": "stdio", "tools": ["*"]}),
    "grok-build": (".cursor/mcp.json", {"type": "stdio"}),
    "lm-studio": (".lmstudio/mcp.json", {}),
}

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


def _settings(path: Path, text: str | None = SETTINGS) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    if text is not None:
        path.write_bytes(text.encode("utf-8"))
    return path


def _of_lm_studio(home: Path, folder: str) -> Path:
    """What each of its programs leaves in its *folder* the first time it is opened."""
    program = home / "Programs" / f"{folder.count('/')}.exe"
    note = home / folder / ".internal" / "app-install-location.json"
    for each in (program, note):
        each.parent.mkdir(parents=True, exist_ok=True)
    program.touch()
    note.write_text(json.dumps({"path": str(program), "argv": [str(program)]}), encoding="utf-8")
    return note


def _installed(home: Path, key: str, text: str | None = SETTINGS) -> Path:
    """The settings of the assistant *key*, on a PC that has it."""
    if key == "lm-studio":
        _of_lm_studio(home, ".lmstudio")
    return _settings(home / IN_JSON[key][0], text)


@pytest.mark.parametrize("key", IN_JSON)
def test_connecting_leaves_the_rest_of_the_settings_alone(home, program, key):
    _file, more = IN_JSON[key]
    path = _installed(home, key)
    assistant = apps.ASSISTANTS[key]
    assert assistant.installed()
    assert assistant.state() == ""

    assistant.connect()

    after = json.loads(path.read_text(encoding="utf-8"))
    assert after["mcpServers"].pop(NAME) == {**more, **apps.server_entry()}
    assert after == json.loads(SETTINGS)
    assert assistant.state() == "here"
    # As it was before, and nothing of the way it is written.
    copy = path.with_name(f"{path.name}.before-{NAME}")
    assert copy.read_bytes() == SETTINGS.encode("utf-8")
    assert sorted(path.parent.glob("*.*json*")) == [path, copy]

    assistant.disconnect()
    assert path.read_bytes() == SETTINGS.encode("utf-8")
    assert assistant.state() == ""


@pytest.mark.parametrize("key", IN_JSON)
@pytest.mark.parametrize("empty", [None, ""])
def test_one_without_settings_yet_gets_them(home, program, key, empty):
    _file, more = IN_JSON[key]
    path = _installed(home, key, empty)
    assistant = apps.ASSISTANTS[key]

    assistant.connect()
    assert json.loads(path.read_text(encoding="utf-8")) == {
        "mcpServers": {NAME: {**more, **apps.server_entry()}}
    }

    # Never without the list: LM Studio takes that for a broken file, and changes nothing.
    assistant.disconnect()
    assert json.loads(path.read_text(encoding="utf-8")) == {"mcpServers": {}}


@pytest.mark.parametrize("key", IN_JSON)
@pytest.mark.parametrize(
    "text",
    ["{ not json", "[]", '{"mcpServers": []}', '{"a": "\udcff"}', '{"a": 1} // a comment'],
)
def test_settings_that_are_not_understood_are_not_touched(home, program, key, text):
    path = _installed(home, key, None)
    path.write_bytes(text.encode("utf-8", "surrogateescape"))
    before = path.read_bytes()
    assistant = apps.ASSISTANTS[key]

    with pytest.raises(apps.ConnectError) as failed:
        assistant.connect()

    assert failed.value.kind == "settings"
    assert path.read_bytes() == before
    assert [entry.name for entry in path.parent.glob("*.*json*")] == [path.name]
    assert assistant.state() == ""


@pytest.mark.parametrize("key", IN_JSON)
def test_a_server_switched_off_in_the_settings_is_not_connected(home, program, key):
    path = _installed(home, key)
    assistant = apps.ASSISTANTS[key]
    assistant.connect()
    after = json.loads(path.read_text(encoding="utf-8"))
    after["mcpServers"][NAME]["disabled"] = True
    path.write_text(json.dumps(after), encoding="utf-8")
    assert assistant.state() == ""
    assistant.connect()
    assert assistant.state() == "here"


def _claude(folder: Path) -> Path:
    return _settings(folder / "claude_desktop_config.json")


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


@pytest.mark.parametrize("key", ["claude", "grok-build"])
def test_a_folder_left_by_an_app_that_is_gone_is_not_an_assistant(home, monkeypatch, key):
    _settings(home / IN_JSON[key][0])
    monkeypatch.setattr(apps, "_registered", lambda scheme: False)
    assert not apps.ASSISTANTS[key].installed()


def test_the_older_gemini_command_is_not_antigravity(home, program):
    gemini = home / ".gemini"
    gemini.mkdir()
    (gemini / "settings.json").write_text("{}")
    antigravity = apps.Antigravity()
    assert not antigravity.installed()

    # Opened once, it has a folder of its own. The one for the servers comes later.
    (gemini / "antigravity-cli").mkdir()
    assert antigravity.installed()
    antigravity.connect()
    assert antigravity.state() == "here"
    assert (gemini / "config" / "mcp_config.json").is_file()


def test_copilot_kept_in_another_folder_is_connected_there(home, program, monkeypatch):
    monkeypatch.setenv("COPILOT_HOME", str(home / "elsewhere"))
    copilot = apps.Copilot()
    assert not copilot.installed()
    path = _settings(home / "elsewhere" / "mcp-config.json")
    copilot.connect()
    assert NAME in json.loads(path.read_text(encoding="utf-8"))["mcpServers"]


def test_lm_studio_is_looked_for_where_it_looks_itself(home):
    studio = apps.LMStudio()
    assert not studio.installed()
    notes = {name: _of_lm_studio(home, name) for name in (".lmstudio", ".cache/lm-studio", "mine")}
    assert studio._folder() == home / ".cache" / "lm-studio"
    notes[".cache/lm-studio"].unlink()
    assert studio._folder() == home / ".lmstudio"
    pointer = home / ".lmstudio-home-pointer"
    pointer.write_text(f"{home / 'mine'}\n", encoding="utf-8")
    assert studio._folder() == home / "mine"
    notes["mine"].unlink()
    assert not studio.installed()


# ----------------------------------------------------------------------
# LM Studio Bionic
# ----------------------------------------------------------------------

BIONIC = ".lmstudio/apps/bionic"

#: As it writes it: a list, and in each entry all of these parts.
ITS_LIST = """{
  "servers": [
    {
      "id": "5e11a93c-9f4c-4f85-b291-e1d34519d295",
      "name": "files",
      "enabled": true,
      "connection": {
        "type": "stdio",
        "command": "npx",
        "args": [
          "-y"
        ],
        "env": {}
      }
    }
  ]
}"""


@pytest.fixture
def bionic(home) -> Path:
    """The list of the servers of Bionic, on a PC that has it. There is none at first."""
    return _of_lm_studio(home, BIONIC).with_name("ng-mcp.json")


def test_the_two_programs_of_lm_studio_are_told_apart(home):
    """They share a home, and neither reads the servers of the other."""
    first, second = apps.LMStudio(), apps.Bionic()
    note = _of_lm_studio(home, BIONIC)
    assert (first.installed(), second.installed()) == (False, True)
    _of_lm_studio(home, ".lmstudio")
    assert (first.installed(), second.installed()) == (True, True)
    note.write_text(json.dumps({"path": str(home / "gone.exe")}), encoding="utf-8")
    assert (first.installed(), second.installed()) == (True, False)


def test_connecting_bionic_adds_an_entry_to_its_list(program, bionic, monkeypatch):
    monkeypatch.delenv(user_dirs.ENV_HOME, raising=False)
    bionic.write_text(ITS_LIST, encoding="utf-8")
    assistant = apps.Bionic()
    assert assistant.state() == ""

    assistant.connect()
    assistant.connect()  # never twice in the list

    first, ours = json.loads(bionic.read_text(encoding="utf-8"))["servers"]
    assert first == json.loads(ITS_LIST)["servers"][0]
    # It takes none of the list when an entry lacks one of these.
    assert str(UUID(ours.pop("id"))) != first["id"]
    assert ours.pop("description")
    assert ours == {
        "name": NAME,
        "enabled": True,
        "connection": {"type": "stdio", "command": program, "args": ["--mcp"], "env": {}},
    }
    assert assistant.state() == "here"

    assistant.disconnect()
    assert bionic.read_text(encoding="utf-8") == ITS_LIST
    assert assistant.state() == ""


def test_bionic_without_a_list_yet_gets_one(program, bionic):
    assistant = apps.Bionic()
    assistant.disconnect()
    assert not bionic.exists()

    assistant.connect()
    assert assistant.state() == "here"

    assistant.disconnect()
    assert json.loads(bionic.read_text(encoding="utf-8")) == {"servers": []}


def test_a_profile_kept_elsewhere_is_told_to_bionic_too(program, bionic, monkeypatch):
    monkeypatch.setenv(user_dirs.ENV_HOME, "D:/portable")
    apps.Bionic().connect()
    [ours] = json.loads(bionic.read_text(encoding="utf-8"))["servers"]
    assert ours["connection"]["env"] == apps.server_entry()["env"]


@pytest.mark.parametrize("text", ["{ not json", "[]", '{"servers": {}}', '{"servers": ["files"]}'])
def test_a_list_of_bionic_that_is_not_understood_is_not_touched(program, bionic, text):
    bionic.write_text(text, encoding="utf-8")
    with pytest.raises(apps.ConnectError) as failed:
        apps.Bionic().connect()
    assert failed.value.kind == "settings"
    assert bionic.read_text(encoding="utf-8") == text
    assert apps.Bionic().state() == ""


def test_a_server_switched_off_in_bionic_is_not_connected(program, bionic):
    assistant = apps.Bionic()
    assistant.connect()
    after = json.loads(bionic.read_text(encoding="utf-8"))
    after["servers"][0]["enabled"] = False
    bionic.write_text(json.dumps(after), encoding="utf-8")
    assert assistant.state() == ""
    assistant.connect()
    assert assistant.state() == "here"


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
# ChatGPT, and Codex with it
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
def test_connecting_chatgpt_adds_its_table_at_the_end_and_nothing_else(home, program, end):
    text = TOML.replace("\n", end)
    path = _codex(home, text)
    codex = apps.ChatGPT()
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


def test_connecting_chatgpt_again_leaves_one_table(home, program, monkeypatch):
    monkeypatch.setenv(user_dirs.ENV_HOME, "D:/portable")
    path = _codex(home)
    codex = apps.ChatGPT()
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


def test_chatgpt_without_settings_yet_gets_them(home, program):
    path = _codex(home, None)
    codex = apps.ChatGPT()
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
def test_settings_of_chatgpt_that_are_not_understood_are_not_touched(home, program, text):
    path = _codex(home, text)
    with pytest.raises(apps.ConnectError) as failed:
        apps.ChatGPT().connect()
    assert failed.value.kind == "settings"
    assert path.read_bytes() == text.encode("utf-8")


def test_a_server_switched_off_in_chatgpt_is_not_connected(home, program):
    path = _codex(home)
    codex = apps.ChatGPT()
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
    monkeypatch.setattr(sys, "executable", r"C:\Programs\lfs.exe")
    monkeypatch.setenv(user_dirs.ENV_HOME, r"C:\Laps & more")
    assert apps.ClaudeCode()._program() is None


# ----------------------------------------------------------------------
# All of them
# ----------------------------------------------------------------------


def test_another_copy_of_the_program_is_told_apart(home, program, command, monkeypatch):
    for key in IN_JSON:
        _installed(home, key)
    _of_lm_studio(home, BIONIC)
    _codex(home)
    _extension(home, "2.1.358")
    for assistant in apps.ASSISTANTS.values():
        assistant.connect()
    assert apps.survey() == dict.fromkeys(apps.ASSISTANTS, "here")

    monkeypatch.setattr(sys, "executable", program.replace("LFS Race Engineer", "Beta"))
    assert apps.survey() == dict.fromkeys(apps.ASSISTANTS, "other")
    for assistant in apps.ASSISTANTS.values():
        assistant.connect()
    assert apps.survey() == dict.fromkeys(apps.ASSISTANTS, "here")


def test_a_pc_without_assistants_has_none(home, command, monkeypatch):
    monkeypatch.setattr(apps, "_registered", lambda scheme: False)
    assert apps.survey() == {}
    assert command.asked == []


def test_each_one_opens_with_the_question_as_it_was_typed(home, monkeypatch):
    _extension(home, "2.1.358")
    found = {key: each.address(QUESTION) for key, each in apps.ASSISTANTS.items()}
    # These have no address for it: the question is copied, to be pasted there.
    assert [key for key, address in found.items() if address is None] == [
        "antigravity",
        "bionic",
        "lm-studio",
    ]
    addresses = {key: address for key, address in found.items() if address is not None}
    assert {key: address.partition("?")[0] for key, address in addresses.items()} == {
        "chatgpt": "codex://threads/new",
        "claude": "claude://claude.ai/new",
        "claude-code": "vscode://anthropic.claude-code/open",
        "copilot": "vscode://agents/new",
        "grok-build": "cursor://anysphere.cursor-deeplink/prompt",
    }
    for address in addresses.values():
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


@pytest.mark.parametrize(
    ("client", "key"),
    [
        ("claude-ai", "claude"),
        ("local-agent-mode-lfs-race-engineer", "claude"),
        ("Claude Code", "claude-code"),
        ("claude-code", "claude-code"),
        ("codex-mcp-client", "chatgpt"),
        ("Visual Studio Code - Insiders", "copilot"),
        ("cursor-vscode", "grok-build"),
        ("lmstudio-mcp-server-session", "lm-studio"),
        ("Zed", ""),
        ("", ""),
    ],
)
def test_an_assistant_is_known_by_how_it_introduces_itself(client, key):
    assert apps.who(client) == key
    assert key == "" or key in apps.ASSISTANTS
