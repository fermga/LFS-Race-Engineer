"""Next-stop permissions through the two HTTP listeners, entirely on loopback."""

import http.client
import json
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from lfs_telemetry.app import observer_pit_access as pits
from lfs_telemetry.app import observer_remote, observer_server
from tests import test_observer_camera_access as local
from tests import test_observer_remote as remote

server = local.server
invite = remote.invite
_TARGET = pits.PitTarget(port=29999, plid=3, track="BL1", mode="race", generation=7, car="XFG")
_PLAN = {"fpressure_l": "1.37", "fuel": "20", "symmetric": "no"}
_LINES = ("/pitins fuel 20", "/pitins symmetric no", "/pitins fpressure_l 1.37")
_VALUES = {"values": {"fuel": "20", "symmetric": "no", "fpressure_l": "1.40 bar"}}


@pytest.fixture(autouse=True)
def sender(monkeypatch):
    def send(lines, *, port, plid, track, mode, car, is_current, on_reply):
        assert lines == _LINES
        assert (port, plid, track, mode, car) == (29999, 3, "BL1", "race", "XFG")
        assert is_current()
        on_reply(("fuel 20", "symmetric no", "fpressure_l 1.40 bar"))
        return True

    stub = Mock(side_effect=send)
    monkeypatch.setattr(pits, "send_plan", stub)
    monkeypatch.setattr(pits, "time", SimpleNamespace(monotonic=lambda: 100.0))
    return stub


def _auth(key):
    return {"Authorization": "Bearer " + key}


def _local_key(server, key="", *, path="/state.json", **extra):
    connection = http.client.HTTPConnection("127.0.0.1", server.port(), timeout=3)
    try:
        headers = _auth(key) if key else {}
        connection.request("GET", path, headers=headers | extra)
        response = connection.getresponse()
        assert response.status == 200 and response.getheader("Cache-Control") == "no-store"
        body = response.read()
        if key:
            assert key.encode() not in body
        return response.getheader("X-LFS-Pits")
    finally:
        connection.close()


def _remote_key(room, cookie):
    status, headers, body = room.call("state.json", cookie=cookie)
    assert status == 200 and "x-lfs-camera" not in headers
    key = headers.get("x-lfs-pits")
    if key:
        assert key.encode() not in body
    return key


def test_local_pit_header_and_commands_require_the_operator_link_and_origin(server, sender):
    server.set_state(remote._DRIVER)
    assert not server.pits.allow(pits.LOCAL_OPERATOR)
    server.pits.update(_TARGET)
    assert not _local_key(server)
    key = server.pits.allow(pits.LOCAL_OPERATOR)
    assert key and _local_key(server, key) == key
    assert not _local_key(server) and not _local_key(server, "wrong")
    assert not _local_key(server, key, Origin="http://other.invalid")
    for path in ("/", "/events.json", "/track.json", "/strings.json"):
        assert not _local_key(server, key, path=path)
    for token, headers in (
        (None, {}),
        ("wrong", {}),
        (key, {"Origin": None}),
        (key, {"Origin": "http://other.invalid"}),
    ):
        assert local._request(server, token, _PLAN, path="/pits", headers=headers)[0] == 403
    sender.assert_not_called()
    status, body = local._request(server, key, _PLAN, path="/pits")
    assert status == 200 and json.loads(body) == _VALUES
    sender.assert_called_once()
    server.pits.revoke(pits.LOCAL_OPERATOR)
    assert not _local_key(server, key)
    assert local._request(server, key, _PLAN, path="/pits")[0] == 403
    sender.assert_called_once()


@pytest.mark.parametrize("reason", ["spectator", "stale", "restart"])
def test_local_permission_never_returns_with_the_previous_driver(server, sender, reason):
    server.set_state(remote._DRIVER)
    server.pits.update(_TARGET)
    key = server.pits.allow(pits.LOCAL_OPERATOR)
    assert key
    if reason == "restart":
        server.stop()
        server.start(0)
    else:
        server.set_state(
            remote._STATE if reason == "spectator" else {**remote._DRIVER, "live": False}
        )
        assert not _local_key(server, key)
        assert local._request(server, key, _PLAN, path="/pits")[0] == 403
    server.set_state(remote._DRIVER)
    server.pits.update(_TARGET)
    assert not _local_key(server, key)
    assert local._request(server, key, _PLAN, path="/pits")[0] == 403
    sender.assert_not_called()


def test_a_paired_spectator_cannot_control_pits_even_with_a_camera_grant(invite, sender):
    room = invite()
    cookie = room.approve()
    room.share.set_camera(True)
    assert room.share.camera_allowed
    room.source.pits.update(_TARGET)
    assert not room.share.set_pits(1, True)
    assert not room.share.pit_operator()
    _, headers, _ = room.call("state.json", cookie=cookie)
    assert "x-lfs-camera" in headers and "x-lfs-pits" not in headers
    assert room.call("pits", _PLAN, cookie=cookie, headers=_auth("wrong"))[0] == 403
    sender.assert_not_called()


