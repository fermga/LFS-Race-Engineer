"""A small web server that shows the session to somebody who watches.

It serves one page (:mod:`.observer_page`), its bundled display font, an optional
bundled circuit picture and four JSON documents. Those describe the live session
(``state.json``,
what :func:`lfs_telemetry.telemetry.observer_feed.observer_state` returns),
the outline of the track (``track.json``), the session log (``events.json``) and the texts of the page
(``strings.json``). Whoever owns the server hands it those with
:meth:`ObserverServer.set_state`, :meth:`~ObserverServer.set_track`, :meth:`~ObserverServer.set_events` and
:meth:`~ObserverServer.set_strings`; the server only gives them out.
On loopback alone, ``window.json`` gives the local browser current frame
sizes and insets for cropping a shared window. It contains no pixels.
With LAN enabled, the local browser can separately open a one-viewer
WebRTC handshake. Studio can also offer a direct game feed on Windows.
The HTTP handler only carries signalling, never video or audio.
Pedals and steering are part of the engineer's own telemetry only.
So are the laps of the session (``laps.json``, and each lap whole as
``laps/<id>.json``, see :mod:`lfs_telemetry.telemetry.session_laps`): the
server keeps them only while the picture it serves is the engineer's, and
gives them to an Internet guest only with a permission of their own.

The ordinary page is read-only. Studio can separately grant camera control
for one run of the server. Only a browser with that temporary permission
can fetch camera choices and submit a choice for Studio to check again.
An independent grant lets an engineer submit typed next-stop instructions
to a verified local driver. The server never follows a browser-supplied path.
By default it listens on this computer alone (127.0.0.1). Enabling the local
network (``lan=True``) does not grant camera control.

The HTTP server uses the standard library and runs on its own thread without Qt.
"""

from __future__ import annotations

import gzip
import hashlib
import json
import logging
import math
import re
import secrets
import socket
import sys
import threading
import time
from collections.abc import Callable
from contextlib import suppress
from functools import cache
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

from ..app_paths import data_dir
from ..appearance import CUSTOM_SKIN, SKINS, Skin
from ..telemetry.observer_feed import observer_state
from ..telemetry.protocol.packets import (
    CAMERA_KEEP,
    CAMERA_VIEWS,
    REPLAY_SPEEDS,
    SPECTATOR_HUD_MODES,
    TRACK_CAMERA_CHANGES,
)
from .observer_appearance import custom_appearance, custom_style
from .observer_page import PAGE
from .observer_pit_access import LOCAL_OPERATOR, PIT_BODY_LIMIT, PitAccess
from .observer_signal import VideoSignal
from .observer_window import window_frames

_LOG = logging.getLogger(__name__)

#: The port the page is served on unless another is asked for.
DEFAULT_PORT = 8765
_JSON = "application/json; charset=utf-8"
_HTML = "text/html; charset=utf-8"
_CIRCUITS = {"AS", "AU", "BL", "FE", "KY", "LA", "RO", "SO", "WE"}
#: The bundled typefaces the page may ask for.
TYPEFACES = ("/Oxanium.ttf", "/RaceEngineerDisplay.ttf", "/RaceEngineerClock.ttf")
_LOCAL = object()
#: Seconds a browser may take to send its request before it is dropped.
REQUEST_TIMEOUT_S = 10.0
#: Longest wait, and most bytes, for the body of a request already answered.
_LINGER_S = 1.0
_LINGER_BYTES = 256 * 1024
_CAMERA_TTL_S = 0.5
_COMMAND_LIMIT = 512
_SIGNAL_LIMIT = 64 * 1024
_UNAVAILABLE = b'{"director":{"allowed":false},"rows":[]}'
#: The laps of the session of the verified driver: their list, and each lap by its number.
LAPS_PATH = "/laps.json"
#: The image of the menu bar of Studio, for the header of the page: a PNG of
#: 544 by 128 pixels at the most, which weighs far less than this.
HEADER_PATH = "/header.png"
HEADER_MAX_BYTES = 512 * 1024
_PNG = b"\x89PNG\r\n\x1a\n"
#: A lap of the driver by its number in the list, or the best lap of another car by
#: the number LFS knows the car by, after an "r".
_LAP_NAME = r"/laps/(?:[1-9][0-9]{0,8}|r[1-9][0-9]{0,2})\.json"
_LAP_PATH = re.compile(_LAP_NAME)
_RIVAL_PATH = re.compile(r"/laps/(r[1-9][0-9]{0,2})\.json")
_TIMING_DOCUMENTS = ("state.json", "events.json", "track.json", "strings.json", "laps.json")


def is_laps_path(path: str) -> bool:
    """Whether ``path`` is the list of the laps or one lap of it."""
    return path == LAPS_PATH or _LAP_PATH.fullmatch(path) is not None


def _compressible(path: str) -> bool:
    """The read-only documents of the timing, whatever the tunnel puts before them."""
    return path.rsplit("/", 1)[-1] in _TIMING_DOCUMENTS or (
        re.search(_LAP_NAME + "$", path) is not None
    )


