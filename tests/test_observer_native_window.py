"""Window-only video. All Win32, frame and codec calls are fakes, including on Windows."""

import ctypes
import math
import sys
import threading
from contextlib import ExitStack, closing
from types import SimpleNamespace
from unittest.mock import Mock, call

import numpy as np
import pytest

from lfs_telemetry.app import observer_native_window as native


@pytest.fixture
def api(monkeypatch):
    user = Mock()
    kernel = Mock()
    user.FindWindowExW.side_effect = [51, None]

    def owner(hwnd, pointer):
        pointer.value = 123
        return True

    def image(process, flags, buffer, size):
        buffer.value = r"C:\Games\LFS.exe"
        return True

    user.GetWindowThreadProcessId.side_effect = owner
    kernel.OpenProcess.return_value = 57
    kernel.QueryFullProcessImageNameW.side_effect = image
    win = Mock()
    win.WinDLL.side_effect = [user, kernel]
    win.byref.side_effect = lambda value: value
    win.create_unicode_buffer = ctypes.create_unicode_buffer
    monkeypatch.setattr(native, "sys", SimpleNamespace(platform="win32"))
    monkeypatch.setattr(native, "ctypes", win)
    return user, kernel


def test_window_identity_requires_exact_title_and_executable(api):
    user, kernel = api
    assert native._game() == (51, 123)
    assert user.FindWindowExW.call_args_list == [
        call(None, None, None, "Live for Speed"),
        call(None, 51, None, "Live for Speed"),
    ]
    kernel.OpenProcess.assert_called_once_with(0x1000, False, 123)
    kernel.CloseHandle.assert_called_once_with(57)


@pytest.mark.parametrize("reason", ["missing", "ambiguous", "owner", "denied", "query", "impostor"])
def test_uncertain_window_identity_is_rejected(api, reason):
    user, kernel = api
    if reason == "missing":
        user.FindWindowExW.side_effect = [None]
    elif reason == "ambiguous":
        user.FindWindowExW.side_effect = [51, 81]
    elif reason == "owner":
        user.GetWindowThreadProcessId.side_effect = lambda *_: 0
    elif reason == "denied":
        kernel.OpenProcess.return_value = None
    elif reason == "query":
        kernel.QueryFullProcessImageNameW.side_effect = lambda *_: False
    else:

        def other_name(process, flags, buffer, size):
            buffer.value = r"C:\Programs\NotLFS.exe"
            return True

        kernel.QueryFullProcessImageNameW.side_effect = other_name
    with pytest.raises(RuntimeError):
        native._game()
    if reason in ("query", "impostor"):
        kernel.CloseHandle.assert_called_once_with(57)
    else:
        kernel.CloseHandle.assert_not_called()


def test_no_capture_outside_windows(monkeypatch):
    monkeypatch.setattr(native, "sys", SimpleNamespace(platform="linux"))
    with pytest.raises(RuntimeError):
        native.GameWindow()


@pytest.fixture
def source(monkeypatch):
    capture = Mock()
    control = capture.start_free_threaded.return_value
    control.is_finished.return_value = False
    make = Mock(return_value=capture)
    cv = Mock()
    # A packed I420 array has one full-height luma plane and two quarter
    # planes. Preserve test markers without requiring a real video library.
    cv.cvtColor.side_effect = lambda pixels, mode: np.concatenate(
        (pixels[:, :, 0], pixels[::2, :, 1])
    )
    clock = Mock(return_value=100.0)
    monkeypatch.setitem(sys.modules, "windows_capture", SimpleNamespace(WindowsCapture=make))
    monkeypatch.setitem(sys.modules, "cv2", cv)
    monkeypatch.setattr(native, "time", SimpleNamespace(monotonic=clock))
    monkeypatch.setattr(
        native, "sys", SimpleNamespace(getwindowsversion=lambda: SimpleNamespace(build=26100))
    )
    monkeypatch.setattr(native, "_game", lambda: (51, 123))
    frames = [{"width": 10, "height": 9, "left": 1, "right": 1, "top": 2, "bottom": 1}]
    monkeypatch.setattr(native, "window_frames", lambda: frames)
    return SimpleNamespace(
        make=make,
        capture=capture,
        control=control,
        frames=frames,
        clock=clock,
        cv=cv,
        frame=SimpleNamespace(frame_buffer=np.zeros((9, 10, 4), dtype=np.uint8)),
        internal=Mock(),
    )


