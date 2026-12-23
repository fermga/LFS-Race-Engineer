"""Observer video pairing. Even the LAN tests bind only to loopback."""

import http.client
import json
import re
from unittest.mock import Mock

import pytest

from lfs_telemetry.app import observer_server
from lfs_telemetry.app.observer_server import ObserverServer
from lfs_telemetry.app.observer_signal import VideoSignal

_LOCAL = ("127.0.0.1", "127.0.0.1")
_LAN = ("192.168.10.11", "192.168.10.22")
_START = {"action": "start"}
_OFFER = (
    "v=0\r\n"
    "o=- 123 1 IN IP4 127.0.0.1\r\n"
    "s=-\r\nt=0 0\r\n"
    "a=group:BUNDLE 0 1\r\n"
    "m=video 9 UDP/TLS/RTP/SAVPF 96\r\n"
    "c=IN IP4 0.0.0.0\r\n"
    "a=candidate:22 1 udp 2113937151 abc.local 51023 typ host generation 0\r\n"
    "a=mid:0\r\na=recvonly\r\n"
    "m=audio 0 UDP/TLS/RTP/SAVPF 109\r\n"
    "a=bundle-only\r\na=mid:1\r\na=recvonly\r\n"
)
_ANSWER = _OFFER.replace("a=recvonly", "a=sendonly", 1).replace("a=recvonly", "a=inactive")


def _request(server, data=None, *, path="/video.json", **headers):
    port = server.port()
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=3)
    try:
        if data is None:
            conn.request("GET", path, headers=headers)
        else:
            headers.setdefault("Origin", f"http://127.0.0.1:{port}")
            headers.setdefault("Content-Type", "application/json")
            body = data if isinstance(data, bytes) else json.dumps(data)
            conn.request("POST", "/video", body, headers)
        reply = conn.getresponse()
        assert reply.getheader("Cache-Control") == "no-store"
        assert not reply.getheader("Access-Control-Allow-Origin")
        return reply.status, json.loads(reply.read())
    finally:
        conn.close()


@pytest.fixture
def server(monkeypatch):
    server_type = observer_server._Server

    def loopback(address, handler):
        return server_type(("127.0.0.1", address[1]), handler)

    monkeypatch.setattr(observer_server, "_Server", loopback)
    instance = ObserverServer()
    try:
        yield instance
    finally:
        instance.stop()


def test_server_requires_lan_and_same_origin_and_rejects_ambiguous_commands(server):
    server.start(0)
    assert _request(server) == (200, {"lan": False})
    assert _request(server, _START)[0] == 403
    server.start(0, lan=True)
    assert _request(server) == (200, {"lan": True})
    for headers in (
        {"Host": "other.invalid:8765"},
        {"Origin": "null"},
        {"Forwarded": "for=127.0.0.1"},
        {"X-Forwarded-For": "127.0.0.1"},
    ):
        assert _request(server, **headers)[0] == 403
        assert _request(server, _START, **headers)[0] == 403
    assert _request(server, _START, **{"Content-Type": "text/plain"})[0] == 415
    assert _request(server, b" " * 65537)[0] == 413
    for bad in (b'{"action":"stop","action":"start"}', [], {"action": 2}, b"[" * 1500):
        assert _request(server, bad)[0] == 400
    assert _request(server, _START)[0] == 200


def test_grant_is_independent_of_camera_and_expires_on_mode_change_or_restart(server, caplog):
    server.start(0, lan=True)
    secret = server.enable_camera()
    assert _request(server, {"action": "poll", "token": secret})[0] == 403
    status, data = _request(server, _START)
    assert status == 200 and re.fullmatch(r"[0-9]{6}", data["code"])
    poll = {"action": "poll", "token": data["token"]}
    server.disable_camera()
    assert _request(server, poll) == (200, {"sdp": None})
    server.set_state({"me": {"row": 0}})
    assert _request(server, poll)[0] == 403
    status, data = _request(server, _START)
    assert status == 200
    poll["token"] = data["token"]
    server.set_state({"me": {"row": 1}})
    assert _request(server, poll)[0] == 200
    server.set_state({"me": None})
    assert _request(server, poll)[0] == 403
    poll["token"] = _request(server, _START)[1]["token"]
    server.start(0, lan=True)
    assert _request(server, poll)[0] == 403
    assert data["token"] not in caplog.text
    assert server.take_camera_command() is None


