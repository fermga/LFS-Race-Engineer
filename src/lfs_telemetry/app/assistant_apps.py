"""The assistants of this PC that can read the laps, and connecting them to the program.

An assistant that takes tools is told once which program gives them: an entry
in its own settings with the command. From then on it starts the server by
itself (:mod:`.assistant_server`). This module finds the assistants that are
installed, puts that entry in the one the user picks and takes it away again.
It also knows the address that opens each of them with a question typed: it is
the user who sends it.

Most of them keep their settings in a file made to be edited. It is changed
only when it can be understood, everything else in it stays, and a copy of how
it was is left beside it. Claude Code writes its own file all the time, so it is
asked to do it, with the command it has for this.

They are programs of this PC. The page of an assistant in a browser, the Gemini
app and the Copilot of Windows take no server that runs here.
"""

from __future__ import annotations

import contextlib
import json
import logging
import os
import re
import subprocess
import sys
import tomllib
import uuid
from abc import ABC, abstractmethod
from collections.abc import Mapping
from pathlib import Path
from typing import Any, ClassVar
from urllib.parse import quote

from .. import user_dirs
from .assistant_link import NAME, put

_LOG = logging.getLogger(__name__)

#: How long the command of Claude Code may take (s). It takes less than one.
_COMMAND_S = 30.0
#: Windows opens addresses of about two thousand characters, not much longer ones.
_LONGEST_ADDRESS = 2000


class ConnectError(Exception):
    """An assistant could not be connected or disconnected.

    ``kind`` says why, for the window to word it: its ``settings`` are not what
    was expected, they could not be written (``write``), or its own ``command``
    failed. ``key`` is the assistant, when there were several to go through.
    """

    def __init__(self, kind: str, detail: str) -> None:
        super().__init__(detail)
        self.kind = kind
        self.key = ""


def server_command() -> list[str]:
    """What an assistant has to start: this very program, without its window."""
    if getattr(sys, "frozen", False):
        return [sys.executable, "--mcp"]
    return [sys.executable, "-m", "lfs_telemetry.studio", "--mcp"]


def server_entry() -> dict[str, Any]:
    """The entry they all take: the command, its arguments and its variables."""
    command, *arguments = server_command()
    entry: dict[str, Any] = {"command": command, "args": arguments}
    home = user_dirs.home_override()
    if home is not None:
        entry["env"] = {user_dirs.ENV_HOME: str(home)}
    return entry


def entry_to_copy() -> str:
    """The entry as most of the other assistants take it, for the user to paste it."""
    return json.dumps({"mcpServers": {NAME: server_entry()}}, ensure_ascii=False, indent=2)


def _starts_this(entry: Mapping[str, Any]) -> bool:
    ours = server_entry()
    command, arguments, variables = (entry.get(name) for name in ("command", "args", "env"))
    home = variables.get(user_dirs.ENV_HOME) if isinstance(variables, dict) else None
    return (
        os.path.normcase(str(command)) == os.path.normcase(ours["command"])
        and arguments == ours["args"]
        and home == ours.get("env", {}).get(user_dirs.ENV_HOME)
    )


def _registered(scheme: str) -> bool:
    """Whether a program of this PC opens the addresses that start with *scheme*."""
    if sys.platform != "win32":
        return False
    import winreg

    try:
        with winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, scheme) as key:
            winreg.QueryValueEx(key, "URL Protocol")
    except OSError:
        return False
    return True


def _address(start: str, question: str) -> str | None:
    """*start* with the question at its end, or ``None`` when Windows would not open it."""
    whole = start + quote(question, safe="")
    if len(whole) > _LONGEST_ADDRESS or not _registered(start.partition(":")[0]):
        return None
    return whole


def _read(path: Path) -> tuple[bytes, str]:
    """The settings file as it is and as text. Both are empty when there is none yet."""
    try:
        raw = path.read_bytes()
        return raw, raw.decode("utf-8-sig")
    except FileNotFoundError:
        return b"", ""
    except (OSError, UnicodeError) as exc:
        raise ConnectError("settings", f"{path.name}: {exc}") from exc


