"""Temporary Observer invitation for up to two independently approved browsers.

Studio approves each guest and may separately grant a spectator manual camera
choices or a verified driver's engineer the next-stop form. No forwarding
to files, local video controls, replay transport,
automatic direction or raw InSim commands.
"""

from __future__ import annotations

import json
import math
import re
import secrets
import threading
import time
from dataclasses import dataclass, field
from http.cookies import CookieError, SimpleCookie
from http.server import BaseHTTPRequestHandler
from ipaddress import ip_address
from pathlib import Path
from typing import Any

from .observer_page import PAGE
from .observer_pairing import device_notice, pairing_page
from .observer_pit_access import PIT_BODY_LIMIT
from .observer_remote_video import RemoteVideo
from .observer_server import (
    _CAMERA_TTL_S,
    _COMMAND_LIMIT,
    _HTML,
    _JSON,
    _SIGNAL_LIMIT,
    HEADER_PATH,
    LAPS_PATH,
    TYPEFACES,
    ObserverServer,
    _CameraAccess,
    _command,
    _encode,
    _ObserverHandler,
    _Server,
    _unique_keys,
    typeface,
)
from .observer_tunnel import EngineerTunnel

_COOKIE = "__Host-Observer"
_INVITE_SECONDS = 600
_CODE_SECONDS = 120
_MAX_REQUESTS = 6
_MANUAL_CAMERA_FIELDS = (
    "allowed",
    "token",
    "target",
    "view",
    # How many cameras beside the track there are: a guest can choose that view,
    # and does not get to switch any of them off for the host.
    "track_cameras",
    "leader",
    "ahead",
    "behind",
    "feedback",
    "pending",
    "suggestions",
)
_ORIGIN = re.compile(r"https://[a-z0-9][a-z0-9-]+\.trycloudflare\.com")


def _remote_page(*, engineer: bool, video: bool, audio: bool, nonce: str) -> bytes:
    flags = _encode({"engineer": engineer, "video": video, "audio": video and audio}).decode()
    start = '<script>\n"use strict";'
    if PAGE.count(start) != 1:
        raise ValueError("Unexpected Observer page")
    page = PAGE.replace(
        start,
        f'<script nonce="{nonce}">\n"use strict";\nglobalThis.LFS_REMOTE = {flags};',
    ).replace("<head>", '<head><link rel="icon" href="data:,">', 1)
    for path in TYPEFACES:  # The page is not at the root of the tunnel.
        page = page.replace(f"'{path}'", f"'.{path}'")
    return page.encode()


@dataclass(frozen=True, repr=False)
class _Delivery:
    """A brief retry of an unanswered browser check, never a new approval."""

    ticket: str
    check_id: str
    peer: str
    until: float


@dataclass(eq=False, repr=False)
class _Device:
    number: int
    cookie: str
    video: RemoteVideo | None
    identity: object = field(default_factory=object, init=False)
    last_request: float = -math.inf
    delivery: _Delivery | None = None
    #: The host lets this engineer see the laps of the session.
    laps: bool = False


