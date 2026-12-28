"""Answer an assistant over standard input and output (Model Context Protocol).

The user's own assistant starts this application as a child process and
asks it questions: one JSON-RPC message per line on standard input, one
answer per line on standard output. This module is that conversation and
nothing else. It knows no telemetry: the tools it offers are handed to it.

Two generations of the protocol are in use and a server may meet both:

* up to 2025-11-25 a client opens with ``initialize``, and the version
  agreed there holds for the whole conversation;
* since 2026-07-28 there is no opening. Every request states its version
  in ``_meta``, and ``server/discover`` says what the server supports.

The server only answers. It sends no request, notification or progress
report of its own, so an assistant hears from it when it asks and never
otherwise.
"""

from __future__ import annotations

import contextlib
import json
import logging
import math
import queue
import threading
import time
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, field
from typing import IO, Any

_LOG = logging.getLogger(__name__)

#: The revision without an opening, and those that begin with ``initialize``.
MODERN = "2026-07-28"
LEGACY = ("2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05")
SUPPORTED = (MODERN, *LEGACY)

PARSE_ERROR = -32700
INVALID_REQUEST = -32600
METHOD_NOT_FOUND = -32601
INVALID_PARAMS = -32602
INTERNAL_ERROR = -32603
UNSUPPORTED_VERSION = -32022

_META = "io.modelcontextprotocol/"
#: The list of tools never changes while the server runs.
_LIST_TTL_MS = 3_600_000
#: Calls that run at the same time. Pings and lists never wait for them.
_WORKERS = 2

_KINDS: dict[str, tuple[type, ...]] = {
    "object": (dict,),
    "array": (list,),
    "string": (str,),
    "number": (int, float),
    "integer": (int, float),
    "boolean": (bool,),
}


class ToolError(Exception):
    """A tool cannot answer, in words that help the assistant ask again or explain it."""


class _RpcError(Exception):
    """The request itself is wrong: an error of the protocol, not of a tool."""

    def __init__(self, code: int, message: str, data: Any = None) -> None:
        super().__init__(message)
        self.code = code
        self.data = data


@dataclass(frozen=True, slots=True)
class Tool:
    """One thing an assistant can ask for. ``run`` takes the checked arguments."""

    name: str
    title: str
    description: str
    run: Callable[[dict[str, Any]], str]
    #: JSON Schema of each argument (the keywords :func:`problem` knows).
    arguments: Mapping[str, Mapping[str, Any]] = field(default_factory=dict)
    required: tuple[str, ...] = ()
    #: False for a tool that changes what the user has on screen.
    read_only: bool = True

    def schema(self) -> dict[str, Any]:
        schema: dict[str, Any] = {
            "type": "object",
            "properties": {name: dict(rule) for name, rule in self.arguments.items()},
            "additionalProperties": False,
        }
        if self.required:
            schema["required"] = list(self.required)
        return schema

    def listing(self) -> dict[str, Any]:
        """The tool as ``tools/list`` shows it."""
        hints: dict[str, Any] = {"readOnlyHint": self.read_only, "openWorldHint": False}
        if not self.read_only:
            hints |= {"destructiveHint": False, "idempotentHint": True}
        return {
            "name": self.name,
            "title": self.title,
            "description": self.description,
            "inputSchema": self.schema(),
            "annotations": hints,
        }