def _read_json(path: Path) -> tuple[bytes, dict[str, Any]]:
    """The settings file as it is and what it says, when it is JSON."""
    raw, text = _read(path)
    try:
        settings = json.loads(text) if text.strip() else {}
    except ValueError as exc:
        raise ConnectError("settings", f"{path.name}: {exc}") from exc
    if not isinstance(settings, dict):
        raise _unexpected(path)
    return raw, settings


def _unexpected(path: Path) -> ConnectError:
    return ConnectError("settings", f"{path.name}: it is not what it should be")


def _save_json(path: Path, original: bytes, settings: Mapping[str, Any]) -> None:
    end = "\n" if original.endswith(b"\n") else ""
    _save(path, original, json.dumps(settings, ensure_ascii=False, indent=2) + end)


def _save(path: Path, original: bytes, text: str) -> None:
    """Put *text* in the settings file, with a copy of how it was beside it."""
    # A file kept elsewhere with a link to it stays there.
    path = path.resolve()
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        if original:
            put(path.with_name(f"{path.name}.before-{NAME}"), original)
        put(path, text.encode("utf-8"))
    except (OSError, UnicodeError) as exc:
        raise ConnectError("write", str(exc)) from exc


class Assistant(ABC):
    """One program of the user that can start the server."""

    key: ClassVar[str]
    #: Its own name, the same in every language.
    name: ClassVar[str]
    #: What the user still has to do in it once it is connected: ``"reopen"`` it, as it
    #: reads its settings only when it opens, ``"switch"`` the server on in it, or nothing.
    left: ClassVar[str] = "reopen"

    @abstractmethod
    def installed(self) -> bool:
        """Whether it is on this PC."""

    @abstractmethod
    def entry(self) -> Mapping[str, Any] | None:
        """What its settings say of the server, or ``None`` when they do not name it."""

    @abstractmethod
    def connect(self) -> None:
        """Put the server in its settings. Raises :class:`ConnectError`."""

    @abstractmethod
    def disconnect(self) -> None:
        """Take the server away from its settings. Raises :class:`ConnectError`."""

    def address(self, question: str) -> str | None:
        """What opens it with *question* typed, or ``None`` when that cannot be done."""
        return None

    def state(self) -> str:
        """``"here"``: it starts this program. ``"other"``: another copy. ``""``: neither."""
        try:
            entry = self.entry()
        except ConnectError:
            _LOG.warning("the settings of %s could not be read", self.name, exc_info=True)
            return ""
        if entry is None:
            return ""
        return "here" if _starts_this(entry) else "other"


class _InJson(Assistant):
    """One that keeps its servers in a JSON file, under ``mcpServers``."""

    _FILE: ClassVar[str]
    #: What its entries say besides the command.
    _MORE: ClassVar[Mapping[str, Any]] = {}

    @abstractmethod
    def _folder(self) -> Path | None:
        """Where it looks for that file, or ``None`` when it is not on this PC."""

    def _settings(self) -> Path | None:
        folder = self._folder()
        return None if folder is None else folder / self._FILE

    def _load(self, path: Path) -> tuple[bytes, dict[str, Any], dict[str, Any]]:
        """The file as it is, what it says, and the servers it names."""
        raw, settings = _read_json(path)
        servers = settings.get("mcpServers", {})
        if not isinstance(servers, dict):
            raise _unexpected(path)
        return raw, settings, servers

    def installed(self) -> bool:
        return self._folder() is not None

    def entry(self) -> Mapping[str, Any] | None:
        path = self._settings()
        found = self._load(path)[2].get(NAME) if path is not None else None
        # Switched off in its settings, it is not started.
        return found if isinstance(found, dict) and found.get("disabled") is not True else None

    def connect(self) -> None:
        path = self._settings()
        if path is None:
            raise ConnectError("settings", f"{self.name} is not installed")
        raw, settings, servers = self._load(path)
        entry = {**self._MORE, **server_entry()}
        _save_json(path, raw, {**settings, "mcpServers": {**servers, NAME: entry}})

    def disconnect(self) -> None:
        path = self._settings()
        if path is None:
            return
        raw, settings, servers = self._load(path)
        if NAME not in servers:
            return
        others = {name: server for name, server in servers.items() if name != NAME}
        # Empty if need be: LM Studio takes a file without the list for a broken one.
        _save_json(path, raw, {**settings, "mcpServers": others})