def typeface(path: str) -> bytes | None:
    """Fixed package resources. The browser has a system font fallback.

    Each of them is read once. Any other path, and a browser may ask for as
    many as it likes, is answered without keeping it.
    """
    return _typeface(path) if path in TYPEFACES else None


@cache
def _typeface(path: str) -> bytes | None:
    try:
        return (data_dir() / "fonts" / path[1:]).read_bytes()
    except OSError:
        _LOG.warning("Observer typeface %s is unavailable", path[1:])
        return None


def _circuit_path(environment: str) -> Path | None:
    """Only packaged pictures. Studio can also open a user's file, which stays private."""
    if environment not in _CIRCUITS:
        return None
    try:
        root = data_dir().resolve()
        picture = root / "tracks" / f"{environment}.webp"
        if picture.is_file() and picture.resolve() == picture:
            return picture
    except (OSError, RuntimeError):
        pass
    return None


def _track_image(outline: dict[str, Any]) -> str | None:
    """Add only placement metadata to the server's own copy, never a path or pixels.

    For a road with its edges, and for a track that has none of its own and
    is drawn as the picture of its environment alone (``venue``).
    """
    outline.pop("image", None)
    track = outline.get("track")
    if not (outline.get("edges") or outline.get("venue")) or not isinstance(track, str):
        return None
    if not track.isascii() or not track.isalnum():
        return None
    from ..telemetry.track.overlay import (
        DEFAULT_CALIBRATION,
        load_overlay_calibrations,
        track_to_environment,
    )

    environment = track_to_environment(track)
    if not environment or _circuit_path(environment) is None:
        return None
    cal = load_overlay_calibrations().get(environment, DEFAULT_CALIBRATION)
    outline["image"] = {
        "environment": environment,
        "scale": cal.scale,
        "dx_m": cal.dx_m,
        "dy_m": cal.dy_m,
        "flip_y": cal.flip_y,
    }
    return environment


class _Server(ThreadingHTTPServer):
    daemon_threads = True
    check_video: Callable[[], None] | None = None

    def __init__(self, address: tuple[str, int], handler: type[BaseHTTPRequestHandler]) -> None:
        self._clients: set[socket.socket] = set()
        self._client_lock = threading.Lock()
        super().__init__(address, handler)

    def get_request(self) -> tuple[socket.socket, Any]:
        client, address = super().get_request()
        with self._client_lock:
            self._clients.add(client)
        return client, address

    def shutdown_request(self, request: socket.socket | tuple[bytes, socket.socket]) -> None:
        # BaseServer also allows datagrams. This server accepts TCP only.
        if not isinstance(request, socket.socket):
            raise TypeError("Expected a TCP connection")
        with self._client_lock:
            self._clients.discard(request)
        super().shutdown_request(request)

    def server_close(self) -> None:
        super().server_close()
        # A stopped share must also release idle browser connections, even
        # if Studio immediately starts a new session on the same port.
        with self._client_lock:
            for client in self._clients:
                with suppress(OSError):
                    client.shutdown(socket.SHUT_RDWR)

    def service_actions(self) -> None:
        if self.check_video is not None:
            self.check_video()

    # On Windows "reuse the address" lets a second program listen on a port
    # that is taken, and then neither works: there the port must be free.
    # Elsewhere it is what lets the server start again on the port it has
    # just left.
    allow_reuse_address = sys.platform != "win32"


