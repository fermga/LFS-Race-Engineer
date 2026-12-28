"""Observer invitations over loopback. Neither the tunnel nor the media sender runs."""

from __future__ import annotations

import http.client
import json
import re
from contextlib import ExitStack, closing
from http.cookies import SimpleCookie
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock
from urllib.parse import urlsplit

import pytest

from lfs_telemetry.app import observer_pit_access, observer_remote_video, observer_server
from lfs_telemetry.app import observer_remote as remote
from lfs_telemetry.app.observer_tunnel import TUNNEL_URL
from tests.test_observer_camera_access import (
    _AUTO,
    _CHOICE,
    _OFF,
    _REPLAY,
    _SEEK,
    _WATCH,
    _frame,
    _request,
)
from tests.test_observer_server import answer_to_a_late_body

_HOST = "observer-test.trycloudflare.com"
_ORIGIN = f"https://{_HOST}"
# These addresses occur only in simulated tunnel headers and SDP. All sockets are local.
_PEER = "8.8.8.8"
_OTHER = "1.1.1.1"
_TYPEFACES = ("Oxanium.ttf", "RaceEngineerDisplay.ttf", "RaceEngineerClock.ttf")
_REQUEST = {"action": "request"}
_CHECK = {"action": "check"}
_STATE = {"live": True, "me": None, "rows": [{"name": "Test Driver", "plid": 3}]}
_DRIVER = {**_STATE, "me": {"row": 0, "fuel": 0.72}}
_PEDALS = {"plid": 3, "throttle_pct": 35, "brake_pct": 0}
_OFFER = (
    "v=0\r\no=- 1 1 IN IP4 0.0.0.0\r\ns=-\r\nt=0 0\r\n"
    "m=video 9 UDP/TLS/RTP/SAVPF 96\r\nc=IN IP4 0.0.0.0\r\na=recvonly\r\n"
    f"a=candidate:1 1 udp 12345 {_PEER} 53123 typ host\r\n"
)
_JOIN = {"action": "join", "sdp": _OFFER}


def _cookie(headers):
    jar = SimpleCookie(headers["set-cookie"])
    item = jar["__Host-Observer"]
    assert item["httponly"] and item["secure"] and not item["domain"]
    assert item["path"] == "/" and item["samesite"].lower() in {"lax", "strict"}
    assert re.fullmatch(r"[a-zA-Z0-9_-]{32,}", item.value)
    return f"{item.key}={item.value}"


class _Invitation:
    def __init__(self, source, share, port, tunnel, sender, now):
        self.source = source
        self.share = share
        self.port = port
        self.tunnel = tunnel
        self.sender = sender
        self.now = now
        self.url, error, active = share.status()
        assert not error and not active
        assert share._server.server_address == ("127.0.0.1", port)
        assert self.url.startswith(_ORIGIN + "/")
        self.path = urlsplit(self.url).path
        assert re.fullmatch(r"/[a-zA-Z0-9_-]{32,}/", self.path)

    def call(self, endpoint="", command=None, *, cookie="", headers=None):
        values = {"Host": _HOST, "X-Forwarded-Proto": "https", "CF-Connecting-IP": _PEER}
        body = None
        if command is not None:
            values.update({"Content-Type": "application/json", "Origin": _ORIGIN})
            body = command if isinstance(command, bytes) else json.dumps(command)
        if cookie:
            values["Cookie"] = cookie
        for key, value in (headers or {}).items():
            if value is None:
                values.pop(key, None)
            else:
                values[key] = value
        path = endpoint if endpoint.startswith("/") else self.path + endpoint
        connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=3)
        try:
            connection.request("GET" if body is None else "POST", path, body, values)
            response = connection.getresponse()
            result = {k.lower(): v for k, v in response.getheaders()}
            assert "no-store" in result["cache-control"]
            assert "access-control-allow-origin" not in result
            assert result["referrer-policy"] == "no-referrer"
            return response.status, result, response.read()
        finally:
            connection.close()

    def request_code(self, expires=120):
        status, headers, body = self.call("pair", _REQUEST)
        assert status == 200
        code = json.loads(body)["code"]
        assert re.fullmatch(r"[0-9]{6}", code)
        assert json.loads(body) == {"code": code, "expires": expires}
        return _cookie(headers), code

    def redeem(self, ticket):
        status, headers, body = self.call("pair", _CHECK, cookie=ticket)
        assert status == 200 and json.loads(body) == {"approved": True}
        cookie = _cookie(headers)
        assert ticket != cookie
        return cookie

    def approve(self):
        ticket, code = self.request_code()
        assert self.share.approve(code)
        return self.redeem(ticket)

    def page(self, cookie=""):
        status, headers, body = self.call(cookie=cookie)
        assert status == 200 and headers["content-type"].startswith("text/html")
        assert headers["x-frame-options"] == "DENY"
        assert "display-capture=()" in headers["permissions-policy"]
        csp = headers["content-security-policy"]
        assert "frame-ancestors 'none'" in csp and "form-action 'none'" in csp
        page = body.decode()
        nonce = re.search(r"script-src 'nonce-([^']+)'", csp)[1]
        assert len(nonce) >= 24 and page.count(f'<script nonce="{nonce}">') == 1
        return page


@pytest.fixture
def invite(monkeypatch):
    # Patch module clocks, never the application's shared time module or socket timeouts.
    now = Mock(return_value=1000.0)
    clock = SimpleNamespace(monotonic=now, monotonic_ns=lambda: int(now() * 1e9))
    for module in (remote, observer_remote_video, observer_server):
        monkeypatch.setattr(module, "time", clock)
    tunnel = Mock()
    tunnel.status.return_value = (_ORIGIN, "")
    factory = Mock(return_value=tunnel)
    monkeypatch.setattr(remote, "EngineerTunnel", factory)
    sender = Mock()
    sender.status.return_value = (None, False)
    monkeypatch.setattr(observer_remote_video, "NativeSender", Mock(return_value=sender))
    with ExitStack() as cleanup:
        source = observer_server.ObserverServer()
        source.start(0)
        cleanup.callback(source.stop)

        def create(*, engineer=False, video=False, audio=False):
            source.set_state(_DRIVER if engineer else _STATE)
            share = remote.RemoteShare(
                source, Path("mock-tunnel"), engineer=engineer, video=video, audio=audio
            )
            cleanup.callback(share.close)
            tunnel.start.assert_called_once_with()
            return _Invitation(source, share, factory.call_args.args[1], tunnel, sender, now)

        yield create


