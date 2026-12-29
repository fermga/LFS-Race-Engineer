"""The conversation with the user's own assistant, message by message."""

from __future__ import annotations

import io
import json
import threading
import time

import pytest

from lfs_telemetry.app.assistant_protocol import Server, Tool, ToolError, problem, serve

_META = "io.modelcontextprotocol/"
_MODERN = {
    "_meta": {
        _META + "protocolVersion": "2026-07-28",
        _META + "clientCapabilities": {},
        _META + "clientInfo": {"name": "tester", "title": "The Tester", "version": "9"},
    }
}


def _echo(arguments):
    return json.dumps(arguments, sort_keys=True)


def _refuse(_arguments):
    raise ToolError("Record a lap first.")


def _break(_arguments):
    raise RuntimeError(r"C:\Users\somebody\secret.csv")


TOOLS = (
    Tool(
        "echo",
        "Echo",
        "Repeat the arguments.",
        _echo,
        {
            "lap": {"type": "string"},
            "points": {"type": "integer", "minimum": 2, "maximum": 5},
            "laps": {"type": "array", "items": {"type": "string"}, "maxItems": 2},
            "kind": {"type": "string", "enum": ["a", "b"]},
        },
    ),
    Tool("refuse", "Refuse", "Explain why not.", _refuse),
    Tool("break", "Break", "Fail.", _break),
    Tool("show", "Show", "Move something.", _echo, {"lap": {"type": "string"}}, ("lap",), False),
)


class Talk:
    """A client: it sends messages and keeps the answers by id."""

    def __init__(self, tools=TOOLS, **more):
        self.answers = []
        self._came = threading.Condition()
        self.server = Server(
            tools, self._hear, name="lfs", title="LFS", version="1.2", instructions="Units.", **more
        )

    def _hear(self, line):
        assert line.endswith(b"\n") and line.count(b"\n") == 1 and line.isascii()
        with self._came:
            self.answers.append(json.loads(line))
            self._came.notify_all()

    def say(self, method, params=None, ident=None):
        message = {"jsonrpc": "2.0", "method": method}
        if ident is not None:
            message["id"] = ident
        if params is not None:
            message["params"] = params
        self.server.receive(json.dumps(message).encode() + b"\n")

    def ask(self, method, params=None, ident=1, timeout=10.0):
        before = len(self.answers)
        self.say(method, params, ident)
        with self._came:
            assert self._came.wait_for(lambda: len(self.answers) > before, timeout)
        answer = self.answers[-1]
        assert answer["jsonrpc"] == "2.0" and answer["id"] == ident
        return answer

    def open(self, version="2025-11-25"):
        params = {
            "protocolVersion": version,
            "capabilities": {},
            "clientInfo": {"name": "old", "version": "3"},
        }
        return self.ask("initialize", params)["result"]


@pytest.mark.parametrize(
    ("asked", "given"),
    [
        ("2025-11-25", "2025-11-25"),
        ("2024-11-05", "2024-11-05"),
        ("2023-01-01", "2025-11-25"),
        ("2026-07-28", "2025-11-25"),  # That revision does not open with initialize.
    ],
)
def test_older_clients_agree_on_a_version_first(asked, given):
    talk = Talk()
    found = talk.open(asked)
    assert found == {
        "protocolVersion": given,
        "capabilities": {"tools": {}},
        "serverInfo": {"name": "lfs", "title": "LFS", "version": "1.2"},
        "instructions": "Units.",
    }
    assert talk.server.client == ("old", "3")
    talk.say("notifications/initialized")
    assert len(talk.answers) == 1
    assert talk.ask("ping")["result"] == {}
    listed = talk.ask("tools/list")["result"]
    assert [tool["name"] for tool in listed["tools"]] == ["echo", "refuse", "break", "show"]
    assert set(listed) == {"tools"}