class _ObserverHandler(BaseHTTPRequestHandler):
    """Reuse read connections. Every request still checks its own permissions."""

    protocol_version = "HTTP/1.1"
    disable_nagle_algorithm = True

    def handle(self) -> None:
        # A phone can leave Wi-Fi while a response is in flight.
        with suppress(ConnectionError):
            super().handle()

    def finish(self) -> None:
        """Let a body that nobody read come in before the connection closes.

        A request can be refused on its head alone. Closing on data that is
        still unread or on its way resets the connection, and Windows then
        drops the answer the client had not read yet. As RFC 9112 (9.6) says,
        end our side, read on until the client closes, and do not wait long.
        """
        super().finish()
        headers = getattr(self, "headers", None)
        if not headers or not ("Content-Length" in headers or "Transfer-Encoding" in headers):
            return
        deadline = time.monotonic() + _LINGER_S
        left = _LINGER_BYTES
        with suppress(OSError):
            self.connection.shutdown(socket.SHUT_WR)
            while left > 0 and (wait := deadline - time.monotonic()) > 0:
                self.connection.settimeout(wait)
                received = len(self.connection.recv(min(left, 65536)))
                if not received:
                    return
                left -= received

    def _single(self, name: str) -> str:
        """A header, or an empty text when it is missing or comes more than once."""
        values = self.headers.get_all(name, [])
        return values[0] if len(values) == 1 else ""

    def _read_json(self, limit: int) -> tuple[HTTPStatus, dict[str, Any]]:
        """The object that a POST brings, or the status to refuse it with."""
        if "Transfer-Encoding" in self.headers or "Content-Encoding" in self.headers:
            return HTTPStatus.BAD_REQUEST, {}
        kind = self._single("Content-Type").lower()
        if kind not in ("application/json", "application/json;charset=utf-8", _JSON):
            return HTTPStatus.UNSUPPORTED_MEDIA_TYPE, {}
        length = self._single("Content-Length")
        if not (length.isascii() and length.isdecimal()):
            return HTTPStatus.BAD_REQUEST, {}
        if len(length) > len(str(limit)) or int(length) > limit:
            return HTTPStatus.REQUEST_ENTITY_TOO_LARGE, {}
        body = self.rfile.read(int(length))
        try:
            value = json.loads(body.decode("utf-8"), object_pairs_hook=_unique_keys)
        except (ValueError, RecursionError):
            return HTTPStatus.BAD_REQUEST, {}
        if len(body) != int(length) or not isinstance(value, dict):
            return HTTPStatus.BAD_REQUEST, {}
        return HTTPStatus.OK, value

    def _document_headers(self, status: int, body: bytes, kind: str) -> bytes:
        self.send_response(status)
        self.send_header("Content-Type", kind)
        if (
            self.command != "GET"
            or status != HTTPStatus.OK
            or self.request_version != "HTTP/1.1"
            or "Transfer-Encoding" in self.headers
            or "Content-Length" in self.headers
            or "Expect" in self.headers
            or any(
                v.lower().strip() != "keep-alive" for v in self.headers.get_all("Connection", [])
            )
        ):
            self.send_header("Connection", "close")
        # Compress only the read-only timing documents. Do not mix pairing
        # codes, cookies or control responses into a compressed payload.
        if (
            status == HTTPStatus.OK
            and self.command in ("GET", "HEAD")
            and len(body) >= 1024
            and kind == _JSON
            and _compressible(self.path)
        ):
            self.send_header("Vary", "Accept-Encoding")
            encodings = self.headers.get("Accept-Encoding", "").lower().split(",")
            if any(value.strip() == "gzip" for value in encodings):
                compressed = gzip.compress(body, compresslevel=1, mtime=0)
                if len(compressed) < len(body):
                    body = compressed
                    self.send_header("Content-Encoding", "gzip")
        self.send_header("Content-Length", str(len(body)))
        return body


def _names_this_computer(address: str, port: int, host: str) -> bool:
    """Whether a read that arrived on ``address`` is answered for the ``Host`` it names.

    A page of another site can have its own name resolve to 127.0.0.1 and
    read the documents through the browser of this PC, which sends that name
    as the host: what arrives on the loopback must name the loopback. What
    arrives from the local network is answered as before, since a device may
    have reached this PC by its name or through a forwarded port, and the
    page is open to that network anyway.
    """
    if address != "127.0.0.1":
        return True
    suffix = f":{port}" if port != 80 else ""
    return host.lower() in ("127.0.0.1" + suffix, "localhost" + suffix)