class ClaudeApp(_InJson):
    """The Claude app."""

    key = "claude"
    name = "Claude"
    _FILE = "claude_desktop_config.json"

    def _folder(self) -> Path | None:
        """The one that it reads.

        Its documentation names ``%APPDATA%\\Claude``, and its own button to
        edit the file opens that one. The app that Windows installs as a package
        reads another: in ``Claude-Data`` today, in the private folder of the
        package before.
        """
        if not _registered("claude"):
            return None  # A folder can be left by an app that is gone.
        folders: list[Path] = []
        local, roaming = os.environ.get("LOCALAPPDATA"), os.environ.get("APPDATA")
        if local:
            for package in sorted(Path(local, "Packages").glob("Claude_*")):
                folders.append(Path(local, "Claude-Data", package.name.lower()))
                folders.append(package / "LocalCache" / "Roaming" / "Claude")
        if roaming:
            folders.append(Path(roaming, "Claude"))
        return next((folder for folder in folders if folder.is_dir()), None)

    def address(self, question: str) -> str | None:
        return _address("claude://claude.ai/new?q=", question)


class Antigravity(_InJson):
    """Antigravity, with the Gemini models: its app, its editor and its command share the file."""

    key = "antigravity"
    name = "Antigravity"
    _FILE = "mcp_config.json"
    #: What it makes in the folder of Gemini, where the older Gemini CLI has its own settings.
    _OURS = ("config", "antigravity", "antigravity-cli", "antigravity-ide")

    def _folder(self) -> Path | None:
        gemini = Path.home() / ".gemini"
        found = any((gemini / name).is_dir() for name in self._OURS)
        return gemini / "config" if found else None


class Copilot(_InJson):
    """GitHub Copilot: in VS Code, in its app and in a terminal it reads the same file."""

    key = "copilot"
    name = "GitHub Copilot"
    left = ""
    _FILE = "mcp-config.json"
    _MORE: ClassVar[Mapping[str, Any]] = {"type": "stdio", "tools": ["*"]}

    def _folder(self) -> Path | None:
        chosen = os.environ.get("COPILOT_HOME")
        folder = Path(chosen) if chosen else Path.home() / ".copilot"
        return folder if folder.is_dir() else None

    def address(self, question: str) -> str | None:
        return _address("vscode://agents/new?prompt=", question)


class GrokBuild(_InJson):
    """Grok Build: Cursor until November 2026, whose folder and addresses it keeps."""

    key = "grok-build"
    name = "Grok Build"
    _FILE = "mcp.json"
    _MORE: ClassVar[Mapping[str, Any]] = {"type": "stdio"}

    def _folder(self) -> Path | None:
        # Others write in that folder too: it does not tell that the app is here.
        return Path.home() / ".cursor" if _registered("cursor") else None

    def address(self, question: str) -> str | None:
        return _address("cursor://anysphere.cursor-deeplink/prompt?text=", question)


def _of_lm_studio(*part: str) -> Path | None:
    """The folder of one of the two programs of LM Studio, when it is on this PC.

    They share a home: the one that a file names, else the older place, else the
    new one. Each writes in its own part of it where it is installed, and that is
    how they are told apart: the home alone does not say which one made it.
    """
    home = Path.home()
    homes = [home / ".cache" / "lm-studio", home / ".lmstudio"]
    with contextlib.suppress(OSError, UnicodeError):
        said = (home / ".lmstudio-home-pointer").read_text(encoding="utf-8").strip()
        if said:
            homes = [Path(said)]
    for each in homes:
        folder = each.joinpath(*part)
        with contextlib.suppress(ConnectError):
            _raw, where = _read_json(folder / ".internal" / "app-install-location.json")
            if isinstance(where.get("path"), str) and Path(where["path"]).is_file():
                return folder
    return None


class LMStudio(_InJson):
    """LM Studio, whose models run on this PC.

    It sees a change in the file at once. What it finds there stays switched off
    until the user turns it on in a chat.
    """

    key = "lm-studio"
    name = "LM Studio"
    left = "switch"
    _FILE = "mcp.json"

    def _folder(self) -> Path | None:
        return _of_lm_studio()