def test_a_pending_browser_share_cannot_cross_a_mode_change(server, monkeypatch):
    server.start(0, lan=True)
    original = observer_server.json

    def switch_while_reading(body, **kwargs):
        server.set_state({"me": {"row": 0}})
        return original.loads(body, **kwargs)

    with monkeypatch.context() as patch:
        patch.setattr(observer_server, "json", Mock(wraps=original, loads=switch_while_reading))
        assert _request(server, _START)[0] == 403
    assert _request(server, _START)[0] == 200


def test_only_one_receive_only_peer_and_only_the_http_route_reaches_the_other_browser():
    signal = VideoSignal()
    assert signal.exchange(_START, *_LAN, 0)[0] == 403
    status, host = signal.exchange(_START, *_LOCAL, 0)
    assert status == 200 and signal.exchange(_START, *_LOCAL, 0)[0] == 409
    poll = {"action": "poll", "token": host["token"]}
    assert signal.exchange(poll, *_LAN, 0)[0] == 403
    offer = _OFFER + (
        "a=candidate:1 1 udp 123 192.168.10.99 56001 typ host\r\n"
        "a=candidate:2 1 tcp 123 abc.local 56002 typ host\r\n"
        "a=candidate:3 1 udp 123 abc.local 56003 typ relay\r\n"
        "a=candidate:4 1 udp 123 abc.local 53 typ host\r\n"
        "a=remote-candidates:1 192.168.10.99 56001\r\n"
    )
    join = {"action": "join", "code": host["code"], "sdp": offer}
    assert signal.exchange(join, "8.8.8.8", _LAN[1], 0)[0] == 403
    status, viewer = signal.exchange(join, *_LAN, 1)
    assert status == 200 and viewer["token"] != host["token"]
    assert signal.exchange(join, *_LAN, 1)[0] == 409
    watch = {"action": "poll", "token": viewer["token"]}
    assert signal.exchange(watch, *_LOCAL, 1)[0] == 403
    assert signal.exchange(watch, *_LAN, 1) == (200, {"sdp": None})
    assert signal.exchange(poll, *_LOCAL, 1) == (
        200,
        {"sdp": _OFFER.replace("abc.local", _LAN[0]).replace(" generation 0", "")},
    )
    assert signal.exchange(poll, *_LOCAL, 1) == (200, {"sdp": None})
    answer = {"action": "answer", "token": host["token"], "sdp": _ANSWER}
    assert signal.exchange(dict(answer, token=viewer["token"]), *_LAN, 2)[0] == 403
    assert signal.exchange(answer, *_LOCAL, 2) == (200, {})
    assert signal.exchange(answer, *_LOCAL, 2)[0] == 409
    assert signal.exchange(watch, *_LAN, 3) == (
        200,
        {"sdp": _ANSWER.replace("abc.local", _LAN[1]).replace(" generation 0", "")},
    )
    assert signal.exchange(watch, *_LAN, 3) == (200, {"sdp": None})
    assert not signal.game_streaming(3)  # The picker can share an unrelated window.
    assert signal.exchange(dict(watch, action="stop"), *_LAN, 3) == (200, {})
    assert signal.exchange(poll, *_LOCAL, 3)[0] == 403
    assert signal.exchange(_START, *_LOCAL, 3)[0] == 200