@pytest.mark.parametrize("cut", ["cookie", "body", "expired", "revoked"])
def test_retry_of_an_interrupted_approval_is_short_lived_and_bound_to_one_page(invite, cut):
    room = invite()
    first = room.approve()
    assert room.share.add_device()
    ticket, code = room.request_code()
    assert room.share.approve(code)
    headers = {"X-LFS-Check": "ff75afbb-dbc7-4e06-bcbc-ed5e102fc9c8"}

    def check(token=ticket, **extra):
        return room.call("pair", _CHECK, cookie=token, headers={**headers, **extra})

    status, original, _ = check()
    assert status == 200
    cookie = _cookie(original)
    assert room.call("state.json", cookie=ticket)[0] == 403
    assert check(**{"CF-Connecting-IP": _OTHER})[0] == 403
    assert check(**{"X-LFS-Check": "de63a032-3ebd-407d-ac3d-ecbe33d0da8d"})[0] == 403
    assert room.call("pair", _CHECK, cookie=ticket)[0] == 403
    if cut == "expired":
        room.now.return_value += 15
    elif cut == "revoked":
        assert room.share.disconnect(2)
    elif cut == "body":
        status, response, body = check(cookie)
        assert status == 200 and json.loads(body) == {"approved": True}
        assert "set-cookie" not in response
    else:
        room.now.return_value += 10
        status, response, body = check()
        assert status == 200 and json.loads(body) == {"approved": True}
        assert _cookie(response) == cookie
        assert room.call("state.json", cookie=cookie)[0] == 200
    assert check()[0] == 403
    assert room.call("state.json", cookie=first)[0] == 200


def test_a_reused_connection_checks_the_device_on_each_timing_request(invite):
    room = invite()
    first = room.approve()
    assert room.share.add_device()
    second = room.approve()
    headers = {"Host": _HOST, "X-Forwarded-Proto": "https", "CF-Connecting-IP": _PEER}
    with closing(http.client.HTTPConnection("127.0.0.1", room.port, timeout=3)) as client:
        client.connect()
        connection = client.sock
        for cookie in (first, second):
            client.request("GET", room.path + "state.json", headers={**headers, "Cookie": cookie})
            reply = client.getresponse()
            assert reply.status == 200 and json.loads(reply.read()) == _STATE
            assert client.sock is connection
        assert room.share.disconnect(2)
        client.request("GET", room.path + "state.json", headers={**headers, "Cookie": second})
        denied = client.getresponse()
        assert denied.status == 403 and denied.will_close
        assert json.loads(denied.read()) == {}
    assert room.call("state.json", cookie=first)[0] == 200


def test_previews_and_two_guests_only_the_one_approved_in_studio_gets_timing(invite):
    room = invite(engineer=True, audio=True)
    for _ in range(3):
        page = room.page()
        assert "Solicitar acceso" in page and "Request access" in page
        assert "state.json" not in page and "Test Driver" not in page
    assert room.call("pair", _CHECK)[0] == 410
    first, a = room.request_code()
    second, b = room.request_code()
    assert a != b and first != second and not room.share.approved
    for cmd in (_REQUEST, _CHECK):
        status, _, reply = room.call("pair", cmd, cookie=first)
        assert status == 200 and json.loads(reply) == {"code": a, "expires": 120}
    for path in ("state.json", "events.json", "track.json", "strings.json", *_TYPEFACES):
        assert room.call(path, cookie=second)[0] == 403
    for action in ("request", "check", "approve"):
        assert room.call("pair", {"action": action, "code": b}, cookie=second)[0] == 403
    assert not room.share.approved and not room.share.approve(b + "0")
    assert room.share.approve(b) and not room.share.approve(a)
    assert room.call("pair", _CHECK, cookie=first)[0] == 403
    cookie = room.redeem(second)
    for stale in ("", first, second):
        assert room.call(cookie=stale)[0] == 403
        assert room.call("state.json", cookie=stale)[0] == 403
    page = room.page(cookie)
    assert all(f"'./{name}'" in page for name in _TYPEFACES) and "Solicitar acceso" not in page
    flags = json.loads(re.search(r"globalThis.LFS_REMOTE = (.*?);", page)[1])
    assert flags["engineer"] and not flags["audio"] and not flags["video"]
    assert room.call("pair", _REQUEST, cookie=cookie)[0] == 403
    assert room.call("video", _JOIN, cookie=cookie)[0] == 403
    room.sender.start.assert_not_called()
    assert not room.share.status()[2]
    assert json.loads(room.call("state.json", cookie=cookie)[2]) == _DRIVER
    assert room.share.status() == (room.url, "", True)
    room.now.return_value += 6
    assert room.share.status() == (room.url, "", False)


def test_tunnel_headers_origin_prefix_and_pair_document_are_checked(invite):
    room = invite()
    for path in ("/", "/pair", "/wrong/" + room.path, room.path.rstrip("/")):
        assert room.call(path)[0] == 403
    for headers in (
        {"Host": "localhost"},
        {"Host": _HOST + ".invalid"},
        {"X-Forwarded-Proto": "http"},
        {"X-Forwarded-Proto": None},
        {"Origin": "null"},
        {"Origin": "https://another.trycloudflare.com"},
        {"CF-Connecting-IP": None},
        {"CF-Connecting-IP": "bad"},
        {"CF-Connecting-IP": "127.0.0.1"},
        {"CF-Connecting-IP": "10.0.0.1"},
        {"CF-Connecting-IP": "224.1.2.3"},
        {"CF-Connecting-IP": "::1"},
        {"cf-connecting-ip": _OTHER},  # Ambiguous duplicate header.
    ):
        assert room.call(headers=headers)[0] == 403
        assert room.call("pair", _REQUEST, headers=headers)[0] == 403
    assert room.call("pair", _REQUEST, headers={"Origin": None})[0] == 403
    assert room.call("pair", _REQUEST, headers={"origin": _ORIGIN})[0] == 403
    # The same answers as on the network at home: see test_observer_camera_access.py.
    assert room.call("pair", _REQUEST, headers={"Content-Type": "text/plain"})[0] == 415
    assert room.call("pair", b" " * 65537)[0] == 413
    for raw in (b"!", b"[]", b"", b'{"action":"request","action":"check"}'):
        assert room.call("pair", raw)[0] == 400
    cookie = room.approve()
    assert room.call("state.json", cookie=cookie, headers={"Origin": "null"})[0] == 403


@pytest.mark.parametrize("name, taken", [("a", True), ("a1-b", True), ("a-", False)])
def test_the_invitation_takes_the_addresses_that_the_tunnel_takes(invite, name, taken):
    """Each had a rule of its own: an address that one of them took could fail in the other."""
    room = invite()
    room.share._origin = ""  # as before the tunnel had one
    url = f"https://{name}.trycloudflare.com"
    room.tunnel.status.return_value = (url, "")
    assert bool(TUNNEL_URL.fullmatch(url)) == taken
    assert room.share.status() == ((url + room.path, "", False) if taken else ("", "start", False))