class Bionic(Assistant):
    """LM Studio Bionic, the newer of the two: what the page of LM Studio offers first.

    It does not read the file of LM Studio. It keeps a list of its own, and
    takes none of it when an entry lacks something, so all that it asks for is
    there even when it is empty. It sees a change in it at once.
    """

    key = "bionic"
    name = "LM Studio Bionic"
    left = ""
    #: It shows its model this and the name, and the tools only when they are asked for.
    _ABOUT = (
        "Live for Speed: the user's laps, stints and races, recorded and live. For any "
        "question about their driving, their car and its setup, or their race."
    )

    def _settings(self) -> Path | None:
        folder = _of_lm_studio("apps", "bionic")
        return None if folder is None else folder / ".internal" / "ng-mcp.json"

    def _load(self, path: Path) -> tuple[bytes, dict[str, Any], list[dict[str, Any]]]:
        raw, settings = _read_json(path)
        servers = settings.get("servers", [])
        if not isinstance(servers, list) or not all(isinstance(each, dict) for each in servers):
            raise _unexpected(path)
        return raw, settings, servers

    def installed(self) -> bool:
        return self._settings() is not None

    def entry(self) -> Mapping[str, Any] | None:
        path = self._settings()
        for each in self._load(path)[2] if path is not None else ():
            found = each.get("connection")
            # Switched off in its settings, it is not started.
            if each.get("name") == NAME and each.get("enabled") and isinstance(found, dict):
                return found
        return None

    def _change(self, path: Path, ours: list[dict[str, Any]]) -> None:
        raw, settings, servers = self._load(path)
        others = [each for each in servers if each.get("name") != NAME]
        if ours or len(others) < len(servers):
            _save_json(path, raw, {**settings, "servers": others + ours})

    def connect(self) -> None:
        path = self._settings()
        if path is None:
            raise ConnectError("settings", f"{self.name} is not installed")
        entry = {
            "id": str(uuid.uuid4()),
            "name": NAME,
            "description": self._ABOUT,
            "enabled": True,
            "connection": {"type": "stdio", "env": {}, **server_entry()},
        }
        self._change(path, [entry])

    def disconnect(self) -> None:
        path = self._settings()
        if path is not None:
            self._change(path, [])


