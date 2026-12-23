"""On-demand Windows Graphics Capture of a single verified Live for Speed window.

The game keeps rendering normally. No monitor, input, game files, or browser
capture permissions are involved. A slow viewer can only miss old frames.
"""

from __future__ import annotations

import ctypes
import logging
import ntpath
import sys
import threading
import time
from ctypes import wintypes
from typing import Any

import numpy as np

from .observer_window import window_frames

_LOG = logging.getLogger(__name__)
_TITLE = "Live for Speed"
_QUERY_LIMITED_INFORMATION = 0x1000
_FPS = 30


def _game() -> tuple[int, int]:
    """Fail closed on title collisions, access errors and unrelated windows."""
    if sys.platform != "win32":
        raise RuntimeError("Window capture requires Windows")
    user = ctypes.WinDLL("user32", use_last_error=True)
    find = user.FindWindowExW
    find.argtypes = [wintypes.HWND, wintypes.HWND, wintypes.LPCWSTR, wintypes.LPCWSTR]
    find.restype = wintypes.HWND
    hwnd = find(None, None, None, _TITLE)
    pid = wintypes.DWORD()
    owner = user.GetWindowThreadProcessId
    owner.argtypes = [wintypes.HWND, wintypes.LPDWORD]
    owner.restype = wintypes.DWORD
    if not hwnd or find(None, hwnd, None, _TITLE) or not owner(hwnd, ctypes.byref(pid)):
        raise RuntimeError("Expected one Live for Speed window")
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    query = kernel.QueryFullProcessImageNameW
    query.argtypes = [wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR, wintypes.LPDWORD]
    query.restype = wintypes.BOOL
    open_process = kernel.OpenProcess
    open_process.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    open_process.restype = wintypes.HANDLE
    close = kernel.CloseHandle
    close.argtypes = [wintypes.HANDLE]
    close.restype = wintypes.BOOL
    process = open_process(_QUERY_LIMITED_INFORMATION, False, pid.value)
    if not process:
        raise RuntimeError("Cannot verify the Live for Speed process")
    try:
        path = ctypes.create_unicode_buffer(32768)
        size = wintypes.DWORD(len(path))
        if (
            not query(process, 0, path, ctypes.byref(size))
            or ntpath.basename(path.value).lower() != "lfs.exe"
        ):
            raise RuntimeError("The selected window does not belong to LFS")
    finally:
        close(process)
    return hwnd, pid.value


def _client(pixels: np.ndarray) -> np.ndarray | None:
    """Match the current physical frame exactly, dropping transitional sizes."""
    height, width = pixels.shape[:2]
    for f in window_frames():
        if (width, height) == (f["width"], f["height"]):
            return pixels[f["top"] : height - f["bottom"], f["left"] : width - f["right"]]
    return None


def _size(width: int, height: int, *, remote: bool = False, limit: int = 1080) -> tuple[int, int]:
    """Keep both dimensions even, without stretching or enlarging the client."""
    scale = min(limit * 16 / (9 * width), limit / height, 1)
    return min(width // 2, round(width * scale / 2)) * 2, min(
        height // 2, round(height * scale / 2)
    ) * 2


