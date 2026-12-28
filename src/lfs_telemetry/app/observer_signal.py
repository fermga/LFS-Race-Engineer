"""Pair a local window or Studio's game-only sender with one viewer.

The HTTP server never relays frames. Browser peers must keep polling
and close their connection on loss of this grant. The caller holds the
Observer lock for each operation and revokes access on a mode change.
"""

from __future__ import annotations

import re
import secrets
from dataclasses import dataclass
from http import HTTPStatus
from ipaddress import IPv4Address
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from .observer_native import NativeSender

# Both ends of the video go by these: :mod:`.observer_peer` writes them into the page.
#: A viewer that has said nothing for so long is gone, seconds.
VIEWER_TTL_S = 12.0
#: How long a page that is loaded again can take its picture back.
RELOAD_TTL_S = 15.0
#: How long a connection that drops may take to come back by itself.
DISCONNECT_GRACE_S = 4.0
#: Tells each end the public address that the other one sees.
STUN_SERVER = "stun:stun.cloudflare.com:3478"

_DETACH_GRACE = 2.0
_CANDIDATE = re.compile(
    r"a=candidate:([a-z0-9+/]{1,32}) 1 udp (\d{1,10}) (\S+) (\d{1,5}) typ host(?: .*)?",
    re.IGNORECASE,
)
_DIRECT = re.compile(
    r"a=candidate:[a-z0-9+/]{1,32} 1 udp (\d{1,10}) ([0-9.]{7,15}) (\d{1,5}) "
    r"typ (host|srflx)(?: .*)?",
    re.IGNORECASE,
)
_DIRECTIONS = {"a=recvonly", "a=sendonly", "a=sendrecv", "a=inactive"}
_Reply = tuple[HTTPStatus, dict[str, str | bool | None]]


def public_ipv4(address: str) -> bool:
    """Only numeric, global unicast IPv4 can be matched against the HTTP peer."""
    try:
        ip = IPv4Address(address)
    except ValueError:
        return False
    return ip.is_global and not ip.is_multicast and str(ip) == address


def _direct_candidate(line: str, peer: str) -> str | None:
    match = _DIRECT.fullmatch(line)
    if not match:
        return None
    priority, host, port, kind = match.groups()
    if (peer and host != peer) or not public_ipv4(host):
        return None
    if not 1024 <= int(port) <= 65535 or not 1 <= int(priority) < 2**31:
        return None
    # Never disclose the base address, port, network id or the foundation
    # derived from the private interface. BUNDLE needs only one endpoint.
    kind = "srflx raddr 0.0.0.0 rport 0" if kind.lower() == "srflx" else "host"
    return f"a=candidate:1 1 udp {priority} {host} {port} typ {kind}"