def problem(rule: Mapping[str, Any], value: Any, name: str = "arguments") -> str:
    """What is wrong with ``value`` according to ``rule``, or ``""``.

    The few keywords of JSON Schema that the published schemas use.
    """
    kind = str(rule.get("type", ""))
    accepted = _KINDS.get(kind)
    # True is an int in Python and never a number here.
    if accepted and (
        not isinstance(value, accepted) or (isinstance(value, bool) and kind != "boolean")
    ):
        return f"{name} must be of type {kind}."
    if kind in ("number", "integer") and not math.isfinite(value):
        return f"{name} must be a finite number."
    if kind == "integer" and value != int(value):
        return f"{name} must be a whole number."
    if "enum" in rule and value not in rule["enum"]:
        return f"{name} must be one of: {', '.join(map(str, rule['enum']))}."
    if kind in ("number", "integer"):
        low, high = rule.get("minimum"), rule.get("maximum")
        if low is not None and value < low:
            return f"{name} must be at least {low}."
        if high is not None and value > high:
            return f"{name} must be at most {high}."
    elif kind == "array":
        low, high = rule.get("minItems"), rule.get("maxItems")
        if low is not None and len(value) < low:
            return f"{name} needs at least {low}."
        if high is not None and len(value) > high:
            return f"{name} takes at most {high}."
        for index, item in enumerate(value):
            if wrong := problem(rule.get("items", {}), item, f"{name}[{index}]"):
                return wrong
    elif kind == "object":
        known = rule.get("properties", {})
        for key in value:
            if key not in known:
                return f"Unknown argument {key!r}. Known: {', '.join(known) or 'none'}."
        for key in rule.get("required", ()):
            if value.get(key) is None:
                return f"{key} is required."
        for key, item in value.items():
            if wrong := problem(known[key], item, key):
                return wrong
    return ""


class _Call:
    """One ``tools/call`` in progress."""

    __slots__ = ("arguments", "cancelled", "id", "modern", "tool")

    def __init__(self, ident: str | int, tool: Tool, arguments: dict[str, Any], modern: bool):
        self.id = ident
        self.tool = tool
        self.arguments = arguments
        self.modern = modern
        self.cancelled = False


