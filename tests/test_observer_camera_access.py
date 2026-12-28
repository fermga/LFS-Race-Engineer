"""The optional camera link, exercised on a temporary loopback HTTP server."""

import http.client
import json
import logging
import re
from types import SimpleNamespace

import pytest

from lfs_telemetry.app import observer_server
from lfs_telemetry.app.observer_server import ObserverServer

_CHOICE = {"token": 7, "plid": 3, "view": 255}
_WATCH = {**_CHOICE, "suggestion": 12}
_AUTO = {"token": 7, "auto": True}
_SEEK = {"token": 31, "position_ms": 500, "paused": True}
_REPLAY = {"token": 31, "length_ms": 1200, "position_ms": 740, "paused": True, "busy": False}
_OFF = {"director": {"allowed": False}, "rows": []}


@pytest.fixture
def server():
    instance = ObserverServer()
    instance.start(0)
    try:
        yield instance
    finally:
        instance.stop()


def _frame():
    return {
        "director": {
            "allowed": True,
            "token": 7,
            "target": 4,
            "view": 2,
            "leader": 3,
            "auto": False,
            "pending": None,
            "suggestions": [
                {"plid": 3, "id": 12, "kind": "battle", "name": "León", "label": "Battle"}
            ],
        },
        "rows": [{"plid": 3, "name": "León"}, {"plid": 4, "name": "Test"}],
    }


def _request(server, secret=None, command=None, *, path=None, headers=None, method=None):
    port = server.port()
    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=3)
    body, values = None, {}
    if secret:
        values["Authorization"] = "Bearer " + secret
    if command is not None:
        body = command if isinstance(command, bytes) else json.dumps(command)
        values.update({"Content-Type": "application/json", "Origin": f"http://127.0.0.1:{port}"})
    for key, value in (headers or {}).items():
        if value is None:
            values.pop(key, None)
        else:
            values[key] = value
    try:
        connection.request(
            method or ("GET" if body is None else "POST"),
            path or ("/camera.json" if body is None else "/camera"),
            body,
            values,
        )
        response = connection.getresponse()
        assert not response.getheader("Access-Control-Allow-Origin")
        if response.status == 200:
            assert response.getheader("Cache-Control") == "no-store"
        return response.status, response.read()
    finally:
        connection.close()


def test_ordinary_link_is_read_only_even_when_camera_is_enabled(server, caplog):
    caplog.set_level(logging.DEBUG, logger=observer_server.__name__)
    server.set_camera_state(_frame())
    assert _request(server)[0] == 403
    assert _request(server, command=_CHOICE)[0] == 501
    secret = server.enable_camera()
    assert re.fullmatch(r"[a-zA-Z0-9_-]{43}", secret)
    assert json.loads(_request(server, secret)[1]) == _OFF
    initial = _frame()
    server.set_camera_state(initial)
    initial["rows"].clear()
    assert json.loads(_request(server, secret)[1]) == _frame()
    for path in ("/", "/state.json", "/events.json", "/track.json", "/strings.json"):
        status, data = _request(server, path=path)
        assert status == 200 and secret.encode() not in data and "León".encode() not in data
    for invalid in (None, "expired", "ñ"):
        assert _request(server, invalid)[0] == 403
        assert _request(server, invalid, _CHOICE)[0] == 403
    assert _request(server, secret, path="/camera.json?other")[0] == 404
    assert _request(server, secret, method="HEAD") == (200, b"")
    assert _request(server, method="OPTIONS", path="/camera")[0] == 501
    assert server.take_camera_command() is None
    assert secret not in caplog.text


def test_camera_requires_the_actual_host_and_same_origin(server):
    secret = server.enable_camera()
    server.set_camera_state(_frame())
    for headers in (
        {"Host": "other.invalid", "Origin": "http://other.invalid"},
        {"Host": "127.0.0.1:1", "Origin": "http://127.0.0.1:1"},
        {"Origin": "null"},
        {"Origin": "https://127.0.0.1"},
        {"Origin": "http://other.invalid"},
    ):
        assert _request(server, secret, headers=headers)[0] == 403
        assert _request(server, secret, _CHOICE, headers=headers)[0] == 403
    assert _request(server, secret, _CHOICE, headers={"Origin": None})[0] == 403
    assert server.take_camera_command() is None
    host = f"localhost:{server.port()}"
    headers = {"Host": host, "Origin": "http://" + host}
    assert _request(server, secret, _CHOICE, headers=headers)[0] == 200
    assert server.take_camera_command() == _CHOICE