class ClaudeCode(Assistant):
    """Claude Code, in a terminal or in an editor: its command ``mcp add``."""

    key = "claude-code"
    name = "Claude Code"
    left = ""
    #: Where each editor keeps its extensions, and how its addresses start.
    _EDITORS: ClassVar[dict[str, str]] = {
        ".vscode": "vscode",
        ".vscode-insiders": "vscode-insiders",
        ".cursor": "cursor",
        ".windsurf": "windsurf",
    }

    def _extensions(self, editor: str) -> list[Path]:
        """The programs that its extension brings to *editor*, the newest first."""

        def version(program: Path) -> tuple[int, ...]:
            numbers = re.search(r"claude-code-(\d+)\.(\d+)\.(\d+)", str(program))
            return tuple(map(int, numbers.groups())) if numbers else ()

        found = (Path.home() / editor / "extensions").glob(
            "anthropic.claude-code-*/resources/native-binary/claude.exe"
        )
        return sorted(found, key=version, reverse=True)

    def _program(self) -> Path | None:
        """Claude Code itself: the one installed, else the one an extension brings."""
        folders = [Path(name) for name in os.environ.get("PATH", "").split(os.pathsep) if name]
        candidates = [Path.home() / ".local" / "bin" / "claude.exe"]
        # Only whole paths: never whatever is in the folder the program was started from.
        candidates += [folder / "claude.exe" for folder in folders if folder.is_absolute()]
        for editor in self._EDITORS:
            candidates += self._extensions(editor)
        # Installed with npm, it is a script that Windows runs in its command
        # interpreter, which gives some characters a meaning of their own.
        entry = server_entry()
        told = [entry["command"], *entry["args"], *entry.get("env", {}).values()]
        if not re.search(r'[&|<>^%!"]', "".join(told)):
            candidates += [folder / "claude.cmd" for folder in folders if folder.is_absolute()]
        return next((path for path in candidates if path.is_file()), None)

    def installed(self) -> bool:
        return self._program() is not None

    def entry(self) -> Mapping[str, Any] | None:
        chosen = os.environ.get("CLAUDE_CONFIG_DIR")
        path = (Path(chosen) if chosen else Path.home()) / ".claude.json"
        servers = _read_json(path)[1].get("mcpServers")
        found = servers.get(NAME) if isinstance(servers, dict) else None
        return found if isinstance(found, dict) else None

    def _run(self, *arguments: str) -> tuple[int, str]:
        """Run its command with nothing on screen. Returns how it ended and what it said."""
        program = self._program()
        if program is None:
            raise ConnectError("command", "Claude Code is not installed")
        try:
            done = subprocess.run(
                [str(program), *arguments],
                stdin=subprocess.DEVNULL,
                capture_output=True,
                encoding="utf-8",
                errors="replace",
                timeout=_COMMAND_S,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                check=False,
            )
        except (OSError, subprocess.SubprocessError) as exc:
            raise ConnectError("command", str(exc)) from exc
        return done.returncode, (done.stderr or done.stdout).strip()

    def connect(self) -> None:
        # It refuses a name it already has.
        self.disconnect()
        entry = server_entry()
        # Its option for the variables takes all that follows up to the next option.
        variables = [f"{name}={value}" for name, value in entry.get("env", {}).items()]
        code, said = self._run(
            *("mcp", "add", "--scope", "user"),
            *(["--env", *variables] if variables else []),
            *("--transport", "stdio", NAME, "--", entry["command"], *entry["args"]),
        )
        if code != 0 or self.state() != "here":
            raise ConnectError("command", said or f"it ended with {code}")

    def disconnect(self) -> None:
        if self.entry() is None:
            return
        code, said = self._run("mcp", "remove", NAME, "--scope", "user")
        if code != 0:
            raise ConnectError("command", said or f"it ended with {code}")

    def address(self, question: str) -> str | None:
        for editor, scheme in self._EDITORS.items():
            if self._extensions(editor):
                found = _address(f"{scheme}://anthropic.claude-code/open?prompt=", question)
                if found is not None:
                    return found
        return _address("claude-cli://open?q=", question)