def test_a_refused_guest_reads_the_answer_when_the_body_arrives_late(invite):
    """The tunnel can deliver the head and the body of a request apart."""
    room = invite()
    head = (
        f"POST {room.path}pair HTTP/1.1\r\nHost: {_HOST}.invalid\r\nOrigin: {_ORIGIN}\r\n"
        "Content-Type: application/json\r\nContent-Length: 20\r\n\r\n"
    )
    answer = answer_to_a_late_body(room.port, head, b'{"action":"request"}')
    assert answer.startswith(b"HTTP/1.1 403 ") and answer.endswith(b"{}")


def test_remote_access_defaults_to_read_only_even_with_a_valid_local_camera_grant(invite):
    room = invite()
    source = room.source
    source.set_strings({"lang": "es"})
    source.set_track({"track": "BL1"})
    rev = source.set_events([{"kind": "pit"}])
    secret = source.enable_camera()
    source.set_camera_state(_frame())
    assert _request(source, secret)[0] == 200
    cookie = room.approve()
    for path, expected in {
        "state.json": _STATE,
        "track.json": {"track": "BL1"},
        "strings.json": {"lang": "es"},
        "events.json": {"revision": rev, "events": [{"kind": "pit"}]},
    }.items():
        status, _, body = room.call(path, cookie=cookie)
        assert status == 200 and json.loads(body) == expected
    for name in _TYPEFACES:
        status, headers, body = room.call(name, cookie=cookie)
        assert status == 200 and headers["content-type"] == "font/ttf" and body
    auth = {"Authorization": "Bearer " + secret}
    for path in (
        "camera",
        "camera.json",
        "video",
        "video.json",
        "window.json",
        "pair",
        "state.json?x",
        "index.html",
        # Next to the typefaces and above them: no other file of the program.
        "OFL.txt",
        "../docs/MANUAL.en.md",
    ):
        assert room.call(path, cookie=cookie, headers=auth)[0] == 403
    for path in ("camera", "state.json", "window.json", "pair", "video"):
        assert room.call(path, _CHOICE, cookie=cookie, headers=auth)[0] == 403
    assert source.take_camera_command() is None
    assert secret not in room.page(cookie)


def test_read_only_video_guests_can_identify_the_car_without_camera_access(invite):
    room = invite(video=True)
    cookie = room.approve()
    rows = [
        {"plid": 3, "name": "Red", "name_runs": [[1, "Red"]]},
        {"plid": 4, "name": "Blue", "name_runs": [[4, "Blue"]]},
    ]
    for plid in (3, 4, None):
        state = {**_STATE, "rows": rows, "session": {"on_air": plid} if plid else {}}
        room.source.set_state(state)
        status, headers, body = room.call("state.json", cookie=cookie)
        assert status == 200 and "x-lfs-camera" not in headers
        assert json.loads(body) == state
        assert room.call("camera.json", cookie=cookie)[0] == 403
        assert room.call("camera", _CHOICE, cookie=cookie)[0] == 403


def test_only_the_paired_spectator_can_use_a_separate_manual_camera_grant(invite):
    room = invite()
    share = room.share
    origin = {"Origin": _ORIGIN}
    assert not share.camera_allowed
    share.set_camera(True)
    assert not share.camera_allowed  # No browser has been approved yet.
    ticket, code = room.request_code()
    assert share.approve(code)
    assert room.call("camera.json", cookie=ticket, headers=origin)[0] == 403
    assert room.call("camera", _CHOICE, cookie=ticket)[0] == 403
    cookie = room.redeem(ticket)
    share.set_camera(True)
    assert share.camera_allowed
    assert room.call("state.json", cookie=cookie)[1]["x-lfs-camera"] == "1"
    assert "x-lfs-camera" not in room.call("strings.json", cookie=cookie)[1]
    assert json.loads(room.call("camera.json", cookie=cookie, headers=origin)[2]) == _OFF
    frame = _frame()
    share.set_camera_state({**frame, "replay": _REPLAY, "skins": True})
    for bad in ("", ticket):
        assert room.call("camera.json", cookie=bad, headers=origin)[0] == 403
        assert room.call("camera", _CHOICE, cookie=bad)[0] == 403
    for headers in (
        {},
        {"Referer": "https://wrong.example/"},
        {"Origin": "null"},
        {"Origin": "https://other.trycloudflare.com", "Referer": _ORIGIN + "/"},
    ):
        assert room.call("camera.json", cookie=cookie, headers=headers)[0] == 403
    for headers in ({"Origin": None, "Referer": _ORIGIN + "/"}, {"Origin": "null"}):
        assert room.call("camera", _CHOICE, cookie=cookie, headers=headers)[0] == 403
    for headers in (origin, {"Referer": _ORIGIN + "/"}):
        status, _, body = room.call("camera.json", cookie=cookie, headers=headers)
        assert status == 200
        assert set(json.loads(body)) == {"director", "rows"}
        assert "auto" not in json.loads(body)["director"]
        assert json.loads(body)["director"]["suggestions"] == frame["director"]["suggestions"]
    secret = room.source.enable_camera()
    room.source.set_camera_state(frame)
    assert _request(room.source, secret, _CHOICE)[0] == 200
    status, _, body = room.call("camera", _WATCH, cookie=cookie)
    assert status == 200 and json.loads(body) == {"ok": True}
    assert share.take_camera_command(frame["director"]) == _WATCH
    assert share.take_camera_command(frame["director"]) is None
    assert room.source.take_camera_command() == _CHOICE
    room.source.disable_camera()
    for view in (0, 1, 2, 3, 255):
        command = {**_CHOICE, "view": view}
        assert room.call("camera", command, cookie=cookie)[0] == 200
        assert share.take_camera_command(frame["director"]) == command
    assert room.call("camera", _CHOICE, cookie=cookie)[0] == 200
    share.set_camera(False)
    assert not share.camera_allowed
    assert "x-lfs-camera" not in room.call("state.json", cookie=cookie)[1]
    assert room.call("camera.json", cookie=cookie, headers=origin)[0] == 403
    assert room.call("camera", _CHOICE, cookie=cookie)[0] == 403
    share.set_camera(True)
    assert share.take_camera_command(frame["director"]) is None
    assert room.call("camera", _CHOICE, cookie=cookie)[0] == 409


def test_engineer_never_receives_camera_even_if_studio_requests_it(invite):
    room = invite(engineer=True)
    cookie = room.approve()
    room.share.set_camera(True)
    room.share.set_camera_state(_frame())
    assert not room.share.camera_allowed
    assert "x-lfs-camera" not in room.call("state.json", cookie=cookie)[1]
    assert room.call("camera.json", cookie=cookie, headers={"Origin": _ORIGIN})[0] == 403
    assert room.call("camera", _CHOICE, cookie=cookie)[0] == 403
    assert room.share.take_camera_command(_frame()["director"]) is None