class RemoteShare:
    """One link, one viewing mode, and a separate grant for each device."""

    def __init__(
        self,
        source: ObserverServer,
        executable: Path,
        *,
        engineer: bool,
        video: bool,
        audio: bool,
        before_start: bool = False,
    ) -> None:
        self._engineer = engineer
        self._driver_away = False
        self._source = source
        self._lock = threading.Lock()
        self._guest_camera: _CameraAccess | None = None
        self._operator = 0
        self._closed = threading.Event()
        self._left = threading.Event()
        self._origin = ""
        self._prefix = "/" + secrets.token_urlsafe(32) + "/"
        self._deadline = 0.0
        self._requests: dict[str, tuple[str, float]] = {}
        self._granted = ""
        self._redeem_until = 0.0
        self._slot = 1
        self._devices: dict[int, _Device] = {}
        self._nonce = secrets.token_urlsafe(24)
        self._welcome = pairing_page(self._nonce)
        self._page = _remote_page(engineer=engineer, video=video, audio=audio, nonce=self._nonce)
        self._video_enabled = video
        self._audio_enabled = video and audio
        self._server = _Server(("127.0.0.1", 0), self._handler())
        self._server.check_video = self._tick
        self._thread = threading.Thread(
            target=self._server.serve_forever, args=(0.1,), daemon=True, name="remote-observer"
        )
        session = (
            source.invite_engineer(before_start=before_start)
            if engineer
            else source.remote_session(False)
        )
        if session is None:
            self._server.server_close()
            raise ValueError("No matching Observer session")
        self._session = session
        try:
            self._tunnel = EngineerTunnel(executable, self._server.server_port)
            self._tunnel.start()
            self._thread.start()
        except Exception:
            self._source.revoke_engineer(session)
            self._server.server_close()
            if hasattr(self, "_tunnel"):
                self._tunnel.close()
            raise

    def _expired(self) -> bool:
        deadline = self._redeem_until if self._granted else self._deadline
        return bool(not self._devices and deadline and time.monotonic() >= deadline)

    def _active(self) -> bool:
        if self._origin and self._tunnel.status() != (self._origin, ""):
            return False
        return (
            not self._closed.is_set()
            and not self._left.is_set()
            and not self._expired()
            and self._source.remote_session(self._engineer) is self._session
        )

    @property
    def approved(self) -> bool:
        with self._lock:
            return bool(self._devices or (self._granted and not self._expired()))

    def _clear_invitation_locked(self) -> None:
        """Discard the open slot and its tickets without affecting connected guests."""
        self._slot = 0
        self._granted = ""
        self._deadline = self._redeem_until = 0.0
        self._requests.clear()

    def _expire_extra_locked(self) -> None:
        """A missing second guest must never expire a connected browser."""
        until = self._redeem_until if self._granted else self._deadline
        if self._devices and self._slot and time.monotonic() >= until:
            self._clear_invitation_locked()

    @property
    def inviting(self) -> bool:
        with self._lock:
            self._expire_extra_locked()
            return bool(self._slot and not self._granted)

    @property
    def devices(self) -> dict[int, bool]:
        """Stable slot numbers and recent activity. Keep credentials off the UI."""
        with self._lock:
            since = time.monotonic() - 5
            return {i: d.last_request > since for i, d in self._devices.items()}

    @property
    def spectator_streaming(self) -> bool:
        """Only count current spectator grants with an active video receiver."""
        with self._lock:
            return (
                not self._engineer
                and any(d.video and d.video.streaming for d in self._devices.values())
                and self._active()
            )

    @property
    def joining(self) -> int:
        """A locally approved request that is waiting for its browser to return."""
        with self._lock:
            self._expire_extra_locked()
            return self._slot if self._granted else 0

    def cancel_add(self) -> None:
        with self._lock:
            if self._devices and not self._granted:
                self._clear_invitation_locked()

    def add_device(self) -> bool:
        """Only Studio can reopen the same private link for another approval."""
        with self._lock:
            self._expire_extra_locked()
            if not self._active() or self._slot or len(self._devices) != 1:
                return False
            self._slot = 2 if 1 in self._devices else 1
            self._deadline = time.monotonic() + _INVITE_SECONDS
            return True

    def _device_locked(self, token: str) -> _Device | None:
        for device in self._devices.values():
            if secrets.compare_digest(device.cookie, token):
                return device
        return None

    def disconnect(self, number: int, *, expected: _Device | None = None) -> bool:
        """Revoke one browser. A delayed leave cannot evict its replacement."""
        with self._lock:
            device = self._devices.get(number)
            # Only Studio can revoke an additional grant before the browser
            # redeems it. Check and revoke under the same lock as redemption.
            if expected is None and self._devices and self._granted and self._slot == number:
                self._clear_invitation_locked()
                return True
            if device is None or (expected is not None and device is not expected):
                return False
            del self._devices[number]
            self._source.pits.revoke(device)
            if self._operator == number:
                self._operator = 0
                self._guest_camera = None
            last = not self._devices
            if last:
                self._left.set()
                self._clear_invitation_locked()
        if last:
            self._source.revoke_engineer(self._session)
        if device.video:
            device.video.close()
        return True

    @property
    def waiting_dns(self) -> bool:
        return self._tunnel.waiting_dns

    def _new_video_locked(self) -> RemoteVideo | None:
        if self._driver_away or not self._video_enabled:
            return None
        return RemoteVideo(audio=self._audio_enabled)

    def set_driver_away(self, away: bool) -> None:
        """Suspend engineer media on a driver swap, keeping each browser paired."""
        with self._lock:
            if not self._engineer or self._driver_away == away or self._closed.is_set():
                return
            self._driver_away = away
            for device in self._devices.values():
                if away:
                    self._source.pits.revoke(device)
                # Each grant is single-use across driver changes. Even a join
                # still reading its HTTP body must never open the new sender.
                if device.video:
                    device.video.close()
                device.video = self._new_video_locked()

    def pit_device(self, number: int) -> object | None:
        """Opaque pairing identity, stable during a swap and unique on slot reuse."""
        with self._lock:
            device = self._devices.get(number)
            if not device or not self._engineer or not self._active():
                return None
            return device.identity

    def set_pits(self, number: int, enabled: bool, *, expected: object | None = None) -> bool:
        """Only the host can grant an already paired engineer access to F12."""
        with self._lock:
            device = self._devices.get(number)
            if (
                device is None
                or (expected is not None and device.identity is not expected)
                or not self._engineer
                or self._driver_away
                or not self._active()
            ):
                return False
            if not enabled:
                self._source.pits.revoke(device)
                return False
            return bool(self._source.pits.allow(device))

    def set_laps(self, number: int, enabled: bool, *, expected: object | None = None) -> bool:
        """Only the host can let an already paired engineer see the laps of the session.

        It is a permission to read, so both devices can have it, and it stays with a
        device through a driver swap: the laps themselves are not served meanwhile.
        """
        with self._lock:
            device = self._devices.get(number)
            if (
                device is None
                or (expected is not None and device.identity is not expected)
                or not self._engineer
                or not self._active()
            ):
                return False
            device.laps = bool(enabled)
            return device.laps

    def laps_allowed(self, number: int) -> bool:
        with self._lock:
            device = self._devices.get(number)
            return bool(device and device.laps)

    def pit_operator(self) -> int:
        with self._lock:
            for number, device in self._devices.items():
                if self._source.pits.grant(device):
                    return number
            return 0

    def set_camera(self, allow: bool, *, device: int = 1) -> None:
        """Only one remote spectator can operate the shared LFS camera at a time."""
        with self._lock:
            if allow is not True or self._engineer or not self._active():
                self._guest_camera = None
                self._operator = 0
            elif device in self._devices and self._operator != device:
                self._operator = device
                self._guest_camera = _CameraAccess()

    def _camera_locked(self, device: _Device | None = None) -> _CameraAccess | None:
        if device is not None and self._devices.get(self._operator) is not device:
            return None
        if self._guest_camera and not self._engineer and self._active():
            return self._guest_camera
        return None

    @property
    def camera_allowed(self) -> bool:
        with self._lock:
            return self._camera_locked() is not None

    @property
    def operator(self) -> int:
        with self._lock:
            return self._operator if self._camera_locked() else 0

    def set_camera_state(self, state: dict[str, Any]) -> None:
        with self._lock:
            camera = self._camera_locked()
            if not camera:
                return
            director = state.get("director")
            if not director:
                camera.publish({})
                return
            camera.publish(
                {
                    "director": {k: director[k] for k in _MANUAL_CAMERA_FIELDS if k in director},
                    "rows": state.get("rows", []),
                }
            )

    def take_camera_command(self, status: dict[str, Any]) -> dict[str, Any] | None:
        """Recheck the current LFS frame and invitation on Studio's own thread."""
        with self._lock:
            camera = self._camera_locked()
            return camera.take(status) if camera else None

    def discard_camera_command(self) -> None:
        with self._lock:
            if self._guest_camera:
                self._guest_camera.discard()

    @property
    def code_pending(self) -> bool:
        """Tell Studio a guest is waiting without displaying their secret."""
        with self._lock:
            now = time.monotonic()
            return any(until > now for _, until in self._requests.values())

    def approve(self, code: str) -> bool:
        """Only available in Studio. The browser never submits a code to guess."""
        with self._lock:
            self._expire_extra_locked()
            if (
                not self._slot
                or self._granted
                or not self._active()
                or not re.fullmatch("[0-9]{6}", code)
            ):
                return False
            now = time.monotonic()
            for ticket, (expected, until) in self._requests.items():
                if until > now and secrets.compare_digest(expected, code):
                    self._redeem_until = now + 30
                    self._granted = ticket
                    self._requests.clear()
                    return True
            return False

    def _pair(
        self, action: str, token: str, peer: str = "", check_id: str = ""
    ) -> tuple[int, dict[str, Any], str]:
        """A preview GET never reserves the link. Rotate the cookie on approval."""
        with self._lock:
            self._expire_extra_locked()
            if not self._active():
                return 403, {}, ""
            now = time.monotonic()
            if self._device_locked(token):
                # The cookie arrived, but the body containing "approved" did not.
                if action == "check":
                    return 200, {"approved": True}, ""
                return 403, {}, ""
            retryable = action == "check" and bool(
                re.fullmatch(r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}", check_id)
            )
            if retryable:
                for device in self._devices.values():
                    receipt = device.delivery
                    if (
                        receipt
                        and now < receipt.until
                        and receipt.peer == peer
                        and secrets.compare_digest(receipt.ticket, token)
                        and secrets.compare_digest(receipt.check_id, check_id)
                    ):
                        return 200, {"approved": True}, device.cookie
            if not self._slot:
                return 403, {}, ""
            if self._granted:
                if not secrets.compare_digest(self._granted, token):
                    return 403, {}, ""
                cookie = secrets.token_urlsafe(32)
                video = self._new_video_locked()
                device = self._devices[self._slot] = _Device(self._slot, cookie, video)
                if retryable:
                    device.delivery = _Delivery(
                        token, check_id, peer, min(now + 15, self._redeem_until)
                    )
                self._clear_invitation_locked()
                return 200, {"approved": True}, cookie
            self._requests = {k: v for k, v in self._requests.items() if v[1] > now}
            new_cookie = ""
            if token not in self._requests:
                if action == "check":
                    return 410, {}, ""
                if len(self._requests) >= _MAX_REQUESTS:
                    return 429, {}, ""
                used = {value[0] for value in self._requests.values()}
                code = f"{secrets.randbelow(1_000_000):06d}"
                while code in used:
                    code = f"{secrets.randbelow(1_000_000):06d}"
                token = new_cookie = secrets.token_urlsafe(32)
                self._requests[token] = code, min(now + _CODE_SECONDS, self._deadline)
            code, until = self._requests[token]
            return 200, {"code": code, "expires": math.ceil(until - now)}, new_cookie

    def status(self) -> tuple[str, str, bool]:
        """Get the invitation, a failure code and current browser activity."""
        if self._left.is_set():
            return "", "left", False
        if self._expired():
            return "", "expired", False
        if not self._active():
            return "", "closed", False
        url, error = self._tunnel.status()
        if error or not url:
            return "", error, False
        if not _ORIGIN.fullmatch(url):
            return "", "start", False
        with self._lock:
            if self._origin and url != self._origin:
                return "", "closed", False
            if not self._origin:
                self._deadline = time.monotonic() + _INVITE_SECONDS
                self._origin = url
            self._expire_extra_locked()
            since = time.monotonic() - 5
            return (
                url + self._prefix,
                "",
                any(d.last_request > since for d in self._devices.values()),
            )

    def _tick(self) -> None:
        with self._lock:
            now = time.monotonic()
            for device in self._devices.values():
                if device.delivery and now >= device.delivery.until:
                    device.delivery = None
            videos = [d.video for d in self._devices.values() if d.video]
        for video in videos:
            if self._active():
                video.expire()
            else:
                video.close()

    def close(self) -> None:
        with self._lock:
            if self._closed.is_set():
                return
            self._closed.set()
            self._clear_invitation_locked()
            self._operator = 0
            self._guest_camera = None
            devices, self._devices = self._devices, {}
        self._source.revoke_engineer(self._session)
        for device in devices.values():
            self._source.pits.revoke(device)
            if device.video:
                device.video.close()
        self._tunnel.close()
        self._server.shutdown()
        self._server.server_close()
        self._thread.join(timeout=1)

    def _handler(self) -> type[BaseHTTPRequestHandler]:
        share = self

        class Handler(_ObserverHandler):
            server_version = "Observer"
            sys_version = ""
            timeout = 5.0

            def log_message(self, format: str, *args: Any) -> None:
                # The URL is private even for failed requests.
                pass

            def _header(self, name: str) -> str:
                values = self.headers.get_all(name, [])
                return values[0] if len(values) == 1 else ""

            def _reply(
                self,
                status: int = 403,
                body: bytes = b"{}",
                kind: str = _JSON,
                *,
                cookie: str = "",
                camera: bool = False,
                pits: str = "",
                laps: bool = False,
                environment: str = "",
            ) -> None:
                body = self._document_headers(status, body, kind)
                self.send_header("Cache-Control", "private, no-store")
                if environment:
                    self.send_header("X-LFS-Environment", environment)
                if camera:
                    self.send_header("X-LFS-Camera", "1")
                if pits:
                    self.send_header("X-LFS-Pits", pits)
                if laps:
                    self.send_header("X-LFS-Laps", "1")
                self.send_header("Referrer-Policy", "no-referrer")
                self.send_header("X-Content-Type-Options", "nosniff")
                self.send_header("X-Frame-Options", "DENY")
                self.send_header(
                    "Permissions-Policy", "camera=(), microphone=(), display-capture=()"
                )
                self.send_header(
                    "Content-Security-Policy",
                    f"default-src 'self'; script-src 'nonce-{share._nonce}'; "
                    "style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; "
                    "base-uri 'none'; object-src 'none'; form-action 'none'; "
                    "img-src 'self' data: blob:; media-src 'self' blob:",
                )
                if cookie:
                    self.send_header(
                        "Set-Cookie", f"{_COOKIE}={cookie}; Secure; HttpOnly; Path=/; SameSite=Lax"
                    )
                self.end_headers()
                if self.command != "HEAD":
                    self.wfile.write(body)

            def _check(self) -> tuple[str, str, str, _Device | None, RemoteVideo | None] | None:
                origin = share._origin
                if (
                    not share._active()
                    or not origin
                    or self._header("Host") != origin.removeprefix("https://")
                    or self._header("X-Forwarded-Proto") != "https"
                    or (
                        ("Origin" in self.headers or self.command == "POST")
                        and self._header("Origin") != origin
                    )
                    or not self.path.startswith(share._prefix)
                ):
                    return None
                path = self.path[len(share._prefix) - 1 :]
                # Browsers omit Origin on same-origin GET. The camera client
                # sends only the origin as Referer, never the invitation path.
                if (
                    path == "/camera.json"
                    and "Origin" not in self.headers
                    and self._header("Referer") != origin + "/"
                ):
                    return None
                try:
                    peer = ip_address(self._header("CF-Connecting-IP"))
                    if not peer.is_global or peer.is_multicast:
                        return None
                    jar = SimpleCookie(self._header("Cookie"))
                    token = jar[_COOKIE].value if _COOKIE in jar else ""
                except (ValueError, CookieError):
                    return None
                if not token.isascii():
                    return None
                with share._lock:
                    device = share._device_locked(token)
                    if device:
                        # The rotated cookie has been acknowledged. The old
                        # ticket can no longer retrieve even its own response.
                        device.delivery = None
                    if not device and (self.command, path) not in (("GET", "/"), ("POST", "/pair")):
                        return None
                    return path, str(peer), token, device, device.video if device else None

            def do_GET(self) -> None:
                grant = self._check()
                if not grant:
                    self._reply()
                    return
                path, _, token, device, _ = grant
                if device is None:
                    with share._lock:
                        share._expire_extra_locked()
                        waiting = share._slot and (
                            not share._granted or secrets.compare_digest(share._granted, token)
                        )
                        full = len(share._devices) == 2
                    if waiting:
                        self._reply(200, share._welcome, _HTML)
                    else:
                        self._reply(403, device_notice(full), _HTML)
                elif path == "/":
                    self._reply(200, share._source.themed_page(share._page), _HTML)
                elif path == LAPS_PATH or path.startswith("/laps/"):
                    with share._lock:
                        allowed = (
                            share._engineer
                            and not share._driver_away
                            and device.laps
                            and share._devices.get(device.number) is device
                        )
                    if not allowed:
                        self._reply()
                        return
                    body = share._source.remote_document(share._session, path, laps=True)
                    # No such lap, or none yet: that is not the end of the invitation.
                    self._reply(404 if body is None else 200, body or b"{}")
                elif font := typeface(path):
                    self._reply(200, font, "font/ttf")
                elif path == "/circuit.webp":
                    image = share._source.circuit_image(share._session)
                    with share._lock:
                        current = share._devices.get(device.number) is device
                    if not current or not share._active():
                        self._reply()
                    elif image is None:
                        # A missing picture, a circuit change or a driver
                        # waiting for the grid must not revoke the invitation.
                        self._reply(404)
                    else:
                        self._reply(200, image[0], "image/webp", environment=image[1])
                elif path == HEADER_PATH:
                    header = share._source.header_image()
                    with share._lock:
                        current = share._devices.get(device.number) is device
                    if not current or not share._active():
                        self._reply()
                    elif header is None:
                        # No image is not the end of the invitation.
                        self._reply(404)
                    else:
                        self._reply(200, header, "image/png")
                elif path == "/camera.json":
                    with share._lock:
                        camera = share._camera_locked(device)
                        body = camera.document() if camera else None
                    if body is None:
                        self._reply()
                    else:
                        self._reply(200, body)
                else:
                    body = share._source.remote_document(share._session, path)
                    if body is None:
                        self._reply()
                        return
                    with share._lock:
                        current = share._devices.get(device.number) is device
                        if current and path == "/state.json":
                            device.last_request = time.monotonic()
                        control = path == "/state.json" and bool(share._camera_locked(device))
                    if not current:
                        self._reply()
                        return
                    grant_key = (
                        share._source.pits.grant(device)
                        if share._engineer and path == "/state.json"
                        else ""
                    )
                    reads_laps = (
                        share._engineer
                        and path == "/state.json"
                        and device.laps
                        and not share._driver_away
                    )
                    self._reply(200, body, camera=control, pits=grant_key, laps=reads_laps)

            def do_POST(self) -> None:
                grant = self._check()
                if not grant or not (
                    grant[0] in ("/pair", "/leave", "/camera", "/pits")
                    or (grant[0] == "/video" and share._video_enabled)
                ):
                    self._reply()
                    return
                path, peer, token, device, video = grant
                if path == "/video" and video is None:
                    # The paired browser can keep polling timing and join
                    # again with a fresh WebRTC offer when its driver returns.
                    self._reply(409)
                    return
                limit = _SIGNAL_LIMIT
                camera = None
                revision = -1
                expires = time.monotonic() + _CAMERA_TTL_S
                if path == "/pits":
                    limit = PIT_BODY_LIMIT
                    auth = self._header("Authorization")
                    if (
                        not device
                        or not share._engineer
                        or not share._source.pits.matches(device, auth)
                    ):
                        self._reply()
                        return
                if path == "/camera":
                    limit = _COMMAND_LIMIT
                    with share._lock:
                        camera = share._camera_locked(device)
                        if camera:
                            revision = camera.revision
                    if not camera:
                        self._reply()
                        return
                length = self._header("Content-Length")
                if (
                    "Transfer-Encoding" in self.headers
                    or "Content-Encoding" in self.headers
                    or self._header("Content-Type") != "application/json"
                    or not re.fullmatch(r"[0-9]{1,5}", length)
                    or not 1 <= int(length) <= limit
                ):
                    self._reply(400)
                    return
                try:
                    raw = self.rfile.read(int(length))
                    cmd = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_keys)
                except (ValueError, RecursionError):
                    self._reply(400)
                    return
                if len(raw) != int(length) or not isinstance(cmd, dict) or not share._active():
                    self._reply()
                    return
                if path == "/pair":
                    if set(cmd) != {"action"} or cmd["action"] not in ("request", "check"):
                        self._reply()
                        return
                    status, response, cookie = share._pair(
                        cmd["action"], token, peer, self._header("X-LFS-Check")
                    )
                    self._reply(status, _encode(response), cookie=cookie)
                    return
                with share._lock:
                    current_device = share._device_locked(token)
                if not device or device is not current_device:
                    self._reply()
                    return
                if path == "/pits":
                    result_code, values = share._source.pits.submit(
                        device, auth, cmd, share._active
                    )
                    self._reply(result_code, _encode(values))
                    return
                if camera:
                    if _command(cmd) is None or "plid" not in cmd:
                        self._reply(400)
                        return
                    with share._lock:
                        if camera is not share._camera_locked(device):
                            status = 403
                        else:
                            status = 200 if camera.queue(cmd, revision, expires) else 409
                    self._reply(status, b'{"ok":true}' if status == 200 else b"{}")
                    return
                if path == "/leave":
                    removed = cmd == {"action": "leave"} and share.disconnect(
                        device.number, expected=device
                    )
                    self._reply(200 if removed else 403)
                    return
                if video is None or cmd.get("action") not in ("join", "poll", "stop"):
                    self._reply()
                    return
                status, response = video.exchange(cmd, peer)
                with share._lock:
                    if share._devices.get(device.number) is not device:
                        status, response = 403, {}
                    elif video is not device.video:
                        status, response = 409, {}
                self._reply(status, _encode(response))

        return Handler