def test_one_authorized_engineer_receives_the_grant_and_the_adjusted_values(invite, sender):
    room = invite(engineer=True)
    first, second = remote._two_devices(room)
    assert not room.share.set_pits(1, True)  # No verified target yet.
    room.source.pits.update(_TARGET)
    assert not _remote_key(room, first)
    assert room.share.set_pits(1, True)
    key = _remote_key(room, first)
    assert key and not _remote_key(room, second)
    assert not _local_key(room.source, key)
    assert local._request(room.source, key, _PLAN, path="/pits")[0] == 403
    for path in ("", "events.json", "track.json", "strings.json"):
        assert "x-lfs-pits" not in room.call(path, cookie=first)[1]
    for cookie, headers in (
        ("", _auth(key)),
        (first, {}),
        (first, _auth("wrong")),
        (first, {**_auth(key), "Origin": None}),
        (first, {**_auth(key), "Origin": "https://other.invalid"}),
        (second, _auth(key)),
    ):
        assert room.call("pits", _PLAN, cookie=cookie, headers=headers)[0] == 403
    assert room.share.set_pits(2, True)
    replacement = _remote_key(room, second)
    assert replacement and replacement != key and not _remote_key(room, first)
    assert room.share.pit_operator() == 2
    for cookie in (first, second):
        assert room.call("pits", _PLAN, cookie=cookie, headers=_auth(key))[0] == 403
    sender.assert_not_called()
    status, headers, body = room.call("pits", _PLAN, cookie=second, headers=_auth(replacement))
    assert status == 200 and json.loads(body) == _VALUES and "x-lfs-pits" not in headers
    sender.assert_called_once()
    room.share.set_pits(2, False)
    assert not _remote_key(room, second)
    assert room.call("pits", _PLAN, cookie=second, headers=_auth(replacement))[0] == 403
    sender.assert_called_once()


def test_local_and_remote_operators_cannot_both_edit_the_same_plan(invite, sender):
    room = invite(engineer=True)
    guest = room.approve()
    room.source.pits.update(_TARGET)
    key = room.source.pits.allow(pits.LOCAL_OPERATOR)
    assert _local_key(room.source, key) == key and not _remote_key(room, guest)
    assert room.share.set_pits(1, True)
    remote_key = _remote_key(room, guest)
    assert remote_key and not _local_key(room.source, key)
    assert local._request(room.source, key, _PLAN, path="/pits")[0] == 403
    replacement = room.source.pits.allow(pits.LOCAL_OPERATOR)
    assert replacement and replacement != key and not room.share.pit_operator()
    assert not _remote_key(room, guest)
    assert room.call("pits", _PLAN, cookie=guest, headers=_auth(remote_key))[0] == 403
    sender.assert_not_called()


def test_a_new_browser_in_a_released_slot_does_not_inherit_the_pit_controls(invite, sender):
    room = invite(engineer=True)
    first, other = remote._two_devices(room)
    room.source.pits.update(_TARGET)
    assert room.share.set_pits(1, True)
    key = _remote_key(room, first)
    assert room.call("leave", {"action": "leave"}, cookie=first)[0] == 200
    assert not room.share.pit_operator() and not _remote_key(room, other)
    assert room.share.add_device()
    replacement = room.approve()
    assert not _remote_key(room, replacement)
    assert room.share.set_pits(1, True)
    assert _remote_key(room, replacement) != key
    for cookie in (first, replacement, other):
        assert room.call("pits", _PLAN, cookie=cookie, headers=_auth(key))[0] == 403
    sender.assert_not_called()


@pytest.mark.parametrize("loss", ["driver", "disconnect", "transfer", "tunnel"])
def test_permission_is_checked_again_during_the_local_connection(invite, sender, loss):
    room = invite(engineer=True)
    first, _ = remote._two_devices(room)
    room.source.pits.update(_TARGET)
    assert room.share.set_pits(1, True)
    key = _remote_key(room, first)

    def interrupt(lines, *, is_current, **kwargs):
        assert is_current()
        if loss == "driver":
            room.source.set_state(remote._STATE)
        elif loss == "disconnect":
            assert room.share.disconnect(1)
        elif loss == "transfer":
            assert room.share.set_pits(2, True)
        else:
            room.tunnel.status.return_value = ("", "closed")
        assert not is_current()
        return False

    sender.side_effect = interrupt
    status, _, body = room.call("pits", _PLAN, cookie=first, headers=_auth(key))
    assert status == 403 and json.loads(body) == {}
    sender.assert_called_once()


def test_both_listeners_reject_invalid_or_ambiguous_orders_before_insim(invite, sender):
    room = invite(engineer=True)
    guest = room.approve()
    room.source.pits.update(_TARGET)
    invalid = (b'{"fuel":"1","fuel":"2"}', {"fuel": 1}, {"unknown": "1"}, {"fuel": "101"})
    key = room.source.pits.allow(pits.LOCAL_OPERATOR)
    for command in invalid:
        assert local._request(room.source, key, command, path="/pits")[0] == 400
    assert room.share.set_pits(1, True)
    auth = _auth(_remote_key(room, guest))
    for command in invalid:
        assert room.call("pits", command, cookie=guest, headers=auth)[0] == 400
    sender.assert_not_called()


@pytest.mark.parametrize("online", [False, True])
def test_reauthorizing_while_reading_a_request_never_revalidates_its_old_key(
    invite, sender, monkeypatch, online
):
    room = invite(engineer=True)
    guest = room.approve()
    room.source.pits.update(_TARGET)
    if online:
        assert room.share.set_pits(1, True)
        key = _remote_key(room, guest)
    else:
        key = room.source.pits.allow(pits.LOCAL_OPERATOR)
    listener = observer_remote if online else observer_server
    parse = listener._unique_keys

    def replace_grant(pairs):
        if online:
            room.share.set_pits(1, False)
            assert room.share.set_pits(1, True)
        else:
            room.source.pits.revoke(pits.LOCAL_OPERATOR)
            assert room.source.pits.allow(pits.LOCAL_OPERATOR) != key
        return parse(pairs)

    monkeypatch.setattr(listener, "_unique_keys", replace_grant)
    if online:
        assert room.call("pits", _PLAN, cookie=guest, headers=_auth(key))[0] == 403
        assert _remote_key(room, guest) != key
    else:
        assert local._request(room.source, key, _PLAN, path="/pits")[0] == 403
        assert not _local_key(room.source, key)
    sender.assert_not_called()