def test_remote_camera_only_accepts_current_manual_choices_and_live_suggestions(invite):
    room = invite()
    cookie = room.approve()
    share = room.share
    share.set_camera(True)
    frame = _frame()
    share.set_camera_state({**frame, "replay": _REPLAY})
    for command in (
        _AUTO,
        {**_AUTO, "auto": False},
        {"token": 7, "hud": "damage"},
        _SEEK,
        {"action": "skins"},
        {**_CHOICE, "skins": True},
        {**_CHOICE, "view": 4},
        {**_CHOICE, "token": True},
        {**_CHOICE, "plid": 0},
        {**_WATCH, "suggestion": False},
        b'{"token":7,"token":7,"view":2,"plid":3}',
    ):
        assert room.call("camera", command, cookie=cookie)[0] == 400
    assert room.call("camera", b" " * 513, cookie=cookie)[0] == 413
    for command in (
        {**_CHOICE, "token": 6},
        {**_CHOICE, "plid": 99},
        {**_WATCH, "plid": 4},
        {**_WATCH, "suggestion": 10},
    ):
        assert room.call("camera", command, cookie=cookie)[0] == 409
    assert share.take_camera_command(frame["director"]) is None
    assert room.call("camera", _WATCH, cookie=cookie)[0] == 200
    assert share.take_camera_command({**frame["director"], "suggestions": []}) is None
    assert room.call("camera", _CHOICE, cookie=cookie)[0] == 200
    share.discard_camera_command()
    assert share.take_camera_command(frame["director"]) is None
    assert room.call("camera", _CHOICE, cookie=cookie)[0] == 200
    room.now.return_value += 0.5
    assert share.take_camera_command(frame["director"]) is None
    assert room.call("camera", _CHOICE, cookie=cookie)[0] == 409
    assert (
        json.loads(room.call("camera.json", cookie=cookie, headers={"Origin": _ORIGIN})[2]) == _OFF
    )
    share.set_camera_state(frame)
    assert room.call("camera", _CHOICE, cookie=cookie)[0] == 200
    room.source.set_state(_DRIVER)
    assert not share.camera_allowed
    assert share.take_camera_command(frame["director"]) is None
    assert room.call("camera", _CHOICE, cookie=cookie)[0] == 403


def test_regrant_while_reading_a_remote_camera_body_rejects_the_original_request(
    invite, monkeypatch
):
    room = invite()
    cookie = room.approve()
    room.share.set_camera(True)
    room.share.set_camera_state(_frame())
    unique = observer_server._unique_keys

    def replace_grant(pairs):
        room.share.set_camera(False)
        room.share.set_camera(True)
        room.share.set_camera_state(_frame())
        return unique(pairs)

    monkeypatch.setattr(observer_server, "_unique_keys", replace_grant)
    assert room.call("camera", _CHOICE, cookie=cookie)[0] == 403
    assert room.share.take_camera_command(_frame()["director"]) is None


def test_codes_expire_after_two_minutes_and_the_waiting_room_is_bounded(invite):
    room = invite()
    tickets = [room.request_code() for _ in range(6)]
    assert len({code for _, code in tickets}) == 6
    assert room.call("pair", _REQUEST)[0] == 429
    ticket, code = tickets[0]
    room.now.return_value += 119
    assert json.loads(room.call("pair", _CHECK, cookie=ticket)[2]) == {"code": code, "expires": 1}
    room.now.return_value += 1
    assert not room.share.approve(code)
    assert room.call("pair", _CHECK, cookie=ticket)[0] == 410
    room.request_code()
    room.now.return_value += 473
    ticket, code = room.request_code(expires=7)
    room.now.return_value += 7
    assert room.share.status() == ("", "expired", False)
    assert not room.share.approve(code)
    assert room.call("pair", _CHECK, cookie=ticket)[0] == 403


@pytest.mark.parametrize("delay", [29, 30])
def test_approval_gives_thirty_seconds_to_redeem_then_the_grant_survives_the_invitation(
    invite, delay
):
    room = invite()
    room.now.return_value += 599
    ticket, code = room.request_code(expires=1)
    assert room.share.approve(code)
    room.now.return_value += delay
    if delay == 30:
        assert room.share.status() == ("", "expired", False)
        assert room.call("pair", _CHECK, cookie=ticket)[0] == 403
    else:
        cookie = room.redeem(ticket)
        room.now.return_value += 1200
        assert room.call("state.json", cookie=cookie)[0] == 200


@pytest.mark.parametrize("engineer", [False, True])
def test_video_tokens_cannot_grant_spectator_pedals(invite, engineer):
    room = invite(engineer=engineer, video=True, audio=True)
    assert room.call("video", _JOIN)[0] == 403
    cookie = room.approve()
    status, _, body = room.call("video", _JOIN, cookie=cookie)
    assert status == 200
    token = json.loads(body)["token"]
    room.sender.start.assert_called_once_with(_OFFER, _PEER, True)
    poll = {"action": "poll", "token": token}
    assert room.call("video", poll, cookie=cookie, headers={"Origin": None})[0] == 403
    assert room.call("video", poll, cookie=cookie, headers={"CF-Connecting-IP": _OTHER})[0] == 403
    assert json.loads(room.call("video", poll, cookie=cookie)[2]) == {"sdp": None}
    for action in ("answer", "start", "camera"):
        assert room.call("video", {"action": action}, cookie=cookie)[0] == 403
    state = _DRIVER if engineer else _STATE
    room.source.set_state({**state, "camera_pedals": _PEDALS})

    def timing(key, peer=_PEER):
        status, _, raw = room.call(
            "state.json", cookie=cookie, headers={"X-LFS-Pedals": key, "CF-Connecting-IP": peer}
        )
        assert status == 200
        return json.loads(raw)

    for key in ("local", "invalid", ""):
        assert timing(key) == state
    assert timing(token, _OTHER) == state
    assert timing(token) == state
    room.sender.streaming = True
    assert not room.share.spectator_streaming
    room.sender.status.return_value = (_OFFER.replace("recvonly", "sendonly"), False)
    assert room.call("video", poll, cookie=cookie)[0] == 200
    assert room.share.spectator_streaming is not engineer
    assert room.call("video", {"action": "stop", "token": token}, cookie=cookie)[0] == 200
    assert not room.share.spectator_streaming
    room.sender.close.assert_called_once_with()
    assert timing(token) == state