def test_game_capture_needs_a_local_invitation_and_a_valid_viewer_heartbeat():
    signal = VideoSignal()
    source = Mock()
    source.status.return_value = (None, False)
    code = signal.open_game(source, True, _LAN[1], 0)
    assert len(code) == 6 and code.isdecimal()
    assert signal.exchange(_START, *_LOCAL, 0)[0] == 409
    assert signal.exchange({"action": "poll", "token": ""}, *_LOCAL, 0)[0] == 403
    join = {"action": "join", "code": code, "sdp": _OFFER}
    assert signal.exchange(dict(join, code="wrong"), *_LAN, 1)[0] == 403
    source.start.assert_not_called()
    status, data = signal.exchange(join, *_LAN, 2)
    assert status == 200 and signal.game_status() == (True, "")
    source.start.assert_called_once()
    assert source.start.call_args.args[1:] == (_LAN[1], True)
    assert signal.exchange(join, *_LAN, 3)[0] == 409
    watch = {"action": "poll", "token": data["token"]}
    assert signal.exchange(watch, *_LAN, 4) == (200, {"sdp": None})
    source.streaming = True
    assert not signal.game_streaming(4)
    source.status.return_value = (_ANSWER, False)
    answer = signal.exchange(watch, *_LAN, 5)[1]
    assert _LAN[1] in answer["sdp"]
    assert signal.exchange(watch, *_LAN, 6)[1]["sdp"] is None
    assert signal.game_streaming(6)
    assert not signal.game_streaming(19)  # Expiry applies before periodic cleanup.
    signal.expire(19)
    source.close.assert_called_once()
    assert signal.game_status() == (False, "")


def _native_viewer(signal, route=_LAN, audio=False):
    source = Mock()
    source.status.return_value = (_ANSWER, False)
    code = signal.open_game(source, audio, _LAN[1], 0)
    join = {"action": "join", "code": code, "sdp": _OFFER}
    status, data = signal.exchange(join, *route, 1)
    assert status == 200 and data["resumable"] is True
    token = data["token"]
    poll = {"action": "poll", "token": token}
    assert signal.exchange(dict(poll, action="detach"), *route, 1)[0] == 403
    assert signal.exchange(poll, *route, 2)[1]["sdp"]
    return source, token


@pytest.mark.parametrize(("route", "audio"), [(_LOCAL, False), (_LAN, True)])
def test_native_reload_is_route_bound_single_use_and_preserves_audio(monkeypatch, route, audio):
    signal = VideoSignal()
    source, key = _native_viewer(signal, route, audio)
    sender = Mock()
    sender.status.return_value = (_ANSWER, False)
    create = Mock(return_value=sender)
    monkeypatch.setattr("lfs_telemetry.app.observer_native.NativeSender", create)
    detach = {"action": "detach", "token": key}
    resume = {"action": "resume", "token": key, "sdp": _OFFER}
    other_routes = [("192.168.10.77", route[1]), (route[0], "192.168.10.99")]
    for wrong in other_routes:
        assert signal.exchange(detach, *wrong, 3)[0] == 403
        assert signal.exchange(resume, *wrong, 3)[0] == 403
    assert signal.exchange(resume, *route, 3) == (409, {})
    assert signal.exchange(dict(detach, extra="1"), *route, 3)[0] == 400
    assert signal.exchange(dict(detach, action="poll"), *route, 3) == (200, {"sdp": None})
    source.close.assert_not_called()
    assert signal.exchange(detach, *route, 4) == (200, {})
    source.close.assert_called_once()
    assert signal.exchange(dict(detach, action="poll"), *route, 4)[0] == 403
    assert signal.game_status() == (True, "")
    assert signal.open_game(Mock(), False, _LAN[1], 5) == ""
    for wrong in other_routes:
        assert signal.exchange(resume, *wrong, 5)[0] == 403
    assert signal.exchange(dict(resume, token="wrong"), *route, 6)[0] == 403
    assert signal.exchange(dict(resume, sdp=_ANSWER), *route, 6)[0] == 400
    assert signal.exchange(dict(resume, audio="true"), *route, 6)[0] == 400
    create.assert_not_called()
    status, data = signal.exchange(resume, *route, 18.99)
    assert status == 200 and data["resumable"] is True
    fresh = data["token"]
    assert fresh and fresh != key
    create.assert_called_once_with()
    sender.start.assert_called_once_with(*source.start.call_args.args)
    assert sender.start.call_args.args[1:] == (_LAN[1], audio)
    for old in (resume, detach, dict(detach, action="stop"), dict(detach, action="poll")):
        assert signal.exchange(old, *route, 19)[0] == 403
    assert signal.exchange({"action": "poll", "token": fresh}, *route, 19)[1]["sdp"]
    assert signal.exchange({"action": "stop", "token": fresh}, *route, 20)[0] == 200
    sender.close.assert_called_once()
    assert signal.exchange(dict(resume, token=fresh), *route, 20)[0] == 403