class _Capture:
    """One free-threaded HWND capture, even when LAN and Internet viewers overlap."""

    def __init__(self, identity: tuple[int, int]) -> None:
        self.identity = identity
        self._lock = threading.Lock()
        self._viewers = 0
        self._due = 0.0
        self._frame: tuple[int, np.ndarray] | None = None
        self._sequence = 0
        self._ended = threading.Event()
        self._ready = threading.Event()
        # A second reader can outlive the sender that opened the window.
        # Keep the native control on the same thread for its whole lifetime.
        self._owner = threading.Thread(target=self._run, daemon=True, name="observer-window")
        self._owner.start()
        if not self._ready.wait(5) or not self.active():
            self._end()
            raise RuntimeError("Cannot start Live for Speed window capture")

    def _run(self) -> None:
        capture = None
        try:
            from windows_capture import WindowsCapture

            if self._ended.is_set():
                return
            capture = WindowsCapture(
                window_hwnd=self.identity[0],
                cursor_capture=False,
                # Leave headroom for a 30 Hz stream when Windows quantises
                # callbacks to display refreshes.
                minimum_update_interval=20 if sys.getwindowsversion().build >= 26100 else None,
            )
            capture.frame_handler = self._receive
            capture.closed_handler = self._end
            control = capture.start_free_threaded()
            try:
                self._ready.set()
                while not self._ended.wait(0.25):
                    if control.is_finished():
                        break
            finally:
                self._end()
                # The native worker joins here. Never hold the callback lock.
                control.stop()
        except Exception as exc:
            _LOG.warning("Observer window capture stopped (%s)", type(exc).__name__)
        finally:
            self._end()
            if capture is not None:
                capture.frame_handler = capture.closed_handler = None
            self._ready.set()

    def _end(self) -> None:
        with self._lock:
            self._ended.set()
            self._frame = None

    def subscribe(self) -> int:
        with self._lock:
            self._viewers += 1
            return self._sequence

    def unsubscribe(self) -> bool:
        """Release the image when the final reader leaves."""
        with self._lock:
            self._viewers -= 1
            if not self._viewers:
                self._frame = None
            return not self._viewers

    def _receive(self, frame: Any, control: Any) -> None:
        # The native BGRA mapping is valid only during this callback.
        # Older Windows versions have no native rate limit.
        now = time.monotonic()
        with self._lock:
            if self._ended.is_set() or not self._viewers or now + 0.001 < self._due:
                return
            # Keep the 30 Hz phase across uneven display callbacks. At
            # 43–50 Hz a 10 ms catch-up cap discards every other picture.
            # Allow one missed callback, then re-anchor after a longer pause.
            if now - self._due >= 2 / _FPS:
                self._due = now
            self._due += 1 / _FPS
            # A viewer joining during conversion must skip this image too.
            self._sequence += 1
            sequence = self._sequence
        try:
            import cv2

            client = _client(frame.frame_buffer)
            if client is None:
                return
            h, w = client.shape[:2]
            size = _size(w, h)
            if min(size) < 2:
                return
            if size != (w, h):
                client = cv2.resize(client, size, interpolation=cv2.INTER_LINEAR)
            # Convert once for every sender. Only this owned, planar buffer
            # survives the native mapping, never a view of the Windows frame.
            pixels = cv2.cvtColor(client, cv2.COLOR_BGRA2YUV_I420)
            pixels.flags.writeable = False
            with self._lock:
                if not self._ended.is_set() and self._viewers:
                    self._frame = sequence, pixels
        except Exception:
            self._end()
            control.stop()

    def active(self) -> bool:
        return not self._ended.is_set()

    def read_after(self, seen: int) -> tuple[int, np.ndarray] | None:
        if not self.active():
            raise RuntimeError("Live for Speed window capture ended")
        with self._lock:
            frame = self._frame
        if frame is None or frame[0] <= seen:
            return None
        try:
            if _game() != self.identity or not self.active():
                raise RuntimeError("Live for Speed window changed")
        except (OSError, RuntimeError):
            self._end()
            raise
        return frame

    def close(self) -> None:
        self._end()
        self._owner.join(timeout=2)


_viewers_lock = threading.Lock()
_current: _Capture | None = None


class GameWindow:
    """An independent reader. Only the pixel conversion and capture are shared."""

    fps = _FPS
    pixel_format = "yuv420p"

    def __init__(self, *, remote: bool = False) -> None:
        global _current
        with _viewers_lock:
            identity = _game()
            if _current is not None and _current.identity != identity:
                _current._end()
            if _current is None or not _current.active():
                _current = _Capture(identity)
            self.pid = identity[1]
            self._source: _Capture | None = _current
            self._seen = _current.subscribe()

    def read(self) -> np.ndarray | None:
        """Consume a new frame once per viewer, never before this grant."""
        if self._source is None:
            raise RuntimeError("Live for Speed window capture ended")
        frame = self._source.read_after(self._seen)
        if frame is None:
            return None
        self._seen, pixels = frame
        return pixels

    def close(self) -> None:
        global _current
        with _viewers_lock:
            source, self._source = self._source, None
            if source is None:
                return
            if not source.unsubscribe():
                return
            if source is _current:
                _current = None
        # An old window can finish after a replacement is already streaming.
        # Never wait for its native thread while holding the viewers lock.
        source.close()
