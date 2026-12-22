"""A small web server that shows the session to somebody who watches.

It serves one page (:mod:`.observer_page`), its bundled display font and three JSON documents to
the browser that opened it: the picture of the moment (``state.json``,
what :func:`lfs_telemetry.telemetry.observer_feed.observer_state` returns),
the outline of the track (``track.json``) and the texts of the page
(``strings.json``). Whoever owns the server hands it those three with
:meth:`ObserverServer.set_state`, :meth:`~ObserverServer.set_track` and
:meth:`~ObserverServer.set_strings`; the server only gives them out.

What it is not: it reads nothing from the request but its path, answers
only ``GET`` and ``HEAD``, never resolves a user path on disk and sends nothing
to LFS. By default it listens on this computer alone (127.0.0.1); it
listens to the local network only when asked to (``lan=True``), which is
what lets a phone or another computer open the page.

The standard library is all it uses, and no Qt: it runs in a thread of
its own, started and stopped by its owner.
"""

from __future__ import annotations

import json
import logging
import socket
import sys
import threading
from functools import cache
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

from ..app_paths import data_dir
from ..telemetry.observer_feed import observer_state
from .observer_page import PAGE

_LOG = logging.getLogger(__name__)

#: The port the page is served on unless another is asked for.
DEFAULT_PORT = 8765
_JSON = "application/json; charset=utf-8"
_HTML = "text/html; charset=utf-8"
#: Seconds a browser may take to send its request before it is dropped.
REQUEST_TIMEOUT_S = 10.0


@cache
def _display_font() -> bytes | None:
    """Fixed package resource. The browser has a system font fallback."""
    try:
        return (data_dir() / "fonts" / "Oxanium.ttf").read_bytes()
    except OSError:
        _LOG.warning("Observer display font is unavailable")
        return None


class _Server(ThreadingHTTPServer):
    daemon_threads = True
    # On Windows "reuse the address" lets a second program listen on a port
    # that is taken, and then neither works: there the port must be free.
    # Elsewhere it is what lets the server start again on the port it has
    # just left.
    allow_reuse_address = sys.platform != "win32"


def _encode(document: Any) -> bytes:
    return json.dumps(document, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode(
        "utf-8"
    )


def _clean(value: Any) -> Any:
    """``value`` with every number JSON cannot carry (NaN, infinity) made ``None``."""
    if isinstance(value, float):
        return value if value == value and value not in (float("inf"), float("-inf")) else None
    if isinstance(value, dict):
        return {str(key): _clean(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_clean(item) for item in value]
    return value


class ObserverServer:
    """The page and its three documents, on a port of this computer."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._documents: dict[str, bytes] = {
            # Before the first snapshot: the picture of an empty track.
            "/state.json": _encode(observer_state({})),
            "/track.json": _encode({}),
            "/strings.json": _encode({}),
        }
        self._server: _Server | None = None
        self._thread: threading.Thread | None = None
        self._served = 0
        self._lan = False

    # ------------------------------------------------------------------
    # What it serves
    # ------------------------------------------------------------------

    def set_state(self, state: dict[str, Any]) -> None:
        """The picture of the moment (see ``observer_feed.observer_state``)."""
        self._put("/state.json", state)

    def set_track(self, outline: dict[str, Any] | None) -> None:
        """The outline of the track being driven (``None``: not known)."""
        self._put("/track.json", outline or {})

    def set_strings(self, strings: dict[str, str]) -> None:
        """The texts of the page, by key, in the language to show."""
        self._put("/strings.json", strings)

    def _put(self, path: str, document: Any) -> None:
        body = _encode(_clean(document))
        with self._lock:
            self._documents[path] = body

    def _get(self, path: str) -> tuple[bytes, str] | None:
        if path in ("/", "/index.html"):
            return PAGE.encode("utf-8"), _HTML
        if path == "/Oxanium.ttf":
            font = _display_font()
            return (font, "font/ttf") if font else None
        with self._lock:
            body = self._documents.get(path)
        return (body, _JSON) if body is not None else None

    # ------------------------------------------------------------------
    # Running
    # ------------------------------------------------------------------

    def is_running(self) -> bool:
        return self._server is not None

    def port(self) -> int | None:
        """The port it listens on (``None`` while stopped)."""
        return self._server.server_address[1] if self._server is not None else None

    def on_lan(self) -> bool:
        """True when other devices of the local network can open the page."""
        return self.is_running() and self._lan

    def requests_served(self) -> int:
        return self._served

    def start(self, port: int = DEFAULT_PORT, *, lan: bool = False) -> int:
        """Start serving; returns the port. Raises ``OSError`` if it cannot listen there.

        ``lan`` off: this computer only. ``lan`` on: every device of the
        local network that can reach this computer.
        """
        self.stop()
        owner = self

        class Handler(BaseHTTPRequestHandler):
            server_version = "LFSRaceEngineerObserver"
            sys_version = ""
            timeout = REQUEST_TIMEOUT_S

            def _answer(self, *, body: bool) -> None:
                found = owner._get(self.path.split("?", 1)[0])
                if found is None:
                    self.send_error(HTTPStatus.NOT_FOUND)
                    return
                payload, kind = found
                self.send_response(HTTPStatus.OK)
                self.send_header("Content-Type", kind)
                self.send_header("Content-Length", str(len(payload)))
                self.send_header("Cache-Control", "no-store")
                self.send_header("X-Content-Type-Options", "nosniff")
                self.end_headers()
                if body:
                    self.wfile.write(payload)
                with owner._lock:
                    owner._served += 1

            def do_GET(self) -> None:
                self._answer(body=True)

            def do_HEAD(self) -> None:
                self._answer(body=False)

            def log_message(self, format: str, *args: Any) -> None:
                _LOG.debug("observer: " + format, *args)

        server = _Server(("0.0.0.0" if lan else "127.0.0.1", int(port)), Handler)
        self._server = server
        self._lan = bool(lan)
        self._thread = threading.Thread(
            target=server.serve_forever, name="observer-server", daemon=True
        )
        self._thread.start()
        _LOG.info(
            "observer page on port %d (%s)", server.server_address[1], "LAN" if lan else "local"
        )
        return int(server.server_address[1])

    def stop(self) -> None:
        """Stop serving (no-op while stopped)."""
        server, thread = self._server, self._thread
        self._server = None
        self._thread = None
        if server is not None:
            server.shutdown()
            server.server_close()
        if thread is not None:
            thread.join(timeout=2.0)


def lan_addresses() -> list[str]:
    """The IPv4 addresses of this computer on its local networks, the main one first.

    Nothing is sent: the main one is the address the system would use to
    reach another network, asked for without a packet leaving.
    """
    found: list[str] = []
    probe = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        probe.connect(("10.255.255.255", 1))  # UDP: sets the route, sends nothing
        found.append(probe.getsockname()[0])
    except OSError:
        pass
    finally:
        probe.close()
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            address = str(info[4][0])
            if address not in found:
                found.append(address)
    except OSError:
        pass
    return [address for address in found if not address.startswith("127.")]


__all__ = ["DEFAULT_PORT", "REQUEST_TIMEOUT_S", "ObserverServer", "lan_addresses"]