@pytest.mark.parametrize("reason", ["deadline", "viewer_stop", "studio_stop"])
def test_native_reload_cannot_outlive_a_stop_or_extend_the_deadline(monkeypatch, reason):
    create = Mock()
    monkeypatch.setattr("lfs_telemetry.app.observer_native.NativeSender", create)
    signal = VideoSignal()
    source, key = _native_viewer(signal)
    detach = {"action": "detach", "token": key}
    assert signal.exchange(detach, *_LAN, 3)[0] == 200
    if reason == "deadline":
        assert signal.exchange(detach, *_LAN, 17.9)[0] == 403
    elif reason == "viewer_stop":
        assert signal.exchange(dict(detach, action="stop"), *_LAN, 4)[0] == 200
    else:
        signal.close()
    now = 18 if reason == "deadline" else 5
    resume = {"action": "resume", "token": key, "sdp": _OFFER}
    assert signal.exchange(resume, *_LAN, now) == (403, {})
    assert signal.game_status() == (False, "")
    assert signal.open_game(Mock(), False, _LAN[1], now)
    create.assert_not_called()
    source.close.assert_called_once()


@pytest.mark.parametrize(
    ("ended", "detach_at", "allowed"), [(3, 4, True), (3, 5, False), (13, 14, False)]
)
def test_peer_ending_first_only_allows_a_brief_authenticated_detach(
    monkeypatch, ended, detach_at, allowed
):
    replacement = Mock()
    monkeypatch.setattr("lfs_telemetry.app.observer_native.NativeSender", lambda: replacement)
    signal = VideoSignal()
    source, key = _native_viewer(signal)
    source.status.return_value = (None, True)
    signal.expire(ended)
    source.close.assert_called_once()
    assert signal.exchange({"action": "poll", "token": key}, *_LAN, ended)[0] == 403
    resume = {"action": "resume", "token": key, "sdp": _OFFER}
    assert signal.exchange(resume, *_LAN, ended)[0] == 409
    detach = {"action": "detach", "token": key}
    assert signal.exchange(detach, *_LOCAL, ended)[0] == 403
    expected = 200 if allowed else 403
    assert signal.exchange(detach, *_LAN, detach_at)[0] == expected
    assert signal.exchange(resume, *_LAN, detach_at)[0] == expected
    assert replacement.start.called is allowed


def test_browser_published_video_never_gets_a_reload_grant():
    signal = VideoSignal()
    host = signal.exchange(_START, *_LOCAL, 0)[1]
    join = {"action": "join", "code": host["code"], "sdp": _OFFER}
    viewer = signal.exchange(join, *_LAN, 1)[1]
    assert set(viewer) == {"token"}
    for role, route in ((host, _LOCAL), (viewer, _LAN)):
        detach = {"action": "detach", "token": role["token"]}
        assert signal.exchange(detach, *route, 2)[0] == 403
        assert signal.exchange(dict(detach, action="resume", sdp=_OFFER), *route, 2)[0] == 403
    assert signal.exchange(dict(viewer, action="poll"), *_LAN, 2) == (200, {"sdp": None})


def test_unused_invitation_expires_without_opening_a_window():
    signal = VideoSignal()
    source = Mock()
    code = signal.open_game(source, False, _LAN[1], 0)
    join = {"action": "join", "code": code, "sdp": _OFFER}
    assert signal.exchange(join, *_LAN, 301)[0] == 403
    source.start.assert_not_called()
    source.close.assert_called_once()


def test_native_worker_start_failure_frees_the_grant_immediately():
    source = Mock()
    source.start.side_effect = RuntimeError("thread unavailable")
    signal = VideoSignal()
    code = signal.open_game(source, True, _LAN[1], 0)
    join = {"action": "join", "code": code, "sdp": _OFFER}
    assert signal.exchange(join, *_LAN, 1) == (503, {})
    assert signal.game_status() == (False, "")
    source.close.assert_called_once()
    assert signal.open_game(Mock(), False, _LAN[1], 2)


