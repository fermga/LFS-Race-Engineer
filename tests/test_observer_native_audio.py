"""LFS process audio lifecycle tests using no Windows device or sound output."""

from __future__ import annotations

import ctypes as c
import struct
import threading
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from lfs_telemetry.app import observer_native_audio as audio


def _windows(monkeypatch):
    platform = SimpleNamespace(
        platform="win32", getwindowsversion=lambda: SimpleNamespace(build=26100)
    )
    monkeypatch.setattr(audio, "sys", platform)
    api = Mock()
    api.OpenProcess.return_value = 7
    api.WaitForSingleObject.return_value = 258
    api.CoInitializeEx.return_value = 0

    def name(handle, flags, path, size):
        path.value = r"C:\Games\LFS.exe"
        return True

    api.QueryFullProcessImageNameW.side_effect = name
    monkeypatch.setattr(audio, "_library", lambda dll: api)
    return api


def test_rejects_bad_pid_unsupported_windows_and_non_game_before_activation(monkeypatch):
    api = _windows(monkeypatch)
    for bad in (0, -1, 2**32, True, 4.5):
        with pytest.raises(RuntimeError):
            audio.GameAudio(bad)
    monkeypatch.setattr(audio.sys, "getwindowsversion", lambda: SimpleNamespace(build=19045))
    with pytest.raises(OSError):
        audio.GameAudio(7)
    assert not api.OpenProcess.called
    api = _windows(monkeypatch)
    api.QueryFullProcessImageNameW.side_effect = None
    api.QueryFullProcessImageNameW.return_value = False
    with pytest.raises(OSError):
        audio.GameAudio(7)
    api.CloseHandle.assert_called_once()
    assert not api.ActivateAudioInterfaceAsync.called

    def wrong_game(handle, flags, path, size):
        path.value = r"C:\Games\OtherLFS.exe"
        return True

    api.QueryFullProcessImageNameW.side_effect = wrong_game
    with pytest.raises(OSError):
        audio.GameAudio(7)
    assert not api.ActivateAudioInterfaceAsync.called


def test_only_activation_request_is_pid_loopback_and_errors_release_owned_handles(monkeypatch):
    api = _windows(monkeypatch)

    def rejected(device, iid, prop, callback, operation):
        assert device == r"VAD\Process_Loopback"
        assert iid == audio._CLIENT
        assert prop._obj.variant == 65
        params = c.string_at(prop._obj.data, prop._obj.size)
        assert struct.unpack("<III", params) == (1, 321, 0)
        return -1

    api.ActivateAudioInterfaceAsync.side_effect = rejected
    with pytest.raises(OSError, match="FFFFFFFF"):
        audio.GameAudio(321)
    api.ActivateAudioInterfaceAsync.assert_called_once()
    api.CoUninitialize.assert_called_once()
    api.CloseHandle.assert_called_once()
    assert not audio._callbacks


def test_late_activation_callback_remains_valid_through_last_native_release(monkeypatch):
    api = _windows(monkeypatch)
    address = 0

    def activate(device, iid, prop, callback, operation):
        nonlocal address
        address = c.addressof(callback._obj)
        audio._add_ref(address)
        callback._obj.done.wait = lambda timeout: False
        return 0

    api.ActivateAudioInterfaceAsync.side_effect = activate
    with pytest.raises(OSError, match="timed out"):
        audio.GameAudio(321)
    assert address in audio._callbacks
    assert audio._complete(address, None) == 0
    assert audio._callbacks[address].done.is_set()
    assert audio._release(address) == 0
    assert not audio._callbacks


def test_revoking_during_activation_stops_waiting_and_keeps_late_callback_safe(monkeypatch):
    api = _windows(monkeypatch)
    stop = threading.Event()
    address = 0
    waits = []

    def wait(timeout):
        waits.append(timeout)
        stop.set()
        return False

    def activate(device, iid, prop, callback, operation):
        nonlocal address
        address = c.addressof(callback._obj)
        audio._add_ref(address)
        callback._obj.done.wait = wait
        return 0

    api.ActivateAudioInterfaceAsync.side_effect = activate
    with pytest.raises(InterruptedError):
        audio.GameAudio(321, stop)
    assert waits == [0.05]
    api.CloseHandle.assert_called_once()
    api.CoUninitialize.assert_called_once()
    assert audio._complete(address, None) == 0
    assert audio._release(address) == 0
    assert not audio._callbacks


@pytest.mark.parametrize("silent", [False, True])
def test_ready_packet_copied_before_release_and_silence_ignores_invalid_data(monkeypatch, silent):
    calls = []
    data = c.create_string_buffer(b"abcdefgh")

    def packet(capture, slot, *args):
        calls.append(slot)
        if slot == 5:
            args[0]._obj.value = 2
        if slot == 3:
            args[0]._obj.value = None if silent else c.addressof(data)
            args[1]._obj.value = 2
            args[2]._obj.value = 2 if silent else 0
        if slot == 4:
            assert args[0].value == 2
            data.value = b""
        return 0

    monkeypatch.setattr(audio, "_call", packet)
    assert audio._packet(c.c_void_p(1)) == (bytes(8) if silent else b"abcdefgh")
    assert calls == [5, 3, 4]


@pytest.mark.parametrize("available", [False, True])
def test_empty_buffer_returns_immediately_without_release(monkeypatch, available):
    def packet(capture, slot, *args):
        if slot == 5:
            args[0]._obj.value = int(available)
            return 0
        assert slot == 3
        return 0x08890001

    monkeypatch.setattr(audio, "_call", packet)
    assert audio._packet(c.c_void_p(1)) == b""


def test_stream_format_freshness_termination_and_repeat_close(monkeypatch):
    api = _windows(monkeypatch)
    calls = []

    def activated(pid, client, stop):
        client.value = 10

    def call(obj, slot, *args):
        calls.append((obj.value, slot))
        if slot == 3:
            assert args[1].value == 0x20000
            assert struct.unpack("<HHIIHHH", args[4]) == (1, 2, 48000, 192000, 4, 16, 0)
        if slot == 14:
            assert args[0] == audio._CAPTURE
            args[1]._obj.value = 11
        return 0

    monkeypatch.setattr(audio, "_activate", activated)
    monkeypatch.setattr(audio, "_call", call)
    chunks = iter([b"A" * audio._MAX_BYTES, b"last", b"", b""])
    monkeypatch.setattr(audio, "_packet", lambda capture: next(chunks))
    source = audio.GameAudio(321)
    assert source.read() == b"A" * (audio._MAX_BYTES - 4) + b"last"
    assert source.read() == b""
    api.WaitForSingleObject.return_value = 0
    with pytest.raises(OSError, match="LFS has stopped"):
        source.read()
    source.close()
    source.close()
    assert source.read() == b""
    assert calls == [(10, 3), (10, 14), (10, 10), (10, 11), (11, 2), (10, 2)]
    api.CoUninitialize.assert_called_once()
    api.CloseHandle.assert_called_once()