@pytest.mark.parametrize("change", ["mode", "restart"])
def test_mode_driver_consent_and_server_restart_permanently_revoke_the_grant(invite, change):
    engineer = change == "restart"
    room = invite(engineer=engineer, video=True)
    cookie = room.approve()
    assert room.call("video", _JOIN, cookie=cookie)[0] == 200
    if change == "mode":
        room.source.set_state(_DRIVER)
    else:
        room.source.stop()
        room.source.start(0)
    room.source.set_state(_DRIVER if engineer else _STATE)
    room.share._tick()
    room.sender.close.assert_called_once_with()
    assert room.share.status() == ("", "closed", False)
    assert room.call("state.json", cookie=cookie)[0] == 403
    assert room.call("video", _JOIN, cookie=cookie)[0] == 403


def test_restart_keeps_video_and_cookie_but_withholds_all_previous_readings(invite):
    room = invite(engineer=True, video=True)
    cookie = room.approve()
    assert room.call("video", _JOIN, cookie=cookie)[0] == 200
    room.source.set_track({"old": True})
    room.source.set_events([{"old": True}])
    for frame in ({**_DRIVER, "live": False}, _STATE):
        room.source.set_state(frame)
        room.share._tick()
        state = json.loads(room.call("state.json", cookie=cookie)[2])
        assert state["session"]["waiting_driver"] and not state["rows"] and not state["me"]
        assert not json.loads(room.call("track.json", cookie=cookie)[2])
        assert not json.loads(room.call("events.json", cookie=cookie)[2])["events"]
        room.sender.close.assert_not_called()
    room.source.set_state(_DRIVER)
    assert json.loads(room.call("state.json", cookie=cookie)[2]) == _DRIVER
    room.sender.close.assert_not_called()


@pytest.mark.parametrize("engineer", [False, True])
def test_only_the_paired_guest_can_end_the_link(invite, engineer):
    room = invite(engineer=engineer, video=True)
    leave = {"action": "leave"}
    assert room.call("leave", leave)[0] == 403
    cookie = room.approve()
    room.share.set_camera(True)
    if not engineer:
        room.share.set_camera_state(_frame())
        assert room.call("camera", _CHOICE, cookie=cookie)[0] == 200
    assert room.call("video", _JOIN, cookie=cookie)[0] == 200
    assert room.call("leave", leave, cookie=cookie, headers={"Origin": None})[0] == 403
    assert room.call("leave", {"action": "join"}, cookie=cookie)[0] == 403
    assert room.call("leave", leave, cookie=cookie)[0] == 200
    assert not room.share.camera_allowed
    assert room.share.take_camera_command(_frame()["director"]) is None
    room.sender.close.assert_called_once_with()
    assert room.share.status() == ("", "left", False)
    assert room.call("state.json", cookie=cookie)[0] == 403
    assert room.call("video", _JOIN, cookie=cookie)[0] == 403


@pytest.mark.parametrize("outcome", [("", "closed"), ("https://changed.trycloudflare.com", "")])
def test_a_failed_or_changed_tunnel_releases_media_and_revokes_the_invitation(invite, outcome):
    room = invite(video=True)
    cookie = room.approve()
    assert room.call("video", _JOIN, cookie=cookie)[0] == 200
    room.tunnel.status.return_value = outcome
    room.share._tick()
    room.sender.close.assert_called_once_with()
    assert room.share.status() == ("", "closed", False)
    assert room.call("state.json", cookie=cookie)[0] == 403
    assert room.call("video", _JOIN, cookie=cookie)[0] == 403


def test_lan_consent_never_grants_remote_access(monkeypatch):
    # Exercise LAN mode without ever binding a network interface.
    real_server = observer_server._Server
    monkeypatch.setattr(
        observer_server,
        "_Server",
        lambda address, handler: real_server(("127.0.0.1", address[1]), handler),
    )
    tunnel = Mock()
    monkeypatch.setattr(remote, "EngineerTunnel", tunnel)
    source = observer_server.ObserverServer()
    source.start(0, lan=True)
    try:
        source.set_state(_STATE)
        assert source.on_lan() and source.enable_camera()
        with pytest.raises(ValueError, match="No matching"):
            remote.RemoteShare(source, Path("unused"), engineer=False, video=False, audio=False)
        tunnel.assert_not_called()
    finally:
        source.stop()


def _two_devices(room):
    first = room.approve()
    assert room.share.add_device()
    second = room.approve()
    assert second != first
    return first, second


def test_driver_swap_stops_both_senders_but_keeps_timing_and_browser_approval(invite, monkeypatch):
    room = invite(engineer=True, video=True, audio=True)
    cookies = _two_devices(room)
    senders = [Mock() for _ in range(4)]
    for sender in senders:
        sender.status.return_value = (None, False)
    factory = Mock(side_effect=senders)
    monkeypatch.setattr(observer_remote_video, "NativeSender", factory)

    def join(cookie):
        status, _, body = room.call("video", _JOIN, cookie=cookie)
        assert status == 200
        return json.loads(body)["token"]

    tokens = [join(cookie) for cookie in cookies]
    # One device is already watching, the other is still negotiating.
    senders[0].status.return_value = (_OFFER.replace("recvonly", "sendonly"), False)
    poll = {"action": "poll", "token": tokens[0]}
    assert json.loads(room.call("video", poll, cookie=cookies[0])[2])["sdp"]
    room.share.set_driver_away(True)
    room.share.set_driver_away(True)
    for sender in senders[:2]:
        sender.start.assert_called_once_with(_OFFER, _PEER, True)
        sender.close.assert_called_once_with()
    assert room.call("video", _JOIN)[0] == 403
    for cookie, token in zip(cookies, tokens, strict=True):
        for cmd in (_JOIN, {"action": "poll", "token": token}, {"action": "stop", "token": token}):
            status, headers, body = room.call("video", cmd, cookie=cookie)
            assert status == 409 and json.loads(body) == {} and "set-cookie" not in headers
        assert room.call("state.json", cookie=cookie)[0] == 200
    assert factory.call_count == 2 and room.share.devices == {1: True, 2: True}
    assert room.share.status() == (room.url, "", True)
    room.tunnel.close.assert_not_called()
    room.share.set_driver_away(False)
    for cookie, token, sender in zip(cookies, tokens, senders[2:], strict=True):
        fresh = join(cookie)
        assert fresh != token
        room.share.set_driver_away(False)
        assert room.call("video", {"action": "stop", "token": token}, cookie=cookie)[0] == 403
        assert room.call("video", {"action": "poll", "token": fresh}, cookie=cookie)[0] == 200
        sender.start.assert_called_once_with(_OFFER, _PEER, True)
        sender.close.assert_not_called()