def test_studio_stop_and_mode_changes_close_the_native_sender(server, monkeypatch):
    sender = Mock()
    sender.status.return_value = (None, False)
    monkeypatch.setattr("lfs_telemetry.app.observer_native.NativeSender", lambda: sender)
    monkeypatch.setattr(observer_server, "lan_addresses", lambda: [_LAN[1]])
    server.start(0)
    for stop in (lambda: server.set_state({"me": {"row": 0}}), server.stop_game_video, server.stop):
        sender.reset_mock()
        code = server.start_game_video()
        assert _request(server)[1] == {"lan": False, "game": True}
        assert _request(server, _START)[0] == 403
        assert _request(server, {"action": "join", "code": code, "sdp": _OFFER})[0] == 200
        assert sender.start.call_args.args[1:] == (_LAN[1], False)
        stop()
        sender.close.assert_called_once()
        assert server.game_video_status() == (False, "")


@pytest.mark.parametrize("engineer", [False, True])
def test_only_the_current_spectator_video_counts_without_camera_control(
    server, monkeypatch, engineer
):
    sender = Mock(streaming=True)
    sender.status.return_value = (_ANSWER, False)
    monkeypatch.setattr("lfs_telemetry.app.observer_native.NativeSender", lambda: sender)
    monkeypatch.setattr(observer_server, "lan_addresses", lambda: [_LAN[1]])
    server.start(0)
    server.set_state({"me": {"row": 0} if engineer else None})
    code = server.start_game_video()
    _, viewer = _request(server, {"action": "join", "code": code, "sdp": _OFFER})
    assert _request(server, {"action": "poll", "token": viewer["token"]})[1]["sdp"]
    assert server.spectator_video_active() is not engineer
    server.set_state({"me": None if engineer else {"row": 0}})
    assert not server.spectator_video_active()


@pytest.mark.parametrize("engineer", [False, True])
def test_race_restart_in_the_same_mode_keeps_the_native_viewer(server, monkeypatch, engineer):
    sender = Mock(streaming=True)
    sender.status.return_value = (_ANSWER, False)
    monkeypatch.setattr("lfs_telemetry.app.observer_native.NativeSender", lambda: sender)
    monkeypatch.setattr(observer_server, "lan_addresses", lambda: [_LAN[1]])
    server.start(0)
    me = {"row": 0} if engineer else None
    server.set_state({"live": True, "me": me, "session": {"epoch": 1}})
    code = server.start_game_video()
    _, viewer = _request(server, {"action": "join", "code": code, "sdp": _OFFER})
    poll = {"action": "poll", "token": viewer["token"]}
    assert _request(server, poll)[1]["sdp"]
    server.set_state({"live": False, "me": me, "rows": []})
    server.set_state({"live": True, "me": me, "session": {"epoch": 2}})
    assert _request(server, poll)[0] == 200
    assert server.spectator_video_active() is not engineer
    sender.close.assert_not_called()


def test_only_the_host_can_send_relative_window_insets_to_a_paired_viewer():
    signal = VideoSignal()
    host = signal.exchange(_START, *_LOCAL, 0)[1]
    join = {"action": "join", "code": host["code"], "sdp": _OFFER}
    viewer = signal.exchange(join, *_LAN, 1)[1]
    poll = {"action": "poll", "token": host["token"], "insets": "0,350,2,2"}
    for bad in ("-1,2,1,1", "3000,0,0,0", "0,25", "0,0,0,0,0", "invalid"):
        assert signal.exchange(dict(poll, insets=bad), *_LOCAL, 2)[0] == 400
    assert signal.exchange(dict(poll, token=viewer["token"]), *_LAN, 2)[0] == 400
    assert signal.exchange(poll, *_LOCAL, 2)[0] == 200
    status, data = signal.exchange({"action": "poll", "token": viewer["token"]}, *_LAN, 3)
    assert status == 200 and data["insets"] == "0,350,2,2"