def _encode(document: Any) -> bytes:
    return json.dumps(document, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode(
        "utf-8"
    )


def _clean(value: Any) -> Any:
    """``value`` with every number JSON cannot carry (NaN, infinity) made ``None``."""
    if isinstance(value, float):
        return value if math.isfinite(value) else None
    if isinstance(value, dict):
        return {str(key): _clean(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_clean(item) for item in value]
    return value


def _encode_timing(document: Any) -> bytes:
    """Keep the 10 Hz publish path to one pass for ordinary finite telemetry."""
    try:
        return _encode(document)
    except ValueError:
        # A non-finite sensor value should blank just that reading.
        return _encode(_clean(document))


def _unique_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("Duplicate JSON key")
    return result


def _event_command(cmd: dict[str, Any], events: list[dict[str, Any]]) -> dict[str, Any] | None:
    if set(cmd) != {"token", "event_ms", "event_plid"} or type(cmd["token"]) is not int:
        return None
    # A log button references a real event, never an arbitrary combination
    # of seek time and camera command. The log may have grown since the
    # click, so a displayed row number is not a stable identifier.
    ms, plid = cmd["event_ms"], cmd["event_plid"]
    if type(ms) is not int or ms < 0 or type(plid) is not int or not 0 < plid < 255:
        return None
    matches = [e for e in events if e.get("at_ms") == ms and e.get("plid") == plid]
    if not matches or len({e["name"] for e in matches}) != 1:
        return None
    event = next((e for e in matches if e["kind"] == "handover"), matches[0])
    return {
        "token": cmd["token"],
        "position_ms": max(0, ms - 5000),
        "paused": False,
        "event": event,
    }


def _command(cmd: dict[str, Any]) -> dict[str, Any] | None:
    """Only camera choices, fixed LFS panels, Auto, the cameras beside the track and replay transport are allowed."""
    if type(cmd.get("token")) is not int:
        return None
    if set(cmd) == {"token", "auto"}:
        return cmd if type(cmd["auto"]) is bool else None
    if set(cmd) == {"token", "hud"}:
        return cmd if cmd["hud"] in SPECTATOR_HUD_MODES else None
    if set(cmd) == {"token", "track_cameras"}:
        return cmd if cmd["track_cameras"] in TRACK_CAMERA_CHANGES else None
    if set(cmd) == {"token", "position_ms", "paused"}:
        position = cmd["position_ms"]
        if type(cmd["paused"]) is not bool or (
            position is not None and (type(position) is not int or position < 0)
        ):
            return None
        return cmd
    if set(cmd) == {"token", "speed"}:
        speed = cmd["speed"]
        return cmd if type(speed) in (int, float) and speed in REPLAY_SPEEDS else None
    if type(cmd.get("plid")) is not int or not 0 < cmd["plid"] < 255:
        return None
    if (
        set(cmd) - {"token", "plid", "view", "suggestion"}
        or type(cmd.get("view")) is not int
        or (cmd["view"] not in CAMERA_VIEWS and cmd["view"] != CAMERA_KEEP)
        or ("suggestion" in cmd and type(cmd["suggestion"]) is not int)
    ):
        return None
    return cmd


def _plays(cmd: dict[str, Any]) -> bool:
    """Transport of a multiplayer replay, as opposed to a camera or panel choice."""
    return "position_ms" in cmd or "speed" in cmd


def _can_play(replay: dict[str, Any] | None, cmd: dict[str, Any]) -> bool:
    """A paused MPR has its own token, even with no selectable camera."""
    if not replay or replay.get("busy") is not False:
        return False
    length = replay.get("length_ms")
    position = cmd.get("position_ms")
    token = replay.get("token")
    return (
        type(token) is int
        and token == cmd["token"]
        and type(length) is int
        and length > 0
        and (position is None or position <= length)
        and ("event" not in cmd or cmd["event"]["at_ms"] <= length)
    )


class _CameraAccess:
    """A temporary grant. The owner holds its lock while reading or changing it."""

    def __init__(self) -> None:
        self.secret = secrets.token_urlsafe(32)
        self.body = _UNAVAILABLE
        self.expires = 0.0
        self.director: dict[str, Any] = {}
        self.replay: dict[str, Any] | None = None
        self.cars: set[int] = set()
        self.pending: tuple[float, dict[str, Any]] | None = None
        self.revision = 0
        self.replay_revision = 0

    def discard(self, *, camera_only: bool = False) -> None:
        """Cancel the queued request and any POST still reading its body."""
        if not camera_only or (self.pending and not _plays(self.pending[1])):
            self.pending = None
        self.revision += 1
        if not camera_only:
            self.replay_revision += 1

    def _same_camera(self, current: dict[str, Any]) -> bool:
        return all(
            self.director.get(key) == current.get(key)
            for key in ("allowed", "token", "target", "view")
        )

    def publish(self, value: dict[str, Any]) -> None:
        state = _clean(value)
        self.body = _encode(state) if state else _UNAVAILABLE
        self.expires = time.monotonic() + _CAMERA_TTL_S
        director = state.get("director", {})
        replay = state.get("replay")
        previous = self.replay or {}
        self.replay = replay if isinstance(replay, dict) else None
        if any(
            previous.get(k) != (self.replay or {}).get(k) for k in ("token", "busy", "length_ms")
        ):
            self.discard()
        elif not self._same_camera(director):
            self.discard(camera_only=True)
        self.director = director
        self.cars = {row["plid"] for row in state.get("rows", ())}
        if self.pending and not self.accepts(self.pending[1]):
            self.pending = None

    def accepts(
        self,
        cmd: dict[str, Any],
        current: dict[str, Any] | None = None,
        replay: dict[str, Any] | None = None,
    ) -> bool:
        if time.monotonic() >= self.expires:
            return False
        if _plays(cmd):
            return _can_play(self.replay, cmd) and (
                (current is None and replay is None) or _can_play(replay, cmd)
            )
        director = self.director if current is None else current
        if (
            director.get("allowed") is not True
            or director.get("token") != cmd["token"]
            or (current is not None and not self._same_camera(current))
        ):
            return False
        if "auto" in cmd or "hud" in cmd or "track_cameras" in cmd:
            return True
        if cmd["plid"] not in self.cars:
            return False
        return "suggestion" not in cmd or any(
            item["id"] == cmd["suggestion"] and item["plid"] == cmd["plid"]
            for item in director.get("suggestions", ())
        )

    def document(self) -> bytes:
        return self.body if time.monotonic() < self.expires else _UNAVAILABLE

    def queue(self, cmd: dict[str, Any], revision: int, expires: float) -> bool:
        """Check the revision captured before reading the HTTP body."""
        expected = self.replay_revision if _plays(cmd) else self.revision
        if expected != revision or time.monotonic() >= expires or not self.accepts(cmd):
            return False
        self.pending = expires, cmd
        return True

    def take(
        self, current: dict[str, Any] | None, replay: dict[str, Any] | None = None
    ) -> dict[str, Any] | None:
        if not self.pending:
            return None
        expires, cmd = self.pending
        self.pending = None
        return cmd if time.monotonic() < expires and self.accepts(cmd, current, replay) else None


class ObserverServer:
    """The page and its documents, on a port of this computer."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._camera: _CameraAccess | None = None
        self.pits = PitAccess()
        self._video: VideoSignal | None = None
        self._engineer = False
        self._driver_away = False
        self._remote_session: object | None = None
        self._engineer_invitation: object | None = None
        self._environment: str | None = None
        self._events: list[dict[str, Any]] = []
        self._revision = 0
        self._appearance: dict[str, Any] | None = None
        self._skin: dict[str, Any] | None = None
        self._header: bytes | None = None
        self._header_mark = ""
        self._documents: dict[str, bytes] = {
            # Before the first snapshot: the picture of an empty track.
            "/state.json": _encode(observer_state({})),
            "/events.json": _encode({"revision": 0, "events": []}),
            "/track.json": _encode({}),
            "/strings.json": _encode({}),
        }
        self._empty_track = self._documents.copy()
        waiting = observer_state({})
        waiting["session"]["waiting_driver"] = True
        self._empty_track["/state.json"] = _encode(waiting)
        self._server: _Server | None = None
        self._thread: threading.Thread | None = None
        self._served = 0
        self._lan = False

    # ------------------------------------------------------------------
    # What it serves
    # ------------------------------------------------------------------

    def set_appearance(self, key: str, light: bool) -> None:
        """Share only a built-in palette ID, even while the engineer is waiting.

        Refresh the two cached timing documents in place. Publishing a new session
        here could revoke camera, pit or video grants on an otherwise idle server.
        """
        if type(light) is not bool or (key, light) not in SKINS:
            raise ValueError("Invalid Observer appearance")
        self._share_appearance({"skin": key, "light": light})

    def set_custom_appearance(self, skin: Skin) -> None:
        """Share the user's own skin as plain colours, a radius and typeface names."""
        self._share_appearance(custom_appearance(skin))

    def set_header_image(self, png: bytes | None) -> None:
        """Share the image of the menu bar of Studio, or take it away with ``None``.

        The picture alone, as Studio shows it: already reduced and with
        none of what its file said besides (``studio/widgets/personalization.py``).
        The pages learn of it through the appearance, which carries a mark
        of the picture and nothing of it, and fetch it apart.
        """
        if png is not None and (
            type(png) is not bytes or not png.startswith(_PNG) or len(png) > HEADER_MAX_BYTES
        ):
            raise ValueError("Invalid Observer header image")
        with self._lock:
            self._header = png
            self._header_mark = hashlib.sha256(png).hexdigest()[:12] if png else ""
            skin = self._skin
        if skin is not None:
            self._share_appearance(skin)

    def header_image(self) -> bytes | None:
        """The image of the header, for whoever is shown the page.

        It says nothing of the driver, so a guest who waits for one has it
        too: the appearance that their page is given names it.
        """
        with self._lock:
            return self._header

    def _share_appearance(self, skin: dict[str, Any]) -> None:
        with self._lock:
            self._skin = skin
            appearance = {**skin, "image": self._header_mark} if self._header_mark else skin
            if self._appearance == appearance:
                return
            self._appearance = appearance
            for documents in (self._documents, self._empty_track):
                current = json.loads(documents["/state.json"])
                current["appearance"] = appearance
                documents["/state.json"] = _encode(current)

    def set_state(self, state: dict[str, Any]) -> None:
        """Publish timing without the retired spectator sample, even for an older producer."""
        public = state
        if "camera_pedals" in state:
            public = state.copy()
            del public["camera_pedals"]
        appearance = self._appearance
        body = _encode_timing({**public, "appearance": appearance} if appearance else public)
        engineer = state.get("me") is not None
        session = state.get("session")
        away = bool(
            not engineer
            and state.get("live")
            and isinstance(session, dict)
            and session.get("driver_away") is True
        )
        with self._lock:
            if not engineer or not state.get("live"):
                self.pits.update(None)
            if not engineer:
                self._forget_laps()
            if self._engineer != engineer or self._driver_away != away:
                self._engineer = engineer
                self._driver_away = away
                self._remote_session = None
                self._camera = None
                if self._video:
                    self._video.close()
                    # Reject any request still reading the previous mode's body.
                    self._video = VideoSignal() if self._lan else None
            if appearance is not self._appearance:
                # A concurrent palette change won the lock during encoding.
                body = _encode_timing({**public, "appearance": self._appearance})
            self._documents["/state.json"] = body
            if self._server and not self._lan and (not engineer or state.get("live")):
                if self._remote_session is None:
                    self._remote_session = object()
            else:
                self._remote_session = None

    def invite_engineer(self, *, before_start: bool) -> object | None:
        """A separate grant can wait across races, never a spectator promotion."""
        with self._lock:
            if not self._server or self._lan or self._engineer_invitation is not None:
                return None
            if not before_start and (not self._engineer or self._remote_session is None):
                return None
            self._engineer_invitation = object()
            return self._engineer_invitation

    def revoke_engineer(self, session: object) -> None:
        with self._lock:
            if session is self._engineer_invitation:
                self._engineer_invitation = None

    def remote_session(self, engineer: bool) -> object | None:
        """Match a grant to its mode and to this instance of the server."""
        with self._lock:
            if engineer and self._engineer_invitation is not None:
                return self._engineer_invitation
            return self._remote_session if engineer == self._engineer else None

    def _remote_live(self, session: object) -> bool:
        """Check the current session under the lock, excluding a waiting engineer."""
        return self._remote_session is not None and (
            session is self._remote_session
            or (
                (self._engineer or self._driver_away)
                and session is not None
                and session is self._engineer_invitation
            )
        )

    def remote_document(self, session: object, path: str, *, laps: bool = False) -> bytes | None:
        """Limit each invitation to the timing documents for its own session.

        ``laps`` adds the laps of the session, for a guest of the engineer's page
        that the host has let see them.
        """
        with self._lock:
            if not self._remote_live(session):
                if session is not None and session is self._engineer_invitation:
                    if path == "/strings.json":
                        return self._documents[path]
                    return self._empty_track.get(path)
                return None
            if path not in ("/state.json", "/track.json", "/events.json", "/strings.json") and not (
                laps and self._engineer and is_laps_path(path)
            ):
                return None
            return self._documents.get(path)

    def set_track(self, outline: dict[str, Any] | None) -> None:
        """The outline of the track being driven (``None``: not known)."""
        document = dict(outline or {})
        environment = _track_image(document)
        body = _encode_timing(document)
        with self._lock:
            self._documents["/track.json"] = body
            self._environment = environment

    def circuit_image(self, session: object = _LOCAL) -> tuple[bytes, str] | None:
        """Read a requested background off the timing thread. Recheck after disk I/O."""
        with self._lock:
            environment = self._environment
            if not environment or (session is not _LOCAL and not self._remote_live(session)):
                return None
        path = _circuit_path(environment)
        if path is None:
            return None
        try:
            body = path.read_bytes()
        except OSError:
            return None
        with self._lock:
            if environment != self._environment or (
                session is not _LOCAL and not self._remote_live(session)
            ):
                return None
        return body, environment

    def set_events(self, events: list[dict[str, Any]]) -> int:
        """Publish only changed history. Send just the revision with the live timing."""
        if self._events != events:
            # Use a clock so a browser left open across Studio restarts won't
            # confuse two logs of the same length. Microseconds fit a JS integer.
            self._revision = max(self._revision + 1, time.monotonic_ns() // 1000)
            self._put("/events.json", {"revision": self._revision, "events": events})
            self._events = events.copy()
        return self._revision

    def set_strings(self, strings: dict[str, str]) -> None:
        """The texts of the page, by key, in the language to show."""
        self._put("/strings.json", strings)

    def set_lap(self, lap_id: int | str, document: dict[str, Any]) -> None:
        """One lap of the session whole, for the engineer's page to compare with another.

        A lap of the driver by its number, or the best lap of another car by the
        name the list gives it (``r`` and the number of the car). It is the
        telemetry of the verified driver, or what is compared with it: like the
        list of :meth:`set_laps`, it is only taken while the picture served is
        the engineer's.
        """
        path = f"/laps/{lap_id}.json"
        if _LAP_PATH.fullmatch(path) is None:
            return
        body = _encode_timing(document)
        with self._lock:
            if self._engineer:
                self._documents[path] = body

    def set_laps(self, listing: dict[str, Any] | None) -> None:
        """The list of the laps of the session. ``None``: there are none, forget every lap.

        The best lap of another car is kept while the list names it among its
        ``rivals``: one that it names no more is forgotten here.
        """
        body = None if listing is None else _encode_timing(listing)
        rivals = (listing or {}).get("rivals")
        named = {row.get("id") for row in (rivals if isinstance(rivals, list) else ())}
        with self._lock:
            if body is None or not self._engineer:
                self._forget_laps()
                return
            self._documents[LAPS_PATH] = body
            for path in list(self._documents):
                rival = _RIVAL_PATH.fullmatch(path)
                if rival is not None and rival[1] not in named:
                    del self._documents[path]

    def _forget_laps(self) -> None:
        """Called with the lock held."""
        for path in [path for path in self._documents if is_laps_path(path)]:
            del self._documents[path]

    def enable_camera(self) -> str:
        """Grant access from Studio. A new grant immediately replaces the old link."""
        with self._lock:
            self._camera = _CameraAccess()
            return self._camera.secret

    def disable_camera(self) -> None:
        """Forget the grant, camera choices and any waiting command together."""
        with self._lock:
            self._camera = None

    def set_camera_state(self, value: dict[str, Any]) -> None:
        """Publish camera and replay controls separately from the public timing."""
        with self._lock:
            if self._camera:
                self._camera.publish(value)

    def discard_camera_command(self) -> None:
        """Let a local camera action supersede any earlier browser choice."""
        with self._lock:
            if self._camera:
                self._camera.discard()

    def take_camera_command(
        self, current: dict[str, Any] | None = None, *, replay: dict[str, Any] | None = None
    ) -> dict[str, Any] | None:
        """Consume the latest still applicable choice once, on Studio's own thread."""
        with self._lock:
            return self._camera.take(current, replay) if self._camera else None

    def _put(self, path: str, document: Any) -> None:
        body = _encode_timing(document)
        with self._lock:
            self._documents[path] = body

    def themed_page(self, page: bytes) -> bytes:
        """Set the first paint before translations and the first timing poll arrive."""
        appearance = self._appearance
        if not appearance:
            return page
        mode = "light" if appearance["light"] else "dark"
        # Only catalogue IDs and checked colours and typeface names get here.
        attributes = f'<html data-skin="{appearance["skin"]}" data-mode="{mode}" '
        if appearance["skin"] == CUSTOM_SKIN:
            attributes += f'style="{custom_style(appearance)}" '
        return page.replace(b"<html ", attributes.encode("utf-8"), 1)

    def _get(self, path: str) -> tuple[bytes, str] | None:
        if path in ("/", "/index.html"):
            return self.themed_page(PAGE.encode("utf-8")), _HTML
        if path in TYPEFACES:
            font = typeface(path)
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

    def start_game_video(self, *, audio: bool = False) -> str:
        """Create a one-use invitation locally. Never accept this request over HTTP."""
        from .observer_native import NativeSender

        addresses = lan_addresses()
        address = addresses[0] if addresses else "127.0.0.1"
        with self._lock:
            if not self._server or self._driver_away:
                return ""
            if self._video is None:
                self._video = VideoSignal()
            return self._video.open_game(NativeSender(), audio, address, time.monotonic())

    def game_video_status(self) -> tuple[bool, str]:
        """Whether the game feed is enabled and its pending invitation, if any."""
        with self._lock:
            return self._video.game_status() if self._video else (False, "")

    def spectator_video_active(self) -> bool:
        """A local or LAN spectator is receiving Studio's native game video."""
        with self._lock:
            return bool(
                self._server
                and not self._engineer
                and self._video
                and self._video.game_streaming(time.monotonic())
            )

    def stop_game_video(self) -> None:
        with self._lock:
            if self._video and self._video.game_status()[0]:
                self._video.close()

    def _check_video(self) -> None:
        with self._lock:
            if self._video:
                self._video.expire(time.monotonic())

    def start(self, port: int = DEFAULT_PORT, *, lan: bool = False) -> int:
        """Start serving; returns the port. Raises ``OSError`` if it cannot listen there.

        ``lan`` off: this computer only. ``lan`` on: every device of the
        local network that can reach this computer.
        """
        self.stop()
        owner = self

        class Handler(_ObserverHandler):
            server_version = "LFSRaceEngineerObserver"
            sys_version = ""
            timeout = REQUEST_TIMEOUT_S

            def _reply(
                self,
                status: HTTPStatus,
                payload: bytes = b"{}",
                kind: str = _JSON,
                *,
                environment: str = "",
            ) -> None:
                payload = self._document_headers(status, payload, kind)
                self.send_header("Cache-Control", "no-store")
                if environment:
                    self.send_header("X-LFS-Environment", environment)
                if (
                    self.path == "/state.json"
                    and status == HTTPStatus.OK
                    and self._same_origin()
                    and owner.pits.matches(LOCAL_OPERATOR, self._single("Authorization"))
                ):
                    self.send_header("X-LFS-Pits", self._single("Authorization")[7:])
                self.send_header("Referrer-Policy", "same-origin")
                self.send_header("X-Content-Type-Options", "nosniff")
                self.end_headers()
                if self.command != "HEAD":
                    self.wfile.write(payload)
                if status == HTTPStatus.OK:
                    with owner._lock:
                        owner._served += 1

            def _same_origin(self, *, loopback: bool = False) -> bool:
                if owner._server is not self.server:
                    return False
                # Only the address on which this connection actually arrived.
                # Never resolve client-supplied names or trust proxy headers.
                address, port = self.connection.getsockname()
                if loopback and (
                    address != "127.0.0.1"
                    or self.client_address[0] != address
                    or "Forwarded" in self.headers
                    or "X-Forwarded-For" in self.headers
                ):
                    return False
                suffix = f":{port}" if port != 80 else ""
                host = self._single("Host")
                if host != address + suffix and not (
                    address == "127.0.0.1" and host == "localhost" + suffix
                ):
                    return False
                if self.command == "POST" or "Origin" in self.headers:
                    return self._single("Origin") == "http://" + host
                return True

            def _authorized(self, camera: _CameraAccess | None) -> bool:
                if camera is None or not self._same_origin():
                    return False
                auth = self._single("Authorization")
                return auth.isascii() and secrets.compare_digest(auth, "Bearer " + camera.secret)

            def _answer(self) -> None:
                if owner._server is not self.server:
                    self._reply(HTTPStatus.FORBIDDEN)
                    return
                address, port = self.connection.getsockname()
                if not _names_this_computer(address, port, self._single("Host")):
                    self._reply(HTTPStatus.FORBIDDEN)
                    return
                if self.path == "/circuit.webp":
                    image = owner.circuit_image()
                    if image is None or owner._server is not self.server:
                        self._reply(HTTPStatus.NOT_FOUND)
                    else:
                        self._reply(HTTPStatus.OK, image[0], "image/webp", environment=image[1])
                    return
                if self.path == HEADER_PATH:
                    header = owner.header_image()
                    if header is None:
                        self._reply(HTTPStatus.NOT_FOUND)
                    else:
                        self._reply(HTTPStatus.OK, header, "image/png")
                    return
                if self.command == "GET" and self.path == "/video.json":
                    if not self._same_origin(loopback=True):
                        self._reply(HTTPStatus.FORBIDDEN)
                    else:
                        options = {"lan": owner.on_lan()}
                        if owner.game_video_status()[0]:
                            options["game"] = True
                        self._reply(HTTPStatus.OK, _encode(options))
                    return
                if self.command == "GET" and self.path == "/window.json":
                    if not self._same_origin(loopback=True):
                        self._reply(HTTPStatus.FORBIDDEN)
                    else:
                        self._reply(HTTPStatus.OK, _encode({"frames": window_frames()}))
                    return
                if self.path == "/camera.json":
                    with owner._lock:
                        camera = owner._camera
                        payload = None
                        if camera and self._authorized(camera):
                            payload = camera.document()
                    if payload is None:
                        self._reply(HTTPStatus.FORBIDDEN)
                    else:
                        self._reply(HTTPStatus.OK, payload)
                    return
                found = owner._get(self.path.split("?", 1)[0])
                if found is None:
                    self.send_error(HTTPStatus.NOT_FOUND)
                    return
                self._reply(HTTPStatus.OK, *found)

            def do_GET(self) -> None:
                self._answer()

            def do_HEAD(self) -> None:
                self._answer()

            def _signal(self) -> None:
                with owner._lock:
                    video = None if owner._driver_away else owner._video
                if (
                    not video
                    or not self._same_origin()
                    or "Forwarded" in self.headers
                    or "X-Forwarded-For" in self.headers
                ):
                    self._reply(HTTPStatus.FORBIDDEN)
                    return
                status, cmd = self._read_json(_SIGNAL_LIMIT)
                if status != HTTPStatus.OK:
                    self._reply(status)
                    return
                peer, local = self.client_address[0], self.connection.getsockname()[0]
                with owner._lock:
                    if (
                        owner._video is video
                        and owner._server is self.server
                        and (owner._lan or cmd.get("action") != "start")
                    ):
                        status, result = video.exchange(cmd, peer, local, time.monotonic())
                    else:
                        status, result = HTTPStatus.FORBIDDEN, {}
                self._reply(status, _encode(result))

            def do_POST(self) -> None:
                self.close_connection = True
                if self.path == "/pits":
                    auth = self._single("Authorization")
                    if not self._same_origin() or not owner.pits.matches(LOCAL_OPERATOR, auth):
                        self._reply(HTTPStatus.FORBIDDEN)
                        return
                    status, fields = self._read_json(PIT_BODY_LIMIT)
                    if status != HTTPStatus.OK:
                        self._reply(status)
                        return
                    status, result = owner.pits.submit(
                        LOCAL_OPERATOR, auth, fields, lambda: owner._server is self.server
                    )
                    self._reply(status, _encode(result))
                    return
                if self.path == "/video":
                    self._signal()
                    return
                if self.path != "/camera":
                    self._reply(HTTPStatus.NOT_IMPLEMENTED)
                    return
                expires = time.monotonic() + _CAMERA_TTL_S
                with owner._lock:
                    camera = owner._camera
                    permitted = self._authorized(camera)
                    revision = camera.revision if camera else -1
                    replay_revision = camera.replay_revision if camera else -1
                if camera is None and "Authorization" not in self.headers:
                    self._reply(HTTPStatus.NOT_IMPLEMENTED)
                    return
                if not camera or not permitted:
                    self._reply(HTTPStatus.FORBIDDEN)
                    return
                status, data = self._read_json(_COMMAND_LIMIT)
                if status != HTTPStatus.OK:
                    self._reply(status)
                    return
                cmd = _event_command(data, owner._events) if "event_ms" in data else _command(data)
                if cmd is None:
                    self._reply(HTTPStatus.BAD_REQUEST)
                    return
                # The link, session or local camera may have changed while
                # the body was in flight. Never hold the lock during socket I/O.
                with owner._lock:
                    if owner._camera is not camera:
                        status = HTTPStatus.FORBIDDEN
                    elif not camera.queue(
                        cmd, replay_revision if _plays(cmd) else revision, expires
                    ):
                        status = HTTPStatus.CONFLICT
                    else:
                        status = HTTPStatus.OK
                self._reply(status, b'{"ok":true}' if status == HTTPStatus.OK else b"{}")

            def log_message(self, format: str, *args: Any) -> None:
                # Even a malformed request may contain a private link or header.
                pass

        server = _Server(("0.0.0.0" if lan else "127.0.0.1", int(port)), Handler)
        server.check_video = self._check_video
        self._server = server
        self._lan = bool(lan)
        if not lan and not self._engineer:
            self._remote_session = object()
        self._video = VideoSignal() if lan else None
        try:
            thread = threading.Thread(
                target=server.serve_forever, name="observer-server", daemon=True
            )
            thread.start()
        except (RuntimeError, OSError) as exc:
            # shutdown() would wait forever if serve_forever never started.
            self._server = None
            self._lan = False
            self._remote_session = None
            self._video = None
            server.server_close()
            raise OSError("Could not start the Observer server thread") from exc
        self._thread = thread
        _LOG.info(
            "observer page on port %d (%s)", server.server_address[1], "LAN" if lan else "local"
        )
        return int(server.server_address[1])

    def stop(self) -> None:
        """Stop serving (no-op while stopped)."""
        self.disable_camera()
        self.pits.update(None)
        with self._lock:
            server, self._server = self._server, None
            self._remote_session = None
            self._engineer_invitation = None
            if self._video:
                self._video.close()
            self._video = None
        thread, self._thread = self._thread, None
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
