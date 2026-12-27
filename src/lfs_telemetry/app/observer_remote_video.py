"""One optional, direct WebRTC viewer for an authenticated remote Observer.

The caller authenticates the link and Origin, supplies the verified HTTP
peer and calls expire periodically even if the viewer stops polling. The
link carries signalling only. This mode requires matching public IPv4
paths and UDP through both NATs. IPv6-only clients, a split VPN, blocked
STUN or restrictive NAT may prevent video. There is no relay fallback.

A viewer is told on which side the video failed: a refused offer is its
own, and a sender that ended by itself says why, once, to the viewer it
was for. Only a word of :data:`.observer_native.ENDINGS` travels.
"""

from __future__ import annotations

import secrets
import threading
import time
from http import HTTPStatus
from typing import Any

from .observer_native import ENDINGS, NativeSender
from .observer_signal import _TTL, _description, public_ipv4


class RemoteVideo:
    """Studio grants permission. Only one peer can watch until stop or expiry."""

    def __init__(self, audio: bool) -> None:
        self._audio = audio
        self._lock = threading.Lock()
        self._closed = False
        self._sender: NativeSender | None = None
        self._peer = ""
        self._token = ""
        self._expires = 0.0
        self._answered = False
        # The key and the address of the viewer whose sender ended by itself, and
        # why: told once, to that viewer, when it next asks.
        self._ended: tuple[str, str, str] | None = None

    def _release(self, *, ended: bool = False) -> None:
        if self._sender:
            if ended:
                # Before it is closed: one that is told to stop has no cause.
                why = self._sender.reason
                known = why if isinstance(why, str) and why in ENDINGS else ""
                self._ended = (self._token, self._peer, known)
            self._sender.close()
        self._sender = None
        self._peer = self._token = ""
        self._answered = False

    def close(self) -> None:
        """Permanently revoke the link's permission, including future joins."""
        with self._lock:
            self._closed = True
            self._release()

    def _expire(self, now: float) -> None:
        if self._sender and self._sender.status()[1]:
            self._release(ended=True)
        elif self._sender and now >= self._expires:
            self._release()

    def _gone(self, action: str, token: str, peer_ip: str) -> tuple[HTTPStatus, dict[str, Any]]:
        """What a viewer without a sender is told: why it ended, once, if it did so by itself."""
        ended = self._ended
        if (
            action == "poll"
            and ended is not None
            and peer_ip == ended[1]
            and secrets.compare_digest(token, ended[0])
        ):
            self._ended = None
            return HTTPStatus.CONFLICT, {"reason": ended[2]}
        return HTTPStatus.FORBIDDEN, {}

    def expire(self) -> None:
        with self._lock:
            self._expire(time.monotonic())

    @property
    def streaming(self) -> bool:
        """An answered, unexpired peer is receiving native game video."""
        with self._lock:
            return bool(
                self._answered
                and self._sender
                and time.monotonic() < self._expires
                and self._sender.streaming
            )

    def _matches(self, token: str, peer_ip: str) -> bool:
        return (
            self._sender is not None
            and peer_ip == self._peer
            and isinstance(token, str)
            and token.isascii()
            and secrets.compare_digest(token, self._token)
        )

    def exchange(self, cmd: dict[str, Any], peer_ip: str) -> tuple[HTTPStatus, dict[str, Any]]:
        with self._lock:
            now = time.monotonic()
            self._expire(now)
            if self._closed:
                return HTTPStatus.FORBIDDEN, {}
            if not public_ipv4(peer_ip):
                # The page came over IPv6 or through a relay: no address to check.
                return HTTPStatus.FORBIDDEN, {"reason": "guest"}
            if not isinstance(cmd, dict) or not all(
                isinstance(v, str) and v.isascii() for v in cmd.values()
            ):
                return HTTPStatus.BAD_REQUEST, {}
            action = cmd.get("action")
            if action == "join" and set(cmd) == {"action", "sdp"}:
                if self._sender:
                    return HTTPStatus.CONFLICT, {}
                if len(cmd["sdp"]) > 65536:
                    return HTTPStatus.REQUEST_ENTITY_TOO_LARGE, {}
                offer = _description(cmd["sdp"], peer_ip, offer=True, direct=True)
                if not offer:
                    # Above all, a browser that found no public address of its own,
                    # or another one than the page came from.
                    return HTTPStatus.BAD_REQUEST, {"reason": "guest"}
                self._ended = None
                token = secrets.token_urlsafe(32)
                sender = NativeSender(remote=True)
                try:
                    sender.start(offer, peer_ip, self._audio)
                except (RuntimeError, OSError):
                    sender.close()
                    return HTTPStatus.SERVICE_UNAVAILABLE, {}
                self._sender = sender
                self._token, self._peer = token, peer_ip
                self._expires = now + _TTL
                return HTTPStatus.OK, {"token": token}
            if action not in ("poll", "stop") or set(cmd) != {"action", "token"}:
                return HTTPStatus.BAD_REQUEST, {}
            if not self._sender or not self._matches(cmd["token"], peer_ip):
                return self._gone(action, cmd["token"], peer_ip)
            if action == "stop":
                self._release()
                return HTTPStatus.OK, {}
            self._expires = now + _TTL
            answer, failed = self._sender.status()
            if failed:
                self._release(ended=True)
                return self._gone(action, cmd["token"], peer_ip)
            if self._answered or not answer:
                return HTTPStatus.OK, {"sdp": None}
            safe = _description(answer, "", offer=False, direct=True)
            if not safe:
                # An answer without a public address of this PC.
                self._release()
                return HTTPStatus.CONFLICT, {"reason": "route"}
            self._answered = True
            return HTTPStatus.OK, {"sdp": safe}
