"""The server as an assistant starts it: a process of its own, spoken to by its pipes."""

from __future__ import annotations

import json
import os
import queue
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

import pytest

from lfs_telemetry.app import assistant_link as link
from lfs_telemetry.app.assistant_server import STOP_EVENT, make_server
from lfs_telemetry.app.assistant_tools import Reader, tools
from lfs_telemetry.build_info import get_build_info

REPO = Path(__file__).resolve().parents[1]
LAP = "synthetic_BL1_FBM_lap01"

#: Modules that nothing asked of the server needs. Qt alone takes longer to
#: load than some assistants wait for a server.
HEAVY = ("PySide6", "pyqtgraph", "pandas", "numpy", "lfs_telemetry.telemetry.lap")


class Assistant:
    """A client that starts the server the way the real ones do."""

    def __init__(self, *command: str) -> None:
        command = command or ("-m", "lfs_telemetry.studio", "--mcp")
        self.process = subprocess.Popen(
            [sys.executable, *command],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            cwd=REPO,
            env={**os.environ, "PYTHONPATH": str(REPO / "src")},
        )
        self.lines: queue.Queue[bytes] = queue.Queue()
        self._ident = 0
        threading.Thread(target=self._hear, daemon=True).start()

    def _hear(self) -> None:
        assert self.process.stdout is not None
        for line in self.process.stdout:
            self.lines.put(line)

    def ask(self, method: str, **params) -> dict:
        assert self.process.stdin is not None
        self._ident += 1
        message = {"jsonrpc": "2.0", "id": self._ident, "method": method, "params": params}
        self.process.stdin.write(json.dumps(message).encode() + b"\n")
        self.process.stdin.flush()
        # A slow computer with the whole suite on it, never the usual second.
        answer = json.loads(self.lines.get(timeout=30))
        assert answer["id"] == self._ident, answer
        return answer["result"]

    def open(self) -> dict:
        info = {"name": "test-client", "title": "Test client", "version": "1.2"}
        return self.ask(
            "initialize", protocolVersion="2025-06-18", capabilities={}, clientInfo=info
        )

    def leave(self) -> tuple[int, bytes]:
        assert self.process.stdin is not None and self.process.stderr is not None
        self.process.stdin.close()
        code = self.process.wait(30)
        return code, self.process.stderr.read()


@pytest.fixture
def assistant():
    started: list[Assistant] = []

    def start(*command: str) -> Assistant:
        started.append(Assistant(*command))
        return started[-1]

    yield start
    for one in started:
        if one.process.poll() is None:
            one.process.kill()
        one.process.wait(10)
        for pipe in (one.process.stdin, one.process.stdout, one.process.stderr):
            if pipe is not None:
                pipe.close()


def test_an_assistant_starts_it_asks_and_leaves(assistant, tmp_path):
    shutil.copy2(REPO / "assets" / f"{LAP}.csv", tmp_path)
    link.write(link.STATE, {"allowed": True, "workspace": str(tmp_path), "language": "en"})
    client = assistant()
    opened = client.open()
    assert opened["serverInfo"] == {
        "name": link.NAME,
        "title": "LFS Race Engineer",
        "version": get_build_info().version,
    }
    assert "LFS Race Engineer" in opened["instructions"]
    # Studio knows that it is there before it asks for anything.
    seen = link.read(link.SEEN)
    assert (seen["client"], seen["version"]) == ("Test client", "1.2") and "tool" not in seen
    listed = [tool["name"] for tool in client.ask("tools/list")["tools"]]
    assert listed == [tool.name for tool in tools(Reader())]
    result = client.ask("tools/call", name="lap_report", arguments={})
    assert "isError" not in result
    assert json.loads(result["content"][0]["text"])["lap"] == LAP
    # Studio shows who asked, and for what.
    seen = link.read(link.SEEN)
    assert (seen["client"], seen["version"], seen["tool"]) == ("Test client", "1.2", "lap_report")
    assert abs(time.time() - seen["at"]) < 120
    # The next conversation says who it is and does not hide the last question.
    assistant().open()
    assert link.read(link.SEEN)["tool"] == "lap_report"
    # It ends with the client, and there was nothing to complain about.
    assert client.leave() == (0, b"")


def test_the_first_questions_can_arrive_together(assistant, tmp_path):
    """As those of Claude Code do, with the analysis still to load."""
    shutil.copy2(REPO / "assets" / f"{LAP}.csv", tmp_path)
    link.write(link.STATE, {"allowed": True, "workspace": str(tmp_path)})
    client = assistant()
    client.open()
    names = ("studio_context", "lap_report", "stint_report", "list_laps")
    assert client.process.stdin is not None
    for ident, name in enumerate(names, start=100):
        call = {
            "jsonrpc": "2.0",
            "id": ident,
            "method": "tools/call",
            "params": {"name": name, "arguments": {}},
        }
        client.process.stdin.write(json.dumps(call).encode() + b"\n")
    client.process.stdin.flush()
    answers = [json.loads(client.lines.get(timeout=30)) for _ in names]
    assert {answer["id"] for answer in answers} == {100, 101, 102, 103}
    assert [a["result"]["content"][0]["text"] for a in answers if "isError" in a["result"]] == []