def test_frame_uses_only_game_client_and_owns_its_pixels_after_native_unmap(source):
    view = native.GameWindow()
    source.make.assert_called_once_with(
        window_hwnd=51, cursor_capture=False, minimum_update_interval=20
    )
    assert view.pid == 123 and view.read() is None
    assert source.capture.closed_handler is not None
    pixels = source.frame.frame_buffer
    pixels[:] = 255
    pixels[2:8, 1:9] = [12, 24, 36, 0]
    source.capture.frame_handler(source.frame, source.internal)
    pixels[:] = 0
    result = view.read()
    assert result is not None and result.shape == (9, 8)
    assert result.dtype == np.uint8 and result.flags.c_contiguous
    assert view.pixel_format == "yuv420p"
    assert source.cv.cvtColor.call_args.args[1] == source.cv.COLOR_BGRA2YUV_I420
    assert np.all(result[:6] == 12) and np.all(result[6:] == 24)
    source.cv.resize.assert_not_called()
    assert view.read() is None
    view.close()
    view.close()
    source.control.stop.assert_called_once()
    assert source.capture.frame_handler is source.capture.closed_handler is None
    with pytest.raises(RuntimeError):
        view.read()


@pytest.mark.parametrize(
    ("width", "height", "result"),
    [
        (1920, 1080, (1920, 1080)),
        (2180, 1269, (1856, 1080)),
        (3840, 1080, (1920, 540)),
        (1440, 1080, (1440, 1080)),
        (1080, 1920, (608, 1080)),
        (1280, 720, (1280, 720)),
        (1024, 576, (1024, 576)),
        (701, 477, (700, 476)),
        (128, 240, (128, 240)),
    ],
)
def test_both_routes_limit_to_1080p_without_enlarging_or_stretching(width, height, result):
    assert native._size(width, height) == result
    assert native._size(width, height, remote=True) == result


@pytest.mark.parametrize("lan_first", [False, True])
def test_mixed_readers_share_1080p30_on_a_jittery_60_hz_window(source, lan_first):
    source.frame.frame_buffer = np.zeros((1440, 2560, 4), dtype=np.uint8)
    source.frames[0].update(width=2560, height=1440, top=0, bottom=0, left=0, right=0)
    source.cv.resize.return_value = np.zeros((1080, 1920, 4), dtype=np.uint8)
    with ExitStack() as stack:
        first = stack.enter_context(closing(native.GameWindow(remote=not lan_first)))
        second = stack.enter_context(closing(native.GameWindow(remote=lan_first)))
        lan, remote = (first, second) if lan_first else (second, first)
        other = stack.enter_context(closing(native.GameWindow(remote=True)))
        assert lan.fps == remote.fps == other.fps == 30
        source.make.assert_called_once()
        # Model the Windows callback limit before the shared capture clock.
        interval = source.make.call_args.kwargs["minimum_update_interval"] / 1000
        last = 0.0
        frames = []
        for i in range(60):
            now = 100.0 + i / 60 + (0.001 if i % 4 == 2 else 0)
            source.clock.return_value = now
            if now - last >= interval:
                source.capture.frame_handler(source.frame, source.internal)
                last = now
            picture = remote.read()
            assert other.read() is lan.read() is picture
            if picture is not None:
                assert picture.shape == (1620, 1920) and not picture.flags.writeable
                frames.append(i)
        assert frames == list(range(0, 60, 2))
        assert source.cv.resize.call_args.args[1] == (1920, 1080)
        assert source.cv.resize.call_count == source.cv.cvtColor.call_count == 30
        remote.close()
        other.close()
        source.clock.return_value += 1
        source.capture.frame_handler(source.frame, source.internal)
        assert source.cv.resize.call_count == source.cv.cvtColor.call_count == 31
        assert lan.read().shape == (1620, 1920)
    source.control.stop.assert_called_once()


@pytest.mark.parametrize("hz", [40, 43, 45, 48, 50])
def test_intermediate_callback_rates_do_not_halve_capture_throughput(source, hz):
    with closing(native.GameWindow()) as window:
        for tick in range(4 * hz):
            source.clock.return_value = 100.0 + tick / hz
            source.capture.frame_handler(source.frame, source.internal)
        assert source.cv.cvtColor.call_count == 4 * window.fps