def test_newer_clients_say_their_version_in_every_request():
    talk = Talk()
    found = talk.ask("server/discover", _MODERN)["result"]
    assert found["resultType"] == "complete"
    assert (
        found["supportedVersions"][0] == "2026-07-28" and "2025-06-18" in found["supportedVersions"]
    )
    assert found["capabilities"] == {"tools": {}} and found["instructions"] == "Units."
    assert found["ttlMs"] > 0 and found["cacheScope"] == "public"
    assert found["_meta"][_META + "serverInfo"]["version"] == "1.2"
    assert talk.server.client == ("The Tester", "9")
    listed = talk.ask("tools/list", _MODERN)["result"]
    assert len(listed["tools"]) == 4 and listed["ttlMs"] > 0 and listed["resultType"] == "complete"
    done = talk.ask("tools/call", {**_MODERN, "name": "echo", "arguments": {"lap": "x"}})["result"]
    assert done["resultType"] == "complete" and "ttlMs" not in done
    assert done["content"] == [{"type": "text", "text": '{"lap": "x"}'}]
    # Removed from that revision.
    assert talk.ask("ping", _MODERN)["error"]["code"] == -32601


def test_a_request_without_a_version_or_an_opening_is_refused():
    talk = Talk()
    assert talk.ask("tools/list")["error"]["code"] == -32602
    other = {"_meta": {**_MODERN["_meta"], _META + "protocolVersion": "2030-01-01"}}
    refused = talk.ask("tools/list", other)["error"]
    assert refused["code"] == -32022 and refused["data"]["requested"] == "2030-01-01"
    assert "2026-07-28" in refused["data"]["supported"]
    bare = {"_meta": {_META + "protocolVersion": "2026-07-28"}}
    assert talk.ask("tools/list", bare)["error"]["code"] == -32602
    assert talk.ask("initialize", {})["error"]["code"] == -32602


def test_the_tools_say_what_they_take_and_what_they_change():
    talk = Talk()
    talk.open()
    echo, _, _, show = talk.ask("tools/list")["result"]["tools"]
    assert echo["inputSchema"]["additionalProperties"] is False
    assert echo["inputSchema"]["properties"]["points"]["maximum"] == 5
    assert "required" not in echo["inputSchema"] and show["inputSchema"]["required"] == ["lap"]
    assert echo["annotations"] == {"readOnlyHint": True, "openWorldHint": False}
    assert show["annotations"]["readOnlyHint"] is False
    assert show["annotations"]["destructiveHint"] is False


@pytest.mark.parametrize(
    ("arguments", "words"),
    [
        ({"lap": 3}, "lap must be of type string"),
        ({"points": 1}, "at least 2"),
        ({"points": 9}, "at most 5"),
        ({"points": 2.5}, "whole number"),
        ({"points": True}, "of type integer"),
        ({"laps": ["a", "b", "c"]}, "at most 2"),
        ({"laps": ["a", 1]}, "laps[1] must be of type string"),
        ({"kind": "c"}, "one of: a, b"),
        ({"lab": "x"}, "Unknown argument 'lab'"),
        ([1], "of type object"),
    ],
)
def test_wrong_arguments_come_back_as_an_answer_the_assistant_can_use(arguments, words):
    talk = Talk()
    talk.open()
    result = talk.ask("tools/call", {"name": "echo", "arguments": arguments})["result"]
    assert result["isError"] is True and words in result["content"][0]["text"]


def test_arguments_left_out_may_be_null_and_missing_ones_are_named():
    talk = Talk()
    talk.open()
    result = talk.ask("tools/call", {"name": "echo", "arguments": {"lap": "x", "points": None}})
    assert result["result"]["content"][0]["text"] == '{"lap": "x"}'
    result = talk.ask("tools/call", {"name": "show", "arguments": {"lap": None}})["result"]
    assert result["isError"] and "lap is required" in result["content"][0]["text"]
    assert talk.ask("tools/call", {"name": "echo"})["result"]["content"][0]["text"] == "{}"
    assert problem({"type": "number"}, float("nan")) and problem({"type": "integer"}, float("inf"))


def test_a_tool_that_fails_says_so_without_naming_files():
    talk = Talk()
    talk.open()
    result = talk.ask("tools/call", {"name": "refuse"})["result"]
    assert result == {
        "content": [{"type": "text", "text": "Record a lap first."}],
        "isError": True,
    }
    result = talk.ask("tools/call", {"name": "break"})["result"]
    text = result["content"][0]["text"]
    assert result["isError"] and "RuntimeError" in text and "somebody" not in text
    assert talk.ask("tools/call", {"name": "nothing"})["error"]["code"] == -32602
    assert talk.ask("tools/call", {"name": "echo"})["result"]["content"]