def test_browser_paired_while_driver_is_away_must_wait_to_start_media(invite):
    room = invite(engineer=True, video=True)
    room.share.set_driver_away(True)
    first, second = _two_devices(room)
    for cookie in (first, second):
        assert room.call("video", _JOIN, cookie=cookie)[0] == 409
    room.sender.start.assert_not_called()
    assert room.share.disconnect(1)
    room.share.set_driver_away(False)
    assert room.call("video", _JOIN, cookie=first)[0] == 403
    assert room.call("video", _JOIN, cookie=second)[0] == 200
    room.sender.start.assert_called_once_with(_OFFER, _PEER, False)


@pytest.mark.parametrize("when", ["body", "answer"])
def test_a_video_request_cannot_cross_a_swap_even_if_the_driver_has_returned(
    invite, monkeypatch, when
):
    room = invite(engineer=True, video=True)
    cookie = room.approve()

    def interrupt():
        room.share.set_driver_away(True)
        room.share.set_driver_away(False)

    with monkeypatch.context() as patch:
        if when == "body":
            unique = observer_server._unique_keys

            def read(pairs):
                interrupt()
                return unique(pairs)

            patch.setattr(observer_server, "_unique_keys", read)
        else:
            offer = room.share._devices[1].video
            exchange = offer.exchange

            def pause_before_reply(cmd, peer):
                result = exchange(cmd, peer)
                assert result[0] == 200
                interrupt()
                return result

            patch.setattr(offer, "exchange", pause_before_reply)
        status, _, body = room.call("video", _JOIN, cookie=cookie)
        assert status == 409 and json.loads(body) == {}
    if when == "body":
        room.sender.start.assert_not_called()
    else:
        room.sender.close.assert_called_once_with()
    assert room.call("video", _JOIN, cookie=cookie)[0] == 200


def test_pit_permission_can_return_only_to_the_same_paired_device(invite, monkeypatch):
    room = invite(engineer=True)
    share = room.share
    target = observer_pit_access.PitTarget(29999, 3, "BL1", "race", 7, "XFG")
    send = Mock()
    monkeypatch.setattr(observer_pit_access, "send_plan", send)
    assert share.pit_device(1) is None
    first, second = _two_devices(room)
    owner = share.pit_device(1)
    assert owner is not None and owner is not share.pit_device(2)
    room.source.pits.update(target)
    assert share.set_pits(1, True, expected=owner)
    key = room.call("state.json", cookie=first)[1]["x-lfs-pits"]
    share.set_driver_away(True)
    assert share.pit_device(1) is owner and not share.pit_operator()
    assert not share.set_pits(1, True, expected=owner)
    assert not share.set_pits(2, True)
    assert "x-lfs-pits" not in room.call("state.json", cookie=first)[1]
    share.set_driver_away(False)
    assert not share.pit_operator() and share.pit_device(1) is owner
    assert share.set_pits(1, True, expected=owner)
    assert room.call("state.json", cookie=first)[1]["x-lfs-pits"] != key
    auth = {"Authorization": "Bearer " + key}
    assert room.call("pits", {"fuel": "20"}, cookie=first, headers=auth)[0] == 403
    send.assert_not_called()
    share.set_driver_away(True)
    assert share.disconnect(1) and share.pit_device(1) is None
    assert share.add_device()
    replacement = room.approve()
    share.set_driver_away(False)
    new = share.pit_device(1)
    assert new is not None and new is not owner
    assert not share.set_pits(1, True, expected=owner)
    assert not share.pit_operator()
    assert share.set_pits(1, True, expected=new)
    assert not share.set_pits(1, False, expected=owner)
    assert "x-lfs-pits" in room.call("state.json", cookie=replacement)[1]
    assert "x-lfs-pits" not in room.call("state.json", cookie=second)[1]


def test_pit_plan_in_progress_cannot_survive_a_swap_and_reauthorisation(invite, monkeypatch):
    room = invite(engineer=True)
    cookie = room.approve()
    share = room.share
    owner = share.pit_device(1)
    room.source.pits.update(observer_pit_access.PitTarget(29999, 3, "BL1", "race", 7, "XFG"))
    assert share.set_pits(1, True, expected=owner)
    key = room.call("state.json", cookie=cookie)[1]["x-lfs-pits"]

    def interrupt(lines, *, is_current, **kwargs):
        assert is_current()
        share.set_driver_away(True)
        assert not is_current()
        share.set_driver_away(False)
        assert share.set_pits(1, True, expected=owner)
        assert not is_current()
        return False

    send = Mock(side_effect=interrupt)
    monkeypatch.setattr(observer_pit_access, "send_plan", send)
    auth = {"Authorization": "Bearer " + key}
    assert room.call("pits", {"fuel": "20"}, cookie=cookie, headers=auth)[0] == 403
    send.assert_called_once()


def test_driver_away_does_not_change_spectator_media_or_camera_permissions(invite):
    room = invite(video=True, audio=True)
    cookie = room.approve()
    room.share.set_camera(True)
    assert room.share.pit_device(1) is None
    room.share.set_driver_away(True)
    status, _, body = room.call("video", _JOIN, cookie=cookie)
    assert status == 200 and room.share.camera_allowed
    room.share.set_driver_away(False)
    poll = {"action": "poll", "token": json.loads(body)["token"]}
    assert room.call("video", poll, cookie=cookie)[0] == 200 and room.share.camera_allowed
    room.sender.close.assert_not_called()


def test_second_device_requires_host_and_fresh_approval_and_never_opens_a_third_slot(
    invite, monkeypatch
):
    room = invite(engineer=True)
    codes = Mock(wraps=remote.secrets)
    codes.randbelow.side_effect = [12345, 654321]
    monkeypatch.setattr(remote, "secrets", codes)

    def link_alone_is_denied():
        status, headers, body = room.call()
        assert status == 403 and headers["content-type"].startswith("text/html")
        assert b"<html" in body.lower() and b"state.json" not in body and b"Test Driver" not in body
        for path, command in (("state.json", None), ("pair", _REQUEST)):
            status, headers, body = room.call(path, command)
            assert status == 403 and headers["content-type"].startswith("application/json")
            assert json.loads(body) == {}

    assert not room.share.add_device()
    ticket, code = room.request_code()
    assert room.share.approve(code) and not room.share.add_device()
    first = room.redeem(ticket)
    link_alone_is_denied()
    assert room.share.add_device() and room.share.status()[0] == room.url
    welcome = room.page()
    assert "Request access" in welcome and "state.json" not in welcome
    other, fresh = room.request_code()
    assert other != ticket and fresh != code and not room.share.approve(code)
    assert room.call("state.json", cookie=other)[0] == 403
    assert json.loads(room.call("state.json", cookie=first)[2]) == _DRIVER
    assert room.share.approve(fresh)
    second = room.redeem(other)
    assert first != second
    assert not room.share.add_device()
    link_alone_is_denied()