def test_ambiguous_request_headers_are_rejected(server):
    secret = server.enable_camera()
    server.set_camera_state(_frame())
    port = server.port()
    body = json.dumps(_AUTO).encode("ascii")
    headers = {
        "Host": f"127.0.0.1:{port}",
        "Origin": f"http://127.0.0.1:{port}",
        "Content-Length": str(len(body)),
        "Authorization": "Bearer " + secret,
        "Content-Type": "application/json",
    }
    for duplicate in headers:
        connection = http.client.HTTPConnection("127.0.0.1", port, timeout=3)
        try:
            connection.putrequest("POST", "/camera", skip_host=True)
            for name, value in headers.items():
                connection.putheader(name, value)
            connection.putheader(duplicate, headers[duplicate])
            connection.endheaders(body)
            assert connection.getresponse().status in (400, 403, 415)
        finally:
            connection.close()
    assert server.take_camera_command() is None


def test_only_small_unambiguous_json_camera_choices_are_accepted(server):
    secret = server.enable_camera()
    server.set_camera_state(_frame())
    for bad in (
        b"not-json",
        b"\xff",
        b'{"token":7,"auto":true,"auto":false}',
        b"null",
        [],
        {},
        {"auto": True},
        {**_AUTO, "auto": 1},
        {**_AUTO, "token": True},
        {**_CHOICE, "view": False},
        {**_CHOICE, "view": 2.0},
        {**_CHOICE, "view": 4},
        {**_CHOICE, "view": 5},
        {**_CHOICE, "view": 15},
        {**_CHOICE, "view": 20},
        {**_CHOICE, "plid": 255},
        {**_CHOICE, "plid": 0},
        {**_CHOICE, "plid": "3"},
        {**_CHOICE, "auto": False},
        {**_CHOICE, "suggestion": True},
        {**_CHOICE, "message": "other"},
        {"token": 31, "paused": True},
        {"token": 31, "position_ms": None},
        {**_SEEK, "position_ms": -1},
        {**_SEEK, "position_ms": 0.0},
        {**_SEEK, "position_ms": False},
        {**_SEEK, "paused": 1},
        {**_SEEK, "paused": "true"},
        {**_SEEK, "auto": False},
        {**_SEEK, "plid": 3},
        {**_SEEK, "file": "other.mpr"},
        {"token": 7, "plid": 4, "adjust": "zoom_in"},
    ):
        assert _request(server, secret, bad)[0] == 400
    assert _request(server, secret, b" " * 513)[0] == 413
    for headers in ({"Content-Type": "text/plain"}, {"Content-Type": None}):
        assert _request(server, secret, _CHOICE, headers=headers)[0] == 415
    for headers in ({"Content-Length": "-1"}, {"Transfer-Encoding": "chunked"}):
        assert _request(server, secret, _CHOICE, headers=headers)[0] == 400
    assert server.take_camera_command() is None
    # The three shots that follow the car are views like those of LFS.
    for view in (16, 17, 18, 19):
        assert _request(server, secret, {**_CHOICE, "view": view})[0] == 200
        assert server.take_camera_command() == {**_CHOICE, "view": view}


def test_native_panels_require_a_current_operator_and_an_exact_choice(server):
    secret = server.enable_camera()
    state = _frame()
    server.set_camera_state(state)
    command = {"token": 7, "hud": "cycle"}
    assert _request(server, command=command)[0] == 403
    for mode in ("tyres", "damage", "cycle", "off"):
        choice = {**command, "hud": mode}
        assert _request(server, secret, choice)[0] == 200
        assert server.take_camera_command(state["director"]) == choice
    for mode in ("F11", "pedals", "/status F9", "", True, ["tyres"], {}):
        assert _request(server, secret, {**command, "hud": mode})[0] == 400
    assert _request(server, secret, {**command, "view": 2})[0] == 400
    assert _request(server, secret, {**command, "token": 8})[0] == 409
    assert _request(server, secret, command)[0] == 200
    server.disable_camera()
    assert server.take_camera_command() is None