def _description(sdp: str, address: str, *, offer: bool, direct: bool = False) -> str | None:
    """Keep only video and optional audio in the intended direction.

    Browser ICE candidates can contain local mDNS names and addresses for
    unrelated adapters. Keep LAN pairing on the HTTP interface as before.
    Direct Internet offers require an actual endpoint matching the verified
    peer. Direct answers may expose a single public address from Studio.
    Never resolve a supplied name or forward a relay.
    """
    lines: list[str] = []
    media: set[str] = set()
    direction = False
    kind = ""
    candidate = None
    if direct and offer and not public_ipv4(address):
        return None
    for line in sdp.splitlines():
        if not line.isprintable() or line[1:2] != "=" or line[0] not in "vostcmab":
            return None
        if direct:
            line = line.rstrip()
            if line.startswith("o="):
                origin = line.split()
                if len(origin) != 6 or not all(n.isdecimal() for n in origin[1:3]):
                    return None
                line = f"o=- {origin[1]} {origin[2]} IN IP4 0.0.0.0"
            elif line.startswith("s="):
                line = "s=-"
            elif line.lower().startswith("a=candidate:"):
                if not kind or candidate:
                    continue
                candidate = _direct_candidate(line, address)
                if candidate:
                    lines.append(candidate)
                continue
            elif line.partition(":")[0] in _DIRECTIONS and ":" in line:
                # Some SDP parsers treat a malformed direction with a colon
                # as another direction override.
                return None
            elif line.lower().startswith(("a=source-filter:", "a=alt:", "a=ice-lite")):
                continue
        if line.startswith("m="):
            fields = line[2:].split()
            if kind and not direction:
                return None
            if direct and kind and not candidate:
                return None
            if len(fields) < 4 or fields[2] != "UDP/TLS/RTP/SAVPF":
                return None
            kind = fields[0]
            if kind not in {"video", "audio"} or kind in media:
                return None
            media.add(kind)
            direction = False
            if direct:
                # ICE supplies the port. The default may be the private port.
                if not re.fullmatch(r"[0-9]{1,5}", fields[1]) or int(fields[1]) > 65535:
                    return None
                if kind == "video" and not int(fields[1]):
                    return None
                fields[1] = "9" if int(fields[1]) else "0"
                line = "m=" + " ".join(fields)
        elif line in _DIRECTIONS:
            # Firefox supplies a session-level sendrecv default. Discard
            # global defaults and require an explicit direction on every m-line.
            if not kind:
                continue
            if direction:
                return None
            if line != ("a=recvonly" if offer else "a=sendonly") and not (
                not offer and kind == "audio" and line == "a=inactive"
            ):
                return None
            direction = True
        elif line.startswith("c="):
            line = "c=IN IP4 0.0.0.0"
        elif line.lower().startswith(("a=rtcp:", "a=remote-candidates:")):
            continue
        elif line.lower().startswith("a=candidate:"):
            match = _CANDIDATE.fullmatch(line)
            if not match:
                continue
            foundation, priority, host, port = match.groups()
            if host != address and not host.lower().endswith(".local"):
                continue
            if not 1024 <= int(port) <= 65535:
                continue
            line = f"a=candidate:{foundation} 1 udp {priority} {address} {port} typ host"
        lines.append(line)
    if "video" not in media or not direction or lines[0] != "v=0" or (direct and not candidate):
        return None
    return "\r\n".join(lines) + "\r\n"


@dataclass
class _Pair:
    publisher: str
    code: str
    expires: float
    attempts: int = 0
    retry_at: float = 0
    viewer: str = ""
    route: tuple[str, str] | None = None
    viewer_expires: float = 0
    offer: str | None = None
    answer: str | None = None
    answered: bool = False
    insets: str = ""
    native: NativeSender | None = None
    audio: bool = False
    local_ip: str = ""
    invite_until: float = float("inf")

    def matches_viewer(self, token: str, peer: str, local: str) -> bool:
        return (
            self.route == (peer, local)
            and token.isascii()
            and secrets.compare_digest(token, self.viewer)
        )


@dataclass(slots=True)
class _Reload:
    """A spent native viewer key that can only authorize a fresh peer."""

    token: str
    route: tuple[str, str]
    local_ip: str
    audio: bool
    expires: float
    detached: bool