def test_both_engineer_browsers_wait_and_resume_together_but_never_control_the_camera(invite):
    room = invite(engineer=True)
    first, second = _two_devices(room)
    room.share.set_camera(True, device=2)
    assert not room.share.camera_allowed
    # The engineer's radar must follow the timing grant, even without video.
    radar = {
        "range_m": 10,
        "bands_m": [2, 5, 12],
        "cars": [[3, 0, 3, 1, 0]],
        "sides": [[0, 0], [2, 0]],
        "ahead_m": None,
        "behind_m": 52,
    }
    active = {**_DRIVER, "me": {**_DRIVER["me"], "radar": radar}}
    for state in (active, _STATE, active):
        room.source.set_state(state)
        for cookie in (first, second):
            status, _, body = room.call("state.json", cookie=cookie)
            assert status == 200
            data = json.loads(body)
            if state is _STATE:
                assert data["session"]["waiting_driver"] and not data["rows"] and not data["me"]
            else:
                assert data == active
    assert room.call("leave", {"action": "leave"}, cookie=first)[0] == 200
    assert json.loads(room.call("state.json", cookie=second)[2]) == active


@pytest.mark.parametrize("approved", [False, True])
def test_expiring_the_second_invitation_or_approval_keeps_the_first_browser(invite, approved):
    room = invite()
    first = room.approve()
    room.now.return_value += 700  # The first invitation's original deadline is past.
    assert room.share.add_device()
    room.now.return_value += 599
    ticket, code = room.request_code(expires=1)
    if approved:
        assert room.share.approve(code)
    room.now.return_value += 30 if approved else 1
    assert room.call("pair", _CHECK, cookie=ticket)[0] == 403
    assert room.call("pair", _REQUEST)[0] == 403
    assert json.loads(room.call("state.json", cookie=first)[2]) == _STATE
    assert room.share.add_device()
    assert room.call("state.json", cookie=room.approve())[0] == 200


@pytest.mark.parametrize("approved", [False, True])
@pytest.mark.parametrize("close", [False, True])
def test_last_exit_or_stop_discards_pending_invitations(invite, approved, close):
    room = invite(engineer=True)
    first = room.approve()
    assert room.share.add_device()
    ticket, code = room.request_code()
    if approved:
        assert room.share.approve(code)
    if close:
        room.share.close()
        room.share.close()
        room.tunnel.close.assert_called_once_with()
    else:
        assert room.call("leave", {"action": "leave"}, cookie=first)[0] == 200
    assert not room.share.devices and not room.share.approved
    assert not room.share.inviting and not room.share.joining and not room.share.code_pending
    assert not room.share.approve(code) and room.share._pair("check", ticket)[0] == 403
    assert room.source.remote_document(room.share._session, "/state.json") is None


def test_revoke_a_pending_replacement_without_affecting_the_other_browser(invite):
    room = invite()
    first, second = _two_devices(room)
    room.share.set_camera(True, device=2)
    assert room.share.disconnect(1) and room.share.add_device()
    ticket, code = room.request_code()
    assert room.share.approve(code) and room.share.joining == 1
    assert room.call("leave", {"action": "leave"}, cookie=first)[0] == 403
    assert room.share.joining == 1 and room.share.disconnect(1)
    assert room.call("pair", _CHECK, cookie=ticket)[0] == 403
    assert room.call("state.json", cookie=second)[1]["x-lfs-camera"] == "1"
    assert room.share.add_device()
    assert room.call("pair", _CHECK, cookie=ticket)[0] == 410
    assert room.call("state.json", cookie=room.approve())[0] == 200
    assert room.share.operator == 2


def test_transferring_the_camera_changes_the_header_and_drops_the_old_devices_queue(invite):
    room = invite()
    first, second = _two_devices(room)
    frame = _frame()
    for device, owner, other in ((1, first, second), (2, second, first)):
        room.share.set_camera(True, device=device)
        room.share.set_camera_state(frame)
        assert room.share.take_camera_command(frame["director"]) is None
        assert room.call("state.json", cookie=owner)[1]["x-lfs-camera"] == "1"
        assert "x-lfs-camera" not in room.call("state.json", cookie=other)[1]
        origin = {"Origin": _ORIGIN}
        assert room.call("camera.json", cookie=owner, headers=origin)[0] == 200
        assert room.call("camera.json", cookie=other, headers=origin)[0] == 403
        assert room.call("camera", _CHOICE, cookie=other)[0] == 403
        assert room.call("camera", _CHOICE, cookie=owner)[0] == 200
    assert room.share.take_camera_command(frame["director"]) == _CHOICE
    room.share.disconnect(2)
    assert not room.share.camera_allowed
    assert room.call("camera", _CHOICE, cookie=first)[0] == 403


@pytest.mark.parametrize("removed", [1, 2])
def test_same_ip_video_streams_are_isolated_and_only_the_last_exit_ends_the_link(
    invite, monkeypatch, removed
):
    room = invite(video=True, audio=True)
    cookies = _two_devices(room)
    assert not room.share.spectator_streaming
    senders = [Mock(), Mock()]
    monkeypatch.setattr(observer_remote_video, "NativeSender", Mock(side_effect=senders))
    tokens = []
    for cookie, sender in zip(cookies, senders, strict=True):
        sender.streaming = False
        sender.status.return_value = (None, False)
        status, _, body = room.call("video", _JOIN, cookie=cookie)
        assert status == 200
        sender.start.assert_called_once_with(_OFFER, _PEER, True)
        tokens.append(json.loads(body)["token"])
    assert tokens[0] != tokens[1]
    assert not room.share.spectator_streaming
    room.source.set_state(_STATE)
    for i, cookie in enumerate(cookies):
        other = tokens[1 - i]
        for action in ("poll", "stop"):
            assert room.call("video", {"action": action, "token": other}, cookie=cookie)[0] == 403
        for token in (other, tokens[i]):
            headers = {"X-LFS-Pedals": token}
            status, _, body = room.call("state.json", cookie=cookie, headers=headers)
            assert status == 200 and json.loads(body) == _STATE

    gone, live = removed - 1, 2 - removed
    for i, sender in enumerate(senders):
        sender.status.return_value = (_OFFER.replace("recvonly", "sendonly"), False)
        poll = {"action": "poll", "token": tokens[i]}
        assert room.call("video", poll, cookie=cookies[i])[0] == 200
    assert not room.share.spectator_streaming
    senders[gone].streaming = True
    assert room.share.spectator_streaming
    senders[live].streaming = True
    room.share.disconnect(removed)
    assert room.share.spectator_streaming
    senders[gone].close.assert_called_once_with()
    senders[live].close.assert_not_called()
    assert room.call("state.json", cookie=cookies[gone])[0] == 403
    assert room.call("state.json", cookie=cookies[live])[0] == 200
    poll = {"action": "poll", "token": tokens[live]}
    assert room.call("video", poll, cookie=cookies[live])[0] == 200
    leave = {"action": "leave"}
    assert room.call("leave", leave, cookie=cookies[gone])[0] == 403
    assert room.call("leave", leave, cookie=cookies[live])[0] == 200
    senders[live].close.assert_called_once_with()
    assert room.share.status() == ("", "left", False)
    assert not room.share.spectator_streaming