def test_choices_are_checked_against_the_current_session_and_consumed_once(server):
    secret = server.enable_camera()
    assert _request(server, secret, _CHOICE)[0] == 409
    state = _frame()
    server.set_camera_state(state)
    for cmd in (
        {**_AUTO, "token": 8},
        {**_CHOICE, "plid": 8},
        {**_WATCH, "plid": 4},
        {**_WATCH, "suggestion": 13},
    ):
        assert _request(server, secret, cmd)[0] == 409
    assert server.take_camera_command() is None
    for view in (0, 1, 2, 3, 255):
        command = {**_CHOICE, "view": view}
        assert _request(server, secret, command) == (200, b'{"ok":true}')
        assert server.take_camera_command() == command
        assert server.take_camera_command() is None
    assert _request(server, secret, _CHOICE)[0] == 200
    assert _request(server, secret, _AUTO)[0] == 200
    assert server.take_camera_command() == _AUTO
    assert server.take_camera_command() is None
    assert _request(server, secret, _WATCH)[0] == 200
    state["director"]["suggestions"].clear()
    server.set_camera_state(state)
    assert server.take_camera_command() is None
    assert _request(server, secret, _CHOICE)[0] == 200
    server.set_camera_state({})
    assert server.take_camera_command() is None
    assert json.loads(_request(server, secret)[1]) == _OFF


def test_replay_needs_its_own_current_grant_even_with_the_camera_paused(server, monkeypatch):
    now = 15.0
    monkeypatch.setattr(observer_server, "time", SimpleNamespace(monotonic=lambda: now))
    secret = server.enable_camera()
    server.set_camera_state(_frame())
    assert _request(server, secret, _SEEK)[0] == 409
    state = dict(_OFF, replay=_REPLAY)
    server.set_camera_state(state)
    assert json.loads(_request(server, secret)[1]) == state
    assert _request(server, command=_SEEK)[0] == 403
    assert _request(server, secret, _AUTO)[0] == 409
    assert _request(server, secret, dict(_SEEK, token=7))[0] == 409
    assert _request(server, secret, dict(_SEEK, position_ms=1201))[0] == 409
    for position in (0, 1200, None):
        command = dict(_SEEK, position_ms=position, paused=position is not None)
        assert _request(server, secret, command)[0] == 200
        assert server.take_camera_command(state["director"], replay=_REPLAY) == command
        assert server.take_camera_command() is None
    assert _request(server, secret, _SEEK)[0] == 200
    now += 1
    assert server.take_camera_command() is None
    assert _request(server, secret, _SEEK)[0] == 409
    server.disable_camera()
    server.enable_camera()
    server.set_camera_state(state)
    assert _request(server, secret, _SEEK)[0] == 403


def test_slow_motion_follows_the_same_grant_as_the_rest_of_the_transport(server, monkeypatch):
    slow = {"token": 31, "speed": 0.5}
    secret = server.enable_camera()
    server.set_camera_state(_frame())
    assert _request(server, secret, slow)[0] == 409  # a live session has none
    state = dict(_OFF, replay=_REPLAY)
    server.set_camera_state(state)
    assert _request(server, command=slow)[0] == 403
    assert _request(server, secret, dict(slow, token=7))[0] == 409
    for speed in (0, 2, 0.06, -0.5, True, "0.5", None, [0.5]):
        assert _request(server, secret, dict(slow, speed=speed))[0] == 400
    assert _request(server, secret, dict(slow, paused=False))[0] == 400
    for speed in (0.5, 0.25, 1):
        command = dict(slow, speed=speed)
        assert _request(server, secret, command)[0] == 200
        assert server.take_camera_command(state["director"], replay=_REPLAY) == command
    # The driver on camera may change. Another replay cancels what was queued.
    assert _request(server, secret, slow)[0] == 200
    server.set_camera_state(dict(_frame(), replay=_REPLAY))
    assert server.take_camera_command(_frame()["director"], replay=_REPLAY) == slow
    for changed in (dict(_REPLAY, busy=True), dict(_REPLAY, token=32), None):
        server.set_camera_state(state)
        assert _request(server, secret, slow)[0] == 200
        assert server.take_camera_command(state["director"], replay=changed) is None
        assert _request(server, secret, slow)[0] == 200
        server.set_camera_state(dict(state, replay=changed))
        assert server.take_camera_command() is None