def test_what_is_not_a_request_is_refused_or_ignored():
    talk = Talk()
    talk.open()
    talk.answers.clear()
    for line, code in (
        (b"{nonsense", -32700),
        (b"\xff\xfe", -32700),
        (b'"text"', -32600),
        (b"[]", -32600),
        (b'{"id":1,"method":"ping"}', -32600),
        (b'{"jsonrpc":"2.0","id":null,"method":"ping"}', -32600),
        (b'{"jsonrpc":"2.0","id":1.5,"method":"ping"}', -32600),
    ):
        talk.server.receive(line)
        answer = talk.answers.pop()
        assert answer["error"]["code"] == code and answer["id"] is None, line
        assert not talk.answers
    for line in (
        b"\n",
        b'{"jsonrpc":"2.0","method":"notifications/anything","params":[]}',
        b'{"jsonrpc":"2.0","method":"notifications/cancelled","params":{"requestId":[1]}}',
        b'{"jsonrpc":"2.0","method":"notifications/cancelled","params":{"requestId":7}}',
        b'{"jsonrpc":"2.0","id":3,"result":{}}',
    ):
        talk.server.receive(line)
        assert not talk.answers, line
    assert talk.ask("resources/list")["error"]["code"] == -32601
    assert talk.ask("ping", ["x"])["error"]["code"] == -32602
    # Several messages in one line, as the revision of March 2025 allows.
    talk.answers.clear()
    ping = {"jsonrpc": "2.0", "method": "ping"}
    talk.server.receive(json.dumps([{**ping, "id": "a"}, {**ping, "id": "b"}]).encode())
    assert [answer["id"] for answer in talk.answers] == ["a", "b"]


def test_a_long_call_neither_blocks_the_rest_nor_answers_once_cancelled():
    held, release = threading.Event(), threading.Event()

    def slow(_arguments):
        held.set()
        assert release.wait(10)
        return "late"

    talk = Talk((Tool("slow", "Slow", "", slow), *TOOLS))
    talk.open()
    talk.say("tools/call", {"name": "slow"}, "s")
    assert held.wait(10)
    assert talk.ask("ping", ident=2)["result"] == {}
    assert talk.ask("tools/call", {"name": "echo"}, ident=3)["result"]["content"]
    assert talk.ask("tools/call", {"name": "slow"}, ident="s")["error"]["code"] == -32600
    talk.say("notifications/cancelled", {"requestId": "s"})
    release.set()
    talk.server.finish()
    assert "late" not in json.dumps(talk.answers)


def test_who_comes_and_every_tool_are_announced_and_a_failure_there_changes_nothing():
    heard = []

    def on_call(name):
        heard.append(name)
        raise OSError("disk full")

    talk = Talk(on_call=on_call)
    talk.open()
    assert talk.ask("tools/call", {"name": "echo"})["result"]["content"][0]["text"] == "{}"
    talk.ask("tools/call", {"name": "echo", "arguments": {"lap": 1}})  # Never runs.
    assert heard == ["", "echo"]


def test_text_is_always_whole_characters():
    half = Tool("half", "Half", "", lambda _a: "ñ \udce9 🏁")
    talk = Talk((half,))
    talk.open()
    assert talk.ask("tools/call", {"name": "half"})["result"]["content"][0]["text"] == "ñ ? 🏁"


def test_the_conversation_ends_when_the_client_closes_the_pipe():
    out = io.BytesIO()
    server = Server(
        (Tool("slow", "Slow", "", lambda _a: time.sleep(0.2) or "done"),),
        out.write,
        name="n",
        title="t",
        version="v",
    )
    call = {
        "jsonrpc": "2.0",
        "id": 4,
        "method": "tools/call",
        "params": {**_MODERN, "name": "slow"},
    }
    serve(io.BytesIO(json.dumps(call).encode() + b"\n"), server)
    answer = json.loads(out.getvalue())
    assert answer["id"] == 4 and answer["result"]["content"][0]["text"] == "done"
    assert "instructions" not in answer["result"]


def test_a_client_that_left_is_not_written_to_again():
    tries = []

    def gone(_line):
        tries.append(1)
        raise BrokenPipeError

    server = Server(TOOLS, gone, name="n", title="t", version="v")
    ping = b'{"jsonrpc":"2.0","id":1,"method":"ping"}\n'
    server.receive(ping)
    server.receive(ping)
    assert len(tries) == 1