_LAPS = {
    "revision": 9,
    "laps": [{"id": 4, "stint": 1, "lap": 2, "time_ms": 81234}],
    "rivals": [{"id": "r12", "driver": "Ana", "lap": 5, "time_ms": 80120}],
}
_ONE_LAP = {"id": 4, "lap": 2, "traces": {"t": [0, 40, 81]}}
_THEIR_LAP = {"id": "r12", "lap": 5, "driver": "Ana", "traces": {"t": [0, 40, 80]}}


def _serve_laps(room):
    room.source.set_lap(4, _ONE_LAP)
    room.source.set_lap("r12", _THEIR_LAP)
    room.source.set_laps(_LAPS)


def test_an_engineer_reads_the_laps_only_once_the_host_lets_that_device(invite):
    room = invite(engineer=True)
    share = room.share
    first, second = _two_devices(room)
    _serve_laps(room)
    for cookie in (first, second):
        for path in ("laps.json", "laps/4.json", "laps/r12.json"):
            assert room.call(path, cookie=cookie)[0] == 403
        # A refusal is not the end of the invitation.
        status, headers, _ = room.call("state.json", cookie=cookie)
        assert status == 200 and "x-lfs-laps" not in headers
    assert not share.laps_allowed(1) and not share.laps_allowed(2)

    assert share.set_laps(1, True)
    assert share.laps_allowed(1) and not share.laps_allowed(2)
    status, headers, body = room.call("laps.json", cookie=first)
    assert status == 200 and json.loads(body) == _LAPS
    assert headers["content-type"].startswith("application/json")
    assert json.loads(room.call("laps/4.json", cookie=first)[2]) == _ONE_LAP
    # The best lap of another car is what his is compared with: it comes with the same leave.
    assert json.loads(room.call("laps/r12.json", cookie=first)[2]) == _THEIR_LAP
    assert room.call("state.json", cookie=first)[1]["x-lfs-laps"] == "1"
    # A lap that is not there is no reason to end the share, and nothing else is a lap.
    for path in (
        "laps/5.json",
        "laps/0.json",
        "laps/x.json",
        "laps/4",
        "laps/",
        "laps/4.json/x",
        "laps/r13.json",
        "laps/r0.json",
        "laps/r12",
    ):
        assert room.call(path, cookie=first)[0] == 404, path
    assert room.call("state.json", cookie=first)[0] == 200
    # The other device was not let, and a browser without its cookie is nobody.
    assert room.call("laps.json", cookie=second)[0] == 403
    assert "x-lfs-laps" not in room.call("state.json", cookie=second)[1]
    assert room.call("laps.json")[0] == 403 and room.call("laps/4.json")[0] == 403
    assert room.call("laps/r12.json", cookie=second)[0] == room.call("laps/r12.json")[0] == 403

    # Both can read, each by its own permission, and each loses it alone.
    assert share.set_laps(2, True)
    assert room.call("laps/4.json", cookie=second)[0] == 200
    assert not share.set_laps(1, False) and not share.laps_allowed(1)
    assert room.call("laps.json", cookie=first)[0] == 403
    assert "x-lfs-laps" not in room.call("state.json", cookie=first)[1]
    assert room.call("laps.json", cookie=second)[0] == 200


def test_the_laps_permission_is_of_one_paired_device_and_of_engineers_only(invite):
    room = invite(engineer=True)
    share = room.share
    assert not share.set_laps(1, True)  # nobody is paired yet
    first, second = _two_devices(room)
    owner = share.pit_device(1)
    assert not share.set_laps(1, True, expected=object())
    assert not share.set_laps(3, True)
    assert share.set_laps(1, True, expected=owner)
    _serve_laps(room)
    assert room.call("laps.json", cookie=first)[0] == 200
    # Whoever takes that place later starts without it.
    assert share.disconnect(1) and share.add_device()
    replacement = room.approve()
    assert not share.laps_allowed(1)
    assert room.call("laps.json", cookie=replacement)[0] == 403
    assert room.call("laps.json", cookie=first)[0] == 403
    assert not share.set_laps(1, True, expected=owner)
    assert room.call("laps.json", cookie=second)[0] == 403


def test_a_spectator_guest_never_gets_the_laps(invite):
    room = invite()
    cookie = room.approve()
    assert not room.share.set_laps(1, True) and not room.share.laps_allowed(1)
    room.source.set_lap(4, _ONE_LAP)
    room.source.set_laps(_LAPS)
    for path in ("laps.json", "laps/4.json"):
        assert room.call(path, cookie=cookie)[0] == 403
    assert "x-lfs-laps" not in room.call("state.json", cookie=cookie)[1]


def test_during_a_driver_swap_the_laps_wait_and_come_back_to_the_same_device(invite):
    room = invite(engineer=True)
    share = room.share
    first, second = _two_devices(room)
    _serve_laps(room)
    assert share.set_laps(1, True)
    share.set_driver_away(True)
    assert room.call("laps.json", cookie=first)[0] == 403
    status, headers, _ = room.call("state.json", cookie=first)
    assert status == 200 and "x-lfs-laps" not in headers
    assert share.laps_allowed(1)  # the host can still take it away meanwhile
    share.set_driver_away(False)
    assert room.call("laps.json", cookie=first)[0] == 200
    assert room.call("state.json", cookie=first)[1]["x-lfs-laps"] == "1"
    assert room.call("laps.json", cookie=second)[0] == 403


def test_a_guest_who_directs_can_choose_the_cameras_beside_the_track_and_not_switch_them_off(
    invite,
):
    room = invite()
    cookie = room.approve()
    share = room.share
    share.set_camera(True)
    frame = _frame()
    frame["director"]["track_cameras"] = [12, 1]
    share.set_camera_state(frame)
    seen = json.loads(room.call("camera.json", cookie=cookie, headers={"Origin": _ORIGIN})[2])
    assert seen["director"]["track_cameras"] == [12, 1], "or the view would never be offered"
    for change in ("off", "all"):
        assert room.call("camera", {"token": 7, "track_cameras": change}, cookie=cookie)[0] == 400
    assert share.take_camera_command(frame["director"]) is None
    assert room.call("camera", {**_CHOICE, "view": 19}, cookie=cookie)[0] == 200
    assert share.take_camera_command(frame["director"]) == {**_CHOICE, "view": 19}