def test_replay_event_uses_the_log_even_when_the_driver_has_left(server):
    key = server.enable_camera()
    server.set_camera_state(dict(_OFF, replay=_REPLAY))
    event = {"name": "Driver", "plid": 3, "at_ms": 620, "kind": "retired"}
    command = {"token": 31, "event_ms": 620, "event_plid": 3}
    assert _request(server, key, command)[0] == 400
    server.set_events([event])
    assert _request(server, command=command)[0] == 403
    for bad in (
        {"event_ms": 621},
        {"event_ms": 620.0},
        {"event_plid": True},
        {"event_plid": 0},
        {"event_plid": 255},
        {"name": "Other"},
        {"view": 0},
    ):
        assert _request(server, key, {**command, **bad})[0] == 400
    assert _request(server, key, command)[0] == 200
    assert server.take_camera_command(_OFF["director"], replay=_REPLAY) == {
        "token": 31,
        "position_ms": 0,
        "paused": False,
        "event": event,
    }
    server.set_events([event, dict(event, name="Other")])
    assert _request(server, key, command)[0] == 400


def test_replay_is_revalidated_on_dispatch_and_invalidated_on_reload(server):
    secret = server.enable_camera()
    state = dict(_frame(), replay=_REPLAY)
    server.set_camera_state(state)
    for changed in (
        None,
        dict(_REPLAY, busy=True),
        dict(_REPLAY, token=32),
        dict(_REPLAY, length_ms=300),
    ):
        assert _request(server, secret, _SEEK)[0] == 200
        assert server.take_camera_command(state["director"], replay=changed) is None
        assert _request(server, secret, _SEEK)[0] == 200
        server.set_camera_state(dict(state, replay=changed))
        assert _request(server, secret, _SEEK)[0] == 409
        server.set_camera_state(state)
        assert server.take_camera_command() is None
    assert _request(server, secret, _SEEK)[0] == 200
    # Driver changes and advancing playback do not change the replay identity.
    server.set_camera_state(dict(_OFF, replay=dict(_REPLAY, position_ms=810, paused=False)))
    assert server.take_camera_command(_OFF["director"], replay=_REPLAY) == _SEEK


def test_replay_post_in_flight_expires_if_the_replay_changes(server, monkeypatch):
    secret = server.enable_camera()
    state = dict(_OFF, replay=_REPLAY)
    server.set_camera_state(state)
    decode = observer_server._command

    def replace_before_queueing(body):
        server.set_camera_state(dict(state, replay=dict(_REPLAY, token=32)))
        server.set_camera_state(state)
        return decode(body)

    monkeypatch.setattr(observer_server, "_command", replace_before_queueing)
    assert _request(server, secret, _SEEK)[0] == 409
    assert server.take_camera_command() is None


def test_a_local_camera_change_supersedes_a_browser_choice_even_in_the_same_session(server):
    secret = server.enable_camera()
    state = _frame()
    server.set_camera_state(state)
    for change in ({"target": 3}, {"view": 0}, {"token": 8}, {"allowed": False}):
        director = dict(state["director"], **change)
        assert _request(server, secret, _CHOICE)[0] == 200
        assert server.take_camera_command(director) is None
        assert _request(server, secret, _AUTO)[0] == 200
        server.set_camera_state(dict(state, director=director))
        server.set_camera_state(state)
        assert server.take_camera_command() is None
    assert _request(server, secret, _WATCH)[0] == 200
    assert server.take_camera_command(dict(state["director"], suggestions=[])) is None
    assert _request(server, secret, _WATCH)[0] == 200
    server.discard_camera_command()
    assert server.take_camera_command() is None
    assert _request(server, secret, _WATCH)[0] == 200
    server.set_camera_state(state)
    assert server.take_camera_command(dict(state["director"], feedback="ok")) == _WATCH


@pytest.mark.parametrize("local_click", [True, False])
def test_post_in_flight_cannot_undo_a_local_action_or_a_round_trip_view_change(
    server, monkeypatch, local_click
):
    secret = server.enable_camera()
    state = _frame()
    server.set_camera_state(state)
    decode = observer_server._command

    def change_before_queueing(body):
        if local_click:
            server.discard_camera_command()
        else:
            server.set_camera_state(dict(state, director=dict(state["director"], view=3)))
            server.set_camera_state(state)
        return decode(body)

    with monkeypatch.context() as patch:
        patch.setattr(observer_server, "_command", change_before_queueing)
        assert _request(server, secret, _CHOICE)[0] == 409
    assert server.take_camera_command() is None
    assert _request(server, secret, _CHOICE)[0] == 200
    assert server.take_camera_command() == _CHOICE