@pytest.mark.parametrize("hz", [24, 30, 40, 43, 45, 48, 50, 59.94, 60, 120])
@pytest.mark.parametrize("phase", [0.0, 0.007, 0.023])
async def test_capture_and_reader_keep_phase_on_irregular_callbacks(source, monkeypatch, hz, phase):
    pytest.importorskip("aiortc")
    from lfs_telemetry.app import observer_native as sender

    start = source.clock.return_value
    now = start + phase
    tick = 0

    async def advance(seconds):
        nonlocal now, tick
        now += seconds
        while True:
            at = start + tick / hz + 0.0015 * math.sin(tick * 1.14)
            if at > now:
                return
            source.clock.return_value = at
            source.frame.frame_buffer[:] = tick % 256
            source.capture.frame_handler(source.frame, source.internal)
            tick += 1

    loop = SimpleNamespace(time=lambda: now)
    monkeypatch.setattr(
        sender, "asyncio", SimpleNamespace(get_running_loop=lambda: loop, sleep=advance)
    )
    with closing(native.GameWindow()) as window:
        track = sender._video_track(window, window.fps)
        try:
            stamps = []
            for frame in range(150):
                image = await track.recv()
                stamps.append(image.pts)
                # The time spent encoding and sending varies independently.
                await advance(0.016 + 0.004 * math.sin(frame))
            elapsed = (stamps[-1] - stamps[0]) / 90000
            assert elapsed == pytest.approx((len(stamps) - 1) / min(30, hz), abs=0.05)
            assert min(np.diff(stamps)) > 0
            assert len(stamps) <= source.cv.cvtColor.call_count <= len(stamps) + 1
        finally:
            track.stop()


def test_capture_resumes_on_a_fresh_clock_without_converting_a_backlog(source):
    with closing(native.GameWindow()) as window:
        for at, value in [(0, 1), (0.04, 2), (3.0, 3), (3.02, 4)]:
            source.clock.return_value = 100 + at
            source.frame.frame_buffer[:] = value
            source.capture.frame_handler(source.frame, source.internal)
        assert np.all(window.read() == 3)
        assert window.read() is None
        assert source.cv.cvtColor.call_count == 3