class VideoSignal:
    """A single use code and two distinct, short lived session keys."""

    def __init__(self) -> None:
        self._pair: _Pair | None = None
        self._reload: _Reload | None = None

    def open_game(self, native: NativeSender, audio: bool, local_ip: str, now: float) -> str:
        """Only Studio calls this. No game capture starts until a viewer redeems the code."""
        self.expire(now)
        if self._pair or self._reload:
            return ""
        code = f"{secrets.randbelow(1_000_000):06}"
        self._pair = _Pair("", code, now + 300, native=native, audio=audio, local_ip=local_ip)
        return code

    def game_status(self) -> tuple[bool, str]:
        if self._reload:
            return True, ""
        pair = self._pair
        return (True, pair.code) if pair and pair.native else (False, "")

    def game_streaming(self, now: float) -> bool:
        """Only native capture identifies the shared window as LFS."""
        pair = self._pair
        return bool(
            pair
            and pair.native
            and pair.viewer
            and pair.answered
            and now < pair.viewer_expires
            and pair.native.streaming
        )

    def close(self) -> None:
        self._reload = None
        pair, self._pair = self._pair, None
        if pair and pair.native:
            pair.native.close()

    def expire(self, now: float) -> None:
        if self._reload and now >= self._reload.expires:
            self._reload = None
        pair = self._pair
        if not pair:
            return
        if (
            now >= pair.expires
            or (not pair.viewer and now >= pair.invite_until)
            or (pair.viewer and now >= pair.viewer_expires)
        ):
            self.close()
        elif pair.native and pair.viewer and pair.native.status()[1]:
            # Closing the browser's peer can beat its pagehide POST. Revoke
            # the stream immediately, but allow that POST until the earlier
            # of the old heartbeat deadline and a brief grace period.
            if pair.answered:
                self._detach(pair, now, confirmed=False)
            else:
                self.close()

    def _detach(self, pair: _Pair, now: float, *, confirmed: bool) -> None:
        assert pair.native and pair.route and pair.answered
        self.close()
        expires = now + RELOAD_TTL_S if confirmed else min(pair.viewer_expires, now + _DETACH_GRACE)
        self._reload = _Reload(
            pair.viewer, pair.route, pair.local_ip, pair.audio, expires, confirmed
        )

    def _resume(self, cmd: dict[str, Any], peer: str, local: str, now: float) -> _Reply:
        saved = self._reload
        assert saved is not None
        if saved.route != (peer, local) or not secrets.compare_digest(
            saved.token, cmd.get("token", "")
        ):
            return HTTPStatus.FORBIDDEN, {}
        action = cmd.get("action")
        if action == "stop" and set(cmd) == {"action", "token"}:
            self.close()
            return HTTPStatus.OK, {}
        if action == "detach" and set(cmd) == {"action", "token"} and not saved.detached:
            saved.detached = True
            saved.expires = now + RELOAD_TTL_S
            return HTTPStatus.OK, {}
        if action != "resume":
            return HTTPStatus.FORBIDDEN, {}
        if set(cmd) != {"action", "token", "sdp"}:
            return HTTPStatus.BAD_REQUEST, {}
        if not saved.detached:
            return HTTPStatus.CONFLICT, {}
        return self._join(saved, cmd["sdp"], peer, local, now)

    def _join(self, pair: _Pair | _Reload, sdp: str, peer: str, local: str, now: float) -> _Reply:
        local_tab = peer == local == "127.0.0.1"
        source = (pair.local_ip or peer) if local_tab else peer
        offer = _description(sdp, source, offer=True)
        if not offer:
            return HTTPStatus.BAD_REQUEST, {}
        if isinstance(pair, _Reload):
            from .observer_native import NativeSender

            # A reload negotiates a fresh peer with the original permissions.
            pair = _Pair(
                "",
                "",
                float("inf"),
                native=NativeSender(),
                audio=pair.audio,
                local_ip=pair.local_ip,
            )
        self._pair, self._reload = pair, None
        pair.code = ""
        pair.viewer = secrets.token_urlsafe(32)
        pair.route = peer, local
        pair.viewer_expires = now + VIEWER_TTL_S
        if not pair.native:
            pair.offer = offer
            return HTTPStatus.OK, {"token": pair.viewer}
        # ICE uses the physical adapter even on the same PC. Only
        # the requesting browser's own route can be a destination.
        address = pair.local_ip if local_tab else local
        pair.expires = float("inf")
        try:
            pair.native.start(offer, address, pair.audio)
        except (RuntimeError, OSError):
            self.close()
            return HTTPStatus.SERVICE_UNAVAILABLE, {}
        return HTTPStatus.OK, {"token": pair.viewer, "resumable": True}

    def exchange(self, cmd: dict[str, Any], peer: str, local: str, now: float) -> _Reply:
        if not all(isinstance(v, str) and v.isascii() for v in cmd.values()):
            return HTTPStatus.BAD_REQUEST, {}
        self.expire(now)
        if self._reload:
            return self._resume(cmd, peer, local, now)
        pair = self._pair
        local_tab = peer == local == "127.0.0.1"
        action = cmd.get("action")
        if action == "start" and set(cmd) == {"action"}:
            if not local_tab:
                return HTTPStatus.FORBIDDEN, {}
            if pair:
                return HTTPStatus.CONFLICT, {}
            key = secrets.token_urlsafe(32)
            code = f"{secrets.randbelow(1_000_000):06}"
            self._pair = _Pair(key, code, now + VIEWER_TTL_S, invite_until=now + 300)
            return HTTPStatus.OK, {"token": key, "code": code}
        if not pair:
            return HTTPStatus.FORBIDDEN, {}
        if action == "join" and set(cmd) == {"action", "code", "sdp"}:
            if pair.viewer:
                return HTTPStatus.CONFLICT, {}
            if not (IPv4Address(peer).is_private and IPv4Address(local).is_private):
                return HTTPStatus.FORBIDDEN, {}
            if now >= pair.retry_at:
                pair.attempts, pair.retry_at = 0, now + 30
            if pair.attempts >= 5:
                return HTTPStatus.TOO_MANY_REQUESTS, {}
            if not secrets.compare_digest(pair.code, cmd["code"]):
                pair.attempts += 1
                return HTTPStatus.FORBIDDEN, {}
            return self._join(pair, cmd["sdp"], peer, local, now)
        token = cmd.get("token", "")
        publisher = not pair.native and local_tab and secrets.compare_digest(token, pair.publisher)
        if not publisher and not pair.matches_viewer(token, peer, local):
            return HTTPStatus.FORBIDDEN, {}
        if action in ("detach", "resume"):
            if not pair.native:
                return HTTPStatus.FORBIDDEN, {}
            if action == "resume":
                if set(cmd) != {"action", "token", "sdp"}:
                    return HTTPStatus.BAD_REQUEST, {}
                return HTTPStatus.CONFLICT, {}
            if set(cmd) != {"action", "token"}:
                return HTTPStatus.BAD_REQUEST, {}
            if not pair.answered:
                return HTTPStatus.FORBIDDEN, {}
            self._detach(pair, now, confirmed=True)
            return HTTPStatus.OK, {}
        if action == "answer" and set(cmd) == {"action", "token", "sdp"}:
            if not publisher:
                return HTTPStatus.FORBIDDEN, {}
            if not pair.route or pair.answered or pair.offer:
                return HTTPStatus.CONFLICT, {}
            answer = _description(cmd["sdp"], pair.route[1], offer=False)
            if not answer:
                return HTTPStatus.BAD_REQUEST, {}
            pair.answer, pair.answered = answer, True
            return HTTPStatus.OK, {}
        # Send only four proportions of the shared picture to the paired
        # viewer. It has no access to the local window geometry endpoint.
        if publisher and action == "poll" and set(cmd) == {"action", "token", "insets"}:
            insets = cmd["insets"]
            if not re.fullmatch(r"[0-9]{1,4}(?:,[0-9]{1,4}){3}", insets) or any(
                int(n) > 2500 for n in insets.split(",")
            ):
                return HTTPStatus.BAD_REQUEST, {}
            pair.insets = insets
        elif set(cmd) != {"action", "token"}:
            return HTTPStatus.BAD_REQUEST, {}
        if action == "stop":
            self.close()
            return HTTPStatus.OK, {}
        if action != "poll":
            return HTTPStatus.BAD_REQUEST, {}
        if publisher:
            pair.expires = now + VIEWER_TTL_S
            sdp, pair.offer = pair.offer, None
        else:
            pair.viewer_expires = now + VIEWER_TTL_S
            if pair.native and not pair.answered:
                answer, failed = pair.native.status()
                if failed:
                    self.close()
                    return HTTPStatus.CONFLICT, {}
                if answer:
                    address = pair.local_ip if local_tab else local
                    pair.answer = _description(answer, address, offer=False)
                    if not pair.answer:
                        self.close()
                        return HTTPStatus.CONFLICT, {}
                    pair.answered = True
            sdp, pair.answer = pair.answer, None
            if pair.insets:
                return HTTPStatus.OK, {"sdp": sdp, "insets": pair.insets}
        return HTTPStatus.OK, {"sdp": sdp}