class ChatGPT(Assistant):
    """The ChatGPT app, and Codex in a terminal or in an editor: they share ``config.toml``."""

    key = "chatgpt"
    name = "ChatGPT"
    _TABLE = "mcp_servers"
    #: The tables of the server: its own and those inside it, such as its variables.
    _OURS = re.compile(rf"""\s*\[\s*{_TABLE}\s*\.\s*(["']?){NAME}\1\s*(\.[^\]]*)?\]\s*(#.*)?""")

    def _settings(self) -> Path | None:
        chosen = os.environ.get("CODEX_HOME")
        folder = Path(chosen) if chosen else Path.home() / ".codex"
        return folder / "config.toml" if folder.is_dir() else None

    def _load(self, path: Path) -> tuple[bytes, str, dict[str, Any]]:
        raw, text = _read(path)
        return raw, text, self._parsed(path, text)

    @staticmethod
    def _parsed(path: Path, text: str) -> dict[str, Any]:
        try:
            return tomllib.loads(text)
        except tomllib.TOMLDecodeError as exc:
            raise ConnectError("settings", f"{path.name}: {exc}") from exc

    def _server(self, settings: Mapping[str, Any]) -> dict[str, Any] | None:
        servers = settings.get(self._TABLE)
        found = servers.get(NAME) if isinstance(servers, dict) else None
        return found if isinstance(found, dict) else None

    def installed(self) -> bool:
        return self._settings() is not None

    def entry(self) -> Mapping[str, Any] | None:
        path = self._settings()
        found = self._server(self._load(path)[2]) if path is not None else None
        # Switched off in its settings, it is not started.
        return found if found is not None and found.get("enabled") is not False else None

    def _without(self, text: str) -> str:
        """*text* without the tables of the server."""
        kept: list[str] = []
        ours = False
        for line in text.splitlines(keepends=True):
            if line.lstrip().startswith("["):
                ours = self._OURS.fullmatch(line.rstrip("\r\n")) is not None
            if not ours:
                kept.append(line)
        while kept and not kept[-1].strip() and len(kept) > 1 and not kept[-2].strip():
            kept.pop()
        return "".join(kept)

    def _change(self, path: Path, *, add: bool) -> None:
        raw, text, before = self._load(path)
        end = "\r\n" if "\r\n" in text else "\n"
        after = self._without(text)
        expected = dict(before)
        others = {
            name: server for name, server in before.get(self._TABLE, {}).items() if name != NAME
        }
        if add:
            entry = {**server_entry(), "startup_timeout_sec": 30}
            others[NAME] = entry
            after = after.rstrip() + end * 2 if after.strip() else ""
            after += self._written(entry).replace("\n", end)
        elif not raw or self._server(before) is None:
            return
        else:
            after = after.rstrip() + end if after.strip() else ""
        if others or self._TABLE in self._parsed(path, after):
            expected[self._TABLE] = others
        else:
            expected.pop(self._TABLE, None)
        if self._parsed(path, after) != expected:
            raise ConnectError("settings", f"{path.name}: the servers are written in another way")
        bom = "\ufeff" if raw.startswith(b"\xef\xbb\xbf") else ""
        _save(path, raw, bom + after)

    def _written(self, entry: Mapping[str, Any]) -> str:
        """The tables of the server. What JSON writes of a text or a list is TOML as well."""
        variables = entry.get("env")
        lines = [f"[{self._TABLE}.{NAME}]"]
        lines += [
            f"{name} = {json.dumps(value, ensure_ascii=False)}"
            for name, value in entry.items()
            if name != "env"
        ]
        if variables:
            lines += ["", f"[{self._TABLE}.{NAME}.env]"]
            lines += [
                f"{name} = {json.dumps(value, ensure_ascii=False)}"
                for name, value in variables.items()
            ]
        return "\n".join(lines) + "\n"

    def connect(self) -> None:
        path = self._settings()
        if path is None:
            raise ConnectError("settings", f"{self.name} is not installed")
        self._change(path, add=True)

    def disconnect(self) -> None:
        path = self._settings()
        if path is not None:
            self._change(path, add=False)

    def address(self, question: str) -> str | None:
        return _address("codex://threads/new?prompt=", question)


#: In the order the window offers them: the most used first.
ASSISTANTS: dict[str, Assistant] = {
    assistant.key: assistant
    for assistant in (
        ChatGPT(),
        ClaudeApp(),
        ClaudeCode(),
        Antigravity(),
        Copilot(),
        GrokBuild(),
        Bionic(),
        LMStudio(),
    )
}


#: How each one introduces itself to a server, from the most particular name on.
_INTRODUCTIONS = (
    ("claude code", "claude-code"),
    ("claude", "claude"),
    ("local agent mode", "claude"),  # Cowork, in its app
    ("codex", "chatgpt"),
    ("chatgpt", "chatgpt"),
    ("antigravity", "antigravity"),
    ("cursor", "grok-build"),
    ("grok", "grok-build"),
    ("copilot", "copilot"),
    ("visual studio code", "copilot"),
    ("bionic", "bionic"),
    ("lmstudio", "lm-studio"),
    ("lm studio", "lm-studio"),
)


def who(client: str) -> str:
    """The key of the assistant that introduces itself as *client*, or ``""`` for others."""
    said = " ".join(re.findall("[a-z]+", client.lower()))
    return next((key for name, key in _INTRODUCTIONS if name in said), "")


def survey() -> dict[str, str]:
    """The assistants of this PC and how each one stands (:meth:`Assistant.state`)."""
    return {key: each.state() for key, each in ASSISTANTS.items() if each.installed()}


__all__ = [
    "ASSISTANTS",
    "Antigravity",
    "Assistant",
    "Bionic",
    "ChatGPT",
    "ClaudeApp",
    "ClaudeCode",
    "ConnectError",
    "Copilot",
    "GrokBuild",
    "LMStudio",
    "entry_to_copy",
    "server_command",
    "server_entry",
    "survey",
    "who",
]