@pytest.mark.parametrize(("width", "height"), [(1280, 720), (1920, 1080)])
def test_borderless_window_skips_resize_and_drops_transitional_frames(source, width, height):
    view = native.GameWindow()
    source.frame.frame_buffer = np.zeros((height, width, 4), dtype=np.uint8)
    source.capture.frame_handler(source.frame, source.internal)
    assert view.read() is None
    source.cv.resize.assert_not_called()
    source.frames[0].update(width=width, height=height, top=0, bottom=0, left=0, right=0)
    source.clock.return_value += 0.1
    source.capture.frame_handler(source.frame, source.internal)
    assert view.read().shape == (height * 3 // 2, width)
    source.cv.resize.assert_not_called()
    view.close()


def test_slow_consumer_keeps_only_the_newest_frame_and_limits_conversions(source):
    view = native.GameWindow()
    for i in range(60):
        source.clock.return_value = 100 + i / 60
        source.frame.frame_buffer[:] = i
        source.capture.frame_handler(source.frame, source.internal)
    assert source.cv.cvtColor.call_count == 30
    assert np.all(view.read() == 58)
    assert view.read() is None
    view.close()


def test_two_viewers_share_conversion_but_read_and_disconnect_independently(source):
    lifecycle = []

    def open_capture():
        lifecycle.append(threading.get_ident())
        return source.control

    source.capture.start_free_threaded.side_effect = open_capture
    source.control.stop.side_effect = lambda: lifecycle.append(threading.get_ident())
    with ExitStack() as stack:
        first = stack.enter_context(closing(native.GameWindow()))
        second = stack.enter_context(closing(native.GameWindow()))
        for i in range(60):
            source.clock.return_value = 100 + i / 60
            source.frame.frame_buffer[:] = i
            source.capture.frame_handler(source.frame, source.internal)
            if i % 2 == 0:
                pixels = first.read()
                assert np.all(pixels == i) and not pixels.flags.writeable
                assert first.read() is None

        assert second.read() is pixels
        assert second.read() is None
        source.make.assert_called_once()
        assert source.cv.cvtColor.call_count == 30
        first.close()
        first.close()
        source.control.stop.assert_not_called()
        source.clock.return_value += 1
        source.capture.frame_handler(source.frame, source.internal)
        assert np.all(second.read() == 59)
        with pytest.raises(RuntimeError):
            first.read()
    source.control.stop.assert_called_once()
    assert lifecycle[0] == lifecycle[1] != threading.get_ident()
    assert native._current is None


@pytest.mark.parametrize("remote", [False, True])
def test_join_or_reconnect_never_reads_an_earlier_or_in_flight_frame(source, remote):
    with ExitStack() as stack:
        first = stack.enter_context(closing(native.GameWindow()))
        source.capture.frame_handler(source.frame, source.internal)
        second = stack.enter_context(closing(native.GameWindow(remote=remote)))
        assert second.read() is None
        second.close()
        readers = []

        def reconnect(pixels, mode):
            readers.append(stack.enter_context(closing(native.GameWindow(remote=remote))))
            return pixels[:, :, :3].copy()

        convert = source.cv.cvtColor.side_effect
        source.cv.cvtColor.side_effect = reconnect
        source.clock.return_value += 1
        source.capture.frame_handler(source.frame, source.internal)
        assert first.read() is not None
        assert readers[0].read() is None
        source.cv.cvtColor.side_effect = convert
        source.clock.return_value += 1
        source.capture.frame_handler(source.frame, source.internal)
        assert readers[0].read() is first.read()
        source.make.assert_called_once()
    source.control.stop.assert_called_once()


@pytest.mark.parametrize("reason", ["closed", "changed"])
def test_late_close_of_replaced_capture_never_stops_new_stream(source, monkeypatch, reason):
    with ExitStack() as stack:
        old = stack.enter_context(closing(native.GameWindow()))
        if reason == "closed":
            source.capture.closed_handler()
        else:
            monkeypatch.setattr(native, "_game", lambda: (52, 124))
        replacement = source.make.return_value = Mock()
        control = replacement.start_free_threaded.return_value
        control.is_finished.return_value = False
        fresh = stack.enter_context(closing(native.GameWindow()))
        assert source.make.call_count == 2
        with pytest.raises(RuntimeError):
            old.read()
        old.close()
        source.control.stop.assert_called_once()
        again = stack.enter_context(closing(native.GameWindow()))
        assert source.make.call_count == 2
        replacement.frame_handler(source.frame, source.internal)
        frame = fresh.read()
        assert frame is not None and frame is again.read()
        control.stop.assert_not_called()
    control.stop.assert_called_once()


def test_identity_failure_revokes_all_readers_even_if_the_title_returns(source, monkeypatch):
    with closing(native.GameWindow()) as first, closing(native.GameWindow()) as second:
        source.capture.frame_handler(source.frame, source.internal)
        with monkeypatch.context() as patch:
            patch.setattr(native, "_game", Mock(side_effect=RuntimeError("ambiguous")))
            with pytest.raises(RuntimeError, match="ambiguous"):
                first.read()
        with pytest.raises(RuntimeError, match="ended"):
            second.read()
    source.control.stop.assert_called_once()


@pytest.mark.parametrize("cause", ["closed", "finished", "handle", "pid", "conversion"])
def test_stop_and_window_replacement_invalidate_pending_pixels(source, monkeypatch, cause):
    view = native.GameWindow()
    source.capture.frame_handler(source.frame, source.internal)
    if cause == "closed":
        source.capture.closed_handler()
    elif cause == "finished":
        source.control.is_finished.return_value = True
        assert view._source._ended.wait(2)
    elif cause == "handle":
        monkeypatch.setattr(native, "_game", lambda: (52, 123))
    elif cause == "pid":
        monkeypatch.setattr(native, "_game", lambda: (51, 999))
    else:
        source.clock.return_value += 1
        source.cv.cvtColor.side_effect = ValueError()
        source.capture.frame_handler(source.frame, source.internal)
        source.internal.stop.assert_called_once()
    with pytest.raises(RuntimeError):
        view.read()
    view.close()


def test_capture_failure_releases_callbacks_and_never_tries_a_monitor(source):
    source.capture.start_free_threaded.side_effect = OSError("unsupported")
    with pytest.raises(RuntimeError):
        native.GameWindow()
    source.make.assert_called_once()
    assert source.capture.frame_handler is source.capture.closed_handler is None