def test_one_that_was_not_let_in_leaves_a_note(assistant):
    """It has the plugin, or an entry that the user wrote: Studio knows nothing of it."""
    asked = link.folder() / link.ASKS
    link.folder().mkdir(parents=True)
    assistant().open()
    note = link.read(link.ASKS)
    assert (note["client"], note["version"]) == ("Test client", "1.2")
    assert abs(time.time() - note["met"]) < 120
    asked.unlink()
    # The user said no. It does not insist, but they can ask it something.
    link.write(link.STATE, {"allowed": False})
    client = assistant()
    client.open()
    assert not asked.exists()
    refused = client.ask("tools/call", name="list_laps", arguments={})
    assert refused["isError"] is True
    assert "round button" in refused["content"][0]["text"]
    assert link.read(link.ASKS)["client"] == "Test client"
    asked.unlink()
    link.write(link.STATE, {"allowed": True})
    assistant().open()
    assert not asked.exists()


def test_it_answers_before_loading_anything_heavy(assistant):
    """A client gives up on a server that takes long to say hello."""
    code = (
        "import sys, threading\n"
        "from lfs_telemetry.studio.__main__ import main\n"
        "code = main(['--mcp'])\n"
        f"print(*[name for name in {HEAVY!r} if name in sys.modules], file=sys.stderr)\n"
        "sys.exit(code)\n"
    )
    client = assistant("-c", code)
    client.open()
    client.ask("tools/list")
    # Refused, without looking for laps: nobody gave leave. Nothing is written either.
    assert client.ask("tools/call", name="list_laps", arguments={})["isError"] is True
    assert not link.folder().exists()
    code, complained = client.leave()
    assert (code, complained.strip()) == (0, b"")


def test_what_a_library_prints_stays_out_of_the_conversation(assistant):
    code = (
        "import os, warnings\n"
        "from lfs_telemetry.app import assistant_server, assistant_tools\n"
        "def noisy(reader, which, args):\n"
        "    warnings.warn('worth knowing by who wrote it')\n"
        "    print('noise of a library', flush=True)\n"
        "    os.write(1, b'noise of its C code')\n"
        "    return '{}'\n"
        "assistant_tools.Reader.ask = noisy\n"
        "assistant_server.main()\n"
    )
    client = assistant("-c", code)
    client.open()
    client.ask("tools/call", name="list_laps", arguments={})
    assert client.lines.empty()
    _code, complained = client.leave()
    assert b"noise of a library" in complained and b"noise of its C code" in complained
    assert b"worth knowing" not in complained


@pytest.mark.skipif(sys.platform != "win32", reason="the installer is for Windows")
def test_the_installer_can_ask_every_server_to_leave(assistant, tmp_path):
    import ctypes

    # By a name of their own: the real one would also close the server of the assistant that
    # whoever runs the tests has connected.
    name = f"{STOP_EVENT}_{tmp_path.name}_{os.getpid()}"
    code = (
        "from lfs_telemetry.app import assistant_server\n"
        f"assistant_server.STOP_EVENT = {name!r}\n"
        "assistant_server.main()\n"
    )
    clients = [assistant("-c", code), assistant("-c", code)]
    for client in clients:
        client.open()
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.OpenEventW.restype = ctypes.c_void_p
    kernel.SetEvent.argtypes = kernel.CloseHandle.argtypes = [ctypes.c_void_p]
    event = kernel.OpenEventW(0x0002, False, name)  # EVENT_MODIFY_STATE
    assert event
    try:
        assert kernel.SetEvent(event)
        assert [client.process.wait(20) for client in clients] == [0, 0]
    finally:
        kernel.CloseHandle(event)


def test_a_note_that_cannot_be_written_does_not_stop_the_answers(monkeypatch, tmp_path):
    """The state is on a full disk, or in a folder that somebody took away."""
    import io

    link.write(link.STATE, {"allowed": True, "workspace": str(tmp_path)})
    monkeypatch.setattr(link, "write", lambda *_args: False)
    sink = io.BytesIO()
    server = make_server(sink)
    opening = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "initialize",
        "params": {"protocolVersion": "2025-06-18"},
    }
    call = {
        "jsonrpc": "2.0",
        "id": 2,
        "method": "tools/call",
        "params": {"name": "list_laps"},
    }
    for message in (opening, call):
        server.receive(json.dumps(message).encode())
    server.finish()
    answer = json.loads(sink.getvalue().splitlines()[1])
    assert json.loads(answer["result"]["content"][0]["text"])["found"] == 0