class Server:
    """The conversation with one client. Feed it lines, it sends back answers.

    ``send`` receives each answer as one line of bytes. It is never called
    from two threads at once. ``on_call`` hears the name of every tool
    asked for, just before it runs, and ``""`` when the client says who it is.
    """

    def __init__(
        self,
        tools: Iterable[Tool],
        send: Callable[[bytes], None],
        *,
        name: str,
        title: str,
        version: str,
        instructions: str = "",
        on_call: Callable[[str], None] | None = None,
    ) -> None:
        self._tools = {tool.name: tool for tool in tools}
        self._send = send
        self._info = {"name": name, "title": title, "version": version}
        self._instructions = instructions
        self._on_call = on_call
        self._write_lock = threading.Lock()
        self._lock = threading.Lock()
        self._calls: dict[str | int, _Call] = {}
        self._queue: queue.SimpleQueue[_Call | None] = queue.SimpleQueue()
        self._workers: list[threading.Thread] = []
        self._agreed = ""
        self._gone = False
        #: Who is asking, as the client introduces itself: name and version.
        self.client = ("", "")

    # ----- Coming in ------------------------------------------------

    def receive(self, line: bytes) -> None:
        """Take one line of the conversation and answer what can be answered now."""
        if not line.strip():
            return
        try:
            message = json.loads(line.decode("utf-8"))
        except (ValueError, RecursionError):
            self._fail(None, _RpcError(PARSE_ERROR, "Parse error"))
            return
        # Revision 2025-03-26 allows several messages in one line.
        if isinstance(message, list) and message:
            for part in message:
                self._take(part)
        else:
            self._take(message)

    def _take(self, message: Any) -> None:
        ident: str | int | None = None
        try:
            if not isinstance(message, dict) or message.get("jsonrpc") != "2.0":
                raise _RpcError(INVALID_REQUEST, "Not a JSON-RPC 2.0 message")
            method, params = message.get("method"), message.get("params")
            if method is None and ("result" in message or "error" in message):
                return  # An answer to a question this server never asks.
            if "id" not in message and isinstance(method, str):
                self._notice(method, params)
                return
            given = message.get("id")
            if type(given) in (str, int):
                ident = given
            if ident is None or not isinstance(method, str):
                raise _RpcError(INVALID_REQUEST, "Invalid request")
            if params is None:
                params = {}
            if not isinstance(params, dict):
                raise _RpcError(INVALID_PARAMS, "params must be an object")
            self._answer(ident, method, params)
        except _RpcError as error:
            self._fail(ident, error)
        except Exception:
            _LOG.exception("could not answer a request")
            self._fail(ident, _RpcError(INTERNAL_ERROR, "Internal error"))

    def _notice(self, method: str, params: Any) -> None:
        """Take a notification. Nobody waits for an answer, not even to a wrong one."""
        if method != "notifications/cancelled" or not isinstance(params, dict):
            return
        ident = params.get("requestId")
        if isinstance(ident, (str, int)):
            with self._lock:
                call = self._calls.get(ident)
                if call is not None:
                    call.cancelled = True

    def _answer(self, ident: str | int, method: str, params: dict[str, Any]) -> None:
        if method == "initialize":
            self._result(ident, self._initialize(params), modern=False)
            return
        modern = self._is_modern(params)
        if method == "tools/call":
            self._start(ident, params, modern)
        elif method == "tools/list":
            tools: dict[str, Any] = {"tools": [tool.listing() for tool in self._tools.values()]}
            self._result(ident, tools, modern=modern, cached=True)
        elif method == "server/discover" and modern:
            found: dict[str, Any] = {
                "supportedVersions": list(SUPPORTED),
                "capabilities": {"tools": {}},
            }
            if self._instructions:
                found["instructions"] = self._instructions
            self._result(ident, found, modern=True, cached=True)
        elif method == "ping" and not modern:
            self._result(ident, {}, modern=False)
        else:
            raise _RpcError(METHOD_NOT_FOUND, f"Method not found: {method}")

    def _is_modern(self, params: Mapping[str, Any]) -> bool:
        """Which generation a request belongs to. Refuse one that does not say it."""
        meta = params.get("_meta")
        version = meta.get(_META + "protocolVersion") if isinstance(meta, dict) else None
        if version is None:
            if self._agreed:
                return False
            raise _RpcError(
                INVALID_PARAMS,
                f"Send initialize first, or {_META}protocolVersion in _meta of every request",
            )
        if version != MODERN:
            raise _RpcError(
                UNSUPPORTED_VERSION,
                "Unsupported protocol version",
                {"supported": list(SUPPORTED), "requested": str(version)},
            )
        assert isinstance(meta, dict)
        if not isinstance(meta.get(_META + "clientCapabilities"), dict):
            raise _RpcError(INVALID_PARAMS, f"{_META}clientCapabilities is required in _meta")
        self._meet(meta.get(_META + "clientInfo"))
        return True

    def _initialize(self, params: Mapping[str, Any]) -> dict[str, Any]:
        wanted = params.get("protocolVersion")
        if not isinstance(wanted, str):
            raise _RpcError(INVALID_PARAMS, "protocolVersion is required")
        self._agreed = wanted if wanted in LEGACY else LEGACY[0]
        self._meet(params.get("clientInfo"))
        found: dict[str, Any] = {
            "protocolVersion": self._agreed,
            "capabilities": {"tools": {}},
            "serverInfo": self._info,
        }
        if self._instructions:
            found["instructions"] = self._instructions
        return found

    def _meet(self, info: Any) -> None:
        if isinstance(info, dict):
            name = info.get("title") or info.get("name") or ""
            client = str(name)[:80], str(info.get("version") or "")[:40]
            if client != self.client:
                self.client = client
                self._announce("")

    def _announce(self, name: str) -> None:
        if self._on_call is not None:
            with contextlib.suppress(OSError):
                self._on_call(name)

    # ----- Tools ----------------------------------------------------

    def _start(self, ident: str | int, params: Mapping[str, Any], modern: bool) -> None:
        tool = self._tools.get(str(params.get("name")))
        if tool is None:
            raise _RpcError(INVALID_PARAMS, f"Unknown tool: {params.get('name')}")
        given = params.get("arguments")
        # Some clients send null for every argument left out.
        given = {} if given is None else given
        if isinstance(given, dict):
            given = {key: value for key, value in given.items() if value is not None}
        if wrong := problem(tool.schema(), given):
            self._tell(ident, wrong, modern, failed=True)
            return
        call = _Call(ident, tool, given, modern)
        with self._lock:
            if ident in self._calls:
                raise _RpcError(INVALID_REQUEST, "This id is already in use")
            self._calls[ident] = call
            if not self._workers:
                for number in range(_WORKERS):
                    worker = threading.Thread(
                        target=self._work, name=f"assistant-{number}", daemon=True
                    )
                    self._workers.append(worker)
                    worker.start()
        self._queue.put(call)

    def _work(self) -> None:
        while (call := self._queue.get()) is not None:
            if not call.cancelled:
                self._run(call)
            with self._lock:
                self._calls.pop(call.id, None)

    def _run(self, call: _Call) -> None:
        failed = False
        self._announce(call.tool.name)
        try:
            text = call.tool.run(call.arguments)
        except ToolError as error:
            text, failed = str(error), True
        except Exception as error:
            _LOG.exception("%s failed", call.tool.name)
            # The kind of error only: its text may hold a path of this computer.
            text, failed = f"Could not work this out ({type(error).__name__}).", True
        if not call.cancelled:
            self._tell(call.id, text, call.modern, failed=failed)

    def _tell(self, ident: str | int, text: str, modern: bool, *, failed: bool) -> None:
        # A name typed by a player may hold half a character.
        clean = text.encode("utf-8", "replace").decode("utf-8")
        result: dict[str, Any] = {"content": [{"type": "text", "text": clean}]}
        if failed:
            result["isError"] = True
        self._result(ident, result, modern=modern)

    # ----- Going out ------------------------------------------------

    def _result(
        self, ident: str | int, result: dict[str, Any], *, modern: bool, cached: bool = False
    ) -> None:
        if modern:
            result["resultType"] = "complete"
            result["_meta"] = {_META + "serverInfo": self._info}
            if cached:
                result |= {"ttlMs": _LIST_TTL_MS, "cacheScope": "public"}
        self._write({"jsonrpc": "2.0", "id": ident, "result": result})

    def _fail(self, ident: str | int | None, error: _RpcError) -> None:
        told: dict[str, Any] = {"code": error.code, "message": str(error)}
        if error.data is not None:
            told["data"] = error.data
        self._write({"jsonrpc": "2.0", "id": ident, "error": told})

    def _write(self, message: Mapping[str, Any]) -> None:
        # Escaped to ASCII: no client has to guess the encoding of the pipe.
        line = json.dumps(message, separators=(",", ":"), allow_nan=False).encode("ascii") + b"\n"
        with self._write_lock:
            if self._gone:
                return
            try:
                self._send(line)
            except (OSError, ValueError):
                self._gone = True  # The client closed the pipe: nobody is listening.

    # ----- The end --------------------------------------------------

    def finish(self, wait_s: float = 5.0) -> None:
        """Let the calls in progress answer for a while, then stop."""
        limit = time.monotonic() + wait_s
        while time.monotonic() < limit:
            with self._lock:
                if not self._calls:
                    break
            time.sleep(0.02)
        with self._lock:
            for call in self._calls.values():
                call.cancelled = True
        for _ in self._workers:
            self._queue.put(None)


def serve(source: IO[bytes], server: Server) -> None:
    """Hold the conversation until the client closes its end."""
    with contextlib.suppress(OSError):
        while line := source.readline():
            server.receive(line)
    server.finish()


__all__ = ["SUPPORTED", "Server", "Tool", "ToolError", "problem", "serve"]