def test_delayed_choices_and_stale_controls_expire_independently(server, monkeypatch):
    now = 15.0
    monkeypatch.setattr(observer_server, "time", SimpleNamespace(monotonic=lambda: now))
    secret = server.enable_camera()
    server.set_camera_state(_frame())
    assert _request(server, secret, _CHOICE)[0] == 200
    now += 0.25
    server.set_camera_state(_frame())
    now += 0.25
    assert server.take_camera_command() is None
    assert _request(server, secret, _AUTO)[0] == 200
    now += 0.25
    assert server.take_camera_command() is None
    assert _request(server, secret, _CHOICE)[0] == 409
    assert json.loads(_request(server, secret)[1]) == _OFF


def test_every_new_grant_revocation_and_restart_discard_access_and_pending_choices(server):
    first = server.enable_camera()
    server.set_camera_state(_frame())
    assert _request(server, first, _AUTO)[0] == 200
    second = server.enable_camera()
    assert second != first and server.take_camera_command() is None
    assert _request(server, first)[0] == 403
    assert _request(server, first, _CHOICE)[0] == 403
    server.set_camera_state(_frame())
    assert _request(server, second, _WATCH)[0] == 200
    server.disable_camera()
    assert _request(server, second)[0] == 403
    assert _request(server, second, _CHOICE)[0] == 403
    assert server.take_camera_command() is None
    third = server.enable_camera()
    server.set_camera_state(_frame())
    assert _request(server, third, _CHOICE)[0] == 200
    server.start(0)
    assert server.take_camera_command() is None
    assert _request(server, third)[0] == 403
    assert _request(server, third, _CHOICE)[0] == 403
    assert _request(server, command=_CHOICE)[0] == 501


@pytest.mark.parametrize("command", [_CHOICE, _SEEK])
def test_switching_to_engineer_revokes_pending_controls_even_on_a_quick_return(server, command):
    secret = server.enable_camera()
    frame = dict(_frame(), replay=_REPLAY)
    server.set_camera_state(frame)
    assert _request(server, secret, command)[0] == 200
    server.set_state({"me": {"row": 0}})
    assert server.take_camera_command(frame["director"], replay=_REPLAY) is None
    assert _request(server, secret)[0] == 403
    server.set_state({"me": None})
    server.set_camera_state(frame)
    assert _request(server, secret, command)[0] == 403
    fresh = server.enable_camera()
    server.set_camera_state(frame)
    assert _request(server, fresh, command)[0] == 200


def test_empty_spectator_frame_during_a_replay_seek_preserves_the_camera_link(server):
    secret = server.enable_camera()
    server.set_camera_state(dict(_frame(), replay=_REPLAY))
    server.set_state({"live": False, "me": None, "rows": []})
    server.set_camera_state(_OFF)
    assert json.loads(_request(server, secret)[1]) == _OFF
    server.set_state({"live": True, "me": None})
    server.set_camera_state(_frame())
    assert _request(server, secret, _CHOICE)[0] == 200


def test_revoking_during_a_request_prevents_delivery_to_the_next_operator(server, monkeypatch):
    secret = server.enable_camera()
    server.set_camera_state(_frame())
    decode = observer_server._command

    def replace_before_queueing(body):
        server.disable_camera()
        server.enable_camera()
        server.set_camera_state(_frame())
        return decode(body)

    monkeypatch.setattr(observer_server, "_command", replace_before_queueing)
    assert _request(server, secret, _CHOICE)[0] == 403
    assert server.take_camera_command() is None


def test_the_cameras_beside_the_track_take_an_exact_request_from_a_current_operator(server):
    secret = server.enable_camera()
    state = _frame()
    server.set_camera_state(state)
    command = {"token": 7, "track_cameras": "off"}
    assert _request(server, command=command)[0] == 403
    for change in ("off", "all"):
        choice = {**command, "track_cameras": change}
        assert _request(server, secret, choice)[0] == 200
        assert server.take_camera_command(state["director"]) == choice
    for change in ("on", "", True, 1, ["off"], None, {}):
        assert _request(server, secret, {**command, "track_cameras": change})[0] == 400
    assert _request(server, secret, {**command, "view": 19})[0] == 400
    assert _request(server, secret, {**command, "plid": 2})[0] == 400
    assert _request(server, secret, {**command, "token": 8})[0] == 409