def test_firefox_session_default_never_overrides_an_explicit_receive_only_offer():
    signal = VideoSignal()
    host = signal.exchange(_START, *_LOCAL, 0)[1]
    offer = _OFFER.replace("m=video", "a=sendrecv\r\nm=video")
    join = {"action": "join", "code": host["code"], "sdp": offer}
    for bad in (offer.replace("a=recvonly\r\n", "", 1), offer.replace("a=recvonly", "a=sendrecv")):
        assert signal.exchange(dict(join, sdp=bad), *_LAN, 1)[0] == 400
    assert signal.exchange(join, *_LAN, 1)[0] == 200
    poll = {"action": "poll", "token": host["token"]}
    cleaned = signal.exchange(poll, *_LOCAL, 2)[1]["sdp"]
    assert cleaned.count("a=recvonly") == 2 and "a=sendrecv" not in cleaned


def test_invalid_session_descriptions_do_not_consume_a_code():
    signal = VideoSignal()
    host = signal.exchange(_START, *_LOCAL, 0)[1]
    join = {"action": "join", "code": host["code"], "sdp": _OFFER}
    for bad in (
        _ANSWER,
        _OFFER.replace("a=recvonly", "a=sendrecv"),
        _OFFER.replace("a=recvonly", "a=inactive"),
        _OFFER.replace("a=recvonly", "a=mid:2"),
        _OFFER.replace("video", "audio"),
        _OFFER + "m=application 9 UDP/DTLS/SCTP webrtc-datachannel\r\n",
        _OFFER + "a=sendonly\r\n",
        _OFFER + "\0",
        {},
    ):
        assert signal.exchange(dict(join, sdp=bad), *_LAN, 1)[0] == 400
    assert signal.exchange(join, *_LAN, 2)[0] == 200
    signal.exchange({"action": "poll", "token": host["token"]}, *_LOCAL, 2)
    assert (
        signal.exchange({"action": "answer", "token": host["token"], "sdp": _OFFER}, *_LOCAL, 2)[0]
        == 400
    )


def test_attempt_limit_and_both_liveness_deadlines():
    signal = VideoSignal()
    host = signal.exchange(_START, *_LOCAL, 0)[1]
    poll = {"action": "poll", "token": host["token"]}
    join = {"action": "join", "code": host["code"], "sdp": _OFFER}
    for _ in range(5):
        assert signal.exchange(dict(join, code="wrong!"), *_LAN, 0)[0] == 403
    assert signal.exchange(join, *_LAN, 1)[0] == 429
    for now in (10, 20, 30):
        assert signal.exchange(poll, *_LOCAL, now)[0] == 200
    status, viewer = signal.exchange(join, *_LAN, 31)
    assert status == 200
    assert signal.exchange(poll, *_LOCAL, 40)[0] == 200
    assert signal.exchange(poll, *_LOCAL, 43)[0] == 403
    assert signal.exchange({"action": "poll", "token": viewer["token"]}, *_LAN, 43)[0] == 403
    host = signal.exchange(_START, *_LOCAL, 44)[1]
    poll["token"] = host["token"]
    assert signal.exchange(poll, *_LOCAL, 56)[0] == 403


def test_native_reload_cannot_cross_a_mode_change(server, monkeypatch):
    source = Mock()
    source.status.return_value = (_ANSWER, False)
    source.streaming = False
    factory = Mock(return_value=source)
    monkeypatch.setattr("lfs_telemetry.app.observer_native.NativeSender", factory)
    monkeypatch.setattr(observer_server, "lan_addresses", lambda: [_LAN[1]])
    server.start(0)
    code = server.start_game_video()
    assert not server.spectator_video_active()
    _, viewer = _request(server, {"action": "join", "code": code, "sdp": _OFFER})
    key = viewer["token"]
    assert viewer["resumable"] is True
    assert not server.spectator_video_active()
    assert _request(server, {"action": "poll", "token": key})[1]["sdp"]
    assert not server.spectator_video_active()
    source.streaming = True
    assert server.spectator_video_active()
    detach = {"action": "detach", "token": key}
    assert _request(server, detach, Origin="null")[0] == 403
    assert _request(server, detach) == (200, {})
    assert server.game_video_status() == (True, "")
    assert not server.spectator_video_active()
    assert _request(server, dict(detach, action="poll"))[0] == 403
    server.set_state({"me": {"row": 0}})
    assert server.game_video_status() == (False, "")
    assert _request(server, dict(detach, action="resume", sdp=_OFFER))[0] == 403
    factory.assert_called_once_with()
    source.close.assert_called_once()
