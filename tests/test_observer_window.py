"""Local-only window geometry. No real window, game or network access required."""

import json
from ctypes.wintypes import RECT
from types import SimpleNamespace
from unittest.mock import Mock, call

import pytest

from lfs_telemetry.app import observer_server, observer_window
from tests.test_observer_camera_access import _request


@pytest.mark.parametrize("scale", [1, 1.25, 1.5, 1.75, 2, 2.25])
def test_frames_use_measured_physical_insets_even_on_a_secondary_monitor(scale):
    # Synthetic decoration sizes, including invisible resize handles.
    trim, bar, handle = round(2 * scale), round(27 * scale), round(7 * scale)
    width, height = 1531, 851
    x, y = -1840, -315
    client = RECT(x, y, x + width, y + height)

    def with_border(side):
        return RECT(x - side, y - bar, x + width + side, y + height + side)

    def expected(side, top):
        return {
            "width": width + 2 * side,
            "height": height + side + top,
            "left": side,
            "top": top,
            "right": side,
            "bottom": side,
        }

    assert observer_window._frames(client, with_border(trim), with_border(handle)) == [
        expected(trim, bar),
        expected(handle, bar),
        expected(0, 0),
    ]


def test_maximized_and_borderless_variants_do_not_crop_the_client_twice():
    client = RECT(0, 0, 1920, 1080)
    bare = {"width": 1920, "height": 1080, "left": 0, "top": 0, "right": 0, "bottom": 0}
    assert observer_window._frames(client, client, client) == [bare]
    assert observer_window._frames(client, None, client) == [bare]
    assert observer_window._frames(client, client, RECT(-8, -8, 1928, 1088)) == [
        bare,
        {"width": 1936, "height": 1096, "left": 8, "top": 8, "right": 8, "bottom": 8},
    ]
    assert observer_window._frames(client, RECT(50, 0, 1970, 1080), None) == [bare]
    assert observer_window._frames(RECT(0, 0, 0, 0), client) == []


@pytest.fixture
def win32(monkeypatch):
    user = Mock()
    user.SetThreadDpiAwarenessContext.return_value = 123
    user.FindWindowExW.side_effect = [42, None]
    user.IsWindowVisible.return_value = 1
    user.IsIconic.return_value = 0

    def measure(_hwnd, rect):
        rect.right, rect.bottom = 1280, 720
        return 1

    user.GetClientRect.side_effect = measure
    user.GetWindowRect.side_effect = measure
    user.MapWindowPoints.return_value = 0  # full screen at the origin
    # Simulate an unavailable DWM call. The rest of user32 is enough.
    api = Mock()
    api.WinDLL.side_effect = [user, OSError()]
    api.byref.side_effect = lambda x: x
    api.get_last_error.return_value = 0
    monkeypatch.setattr(observer_window, "sys", SimpleNamespace(platform="win32"))
    monkeypatch.setattr(observer_window, "ctypes", api)
    return user, api


def test_zero_offset_at_screen_origin_is_success_and_restores_thread_dpi(win32):
    user, api = win32
    assert observer_window.window_frames() == [
        {"width": 1280, "height": 720, "left": 0, "top": 0, "right": 0, "bottom": 0},
    ]
    user.FindWindowExW.assert_any_call(None, None, None, "Live for Speed")
    api.set_last_error.assert_called_once_with(0)
    assert user.SetThreadDpiAwarenessContext.call_args_list == [call(-4), call(123)]


@pytest.mark.parametrize("failure", ["missing", "ambiguous", "hidden", "minimized", "map", "error"])
def test_failed_measurement_never_leaves_the_thread_in_a_different_dpi_mode(win32, failure):
    user, api = win32
    if failure == "missing":
        user.FindWindowExW.side_effect = [None]
    elif failure == "ambiguous":
        user.FindWindowExW.side_effect = [42, 43]
    elif failure == "hidden":
        user.IsWindowVisible.return_value = 0
    elif failure == "minimized":
        user.IsIconic.return_value = 1
    elif failure == "map":
        api.get_last_error.return_value = 1
    else:
        user.GetClientRect.side_effect = OSError()
    assert observer_window.window_frames() == []
    assert user.SetThreadDpiAwarenessContext.call_args_list == [call(-4), call(123)]


@pytest.fixture
def local(monkeypatch):
    read = Mock(return_value=[])
    monkeypatch.setattr(observer_server, "window_frames", read)
    server = observer_server.ObserverServer()
    server.start(0)
    try:
        yield server, read
    finally:
        server.stop()


def test_only_the_local_browser_can_query_fresh_frames_without_camera_permission(local):
    server, read = local
    assert _request(server, path="/window.json") == (200, b'{"frames":[]}')
    read.return_value = observer_window._frames(RECT(51, 61, 131, 111))
    headers = {"Host": f"localhost:{server.port()}"}
    status, data = _request(server, path="/window.json", headers=headers)
    assert status == 200 and json.loads(data) == {"frames": read.return_value}
    assert read.call_count == 2
    assert b'"frames"' not in _request(server, path="/state.json")[1]


def test_wrong_host_port_origin_or_path_never_queries_windows(local):
    server, read = local
    for headers in (
        {"Host": f"192.0.2.3:{server.port()}"},
        {"Host": f"other.invalid:{server.port()}"},
        {"Host": "127.0.0.1:1"},
        {"Origin": "http://other.invalid"},
        {"Forwarded": "for=192.0.2.3"},
        {"X-Forwarded-For": "127.0.0.1"},
    ):
        assert _request(server, path="/window.json", headers=headers)[0] == 403
    assert _request(server, path="/window.json?title=other")[0] == 404
    assert _request(server, path="/window.json", method="POST")[0] == 501
    read.assert_not_called()


def test_remote_peer_with_a_loopback_host_still_gets_no_geometry(local, monkeypatch):
    server, read = local
    # Model a LAN peer without opening a socket on an external interface.
    accept = server._server.get_request

    def peer():
        sock, (_host, port) = accept()
        return sock, ("192.0.2.2", port)

    monkeypatch.setattr(server._server, "get_request", peer)
    secret = server.enable_camera()
    assert _request(server, secret, path="/window.json")[0] == 403
    read.assert_not_called()
