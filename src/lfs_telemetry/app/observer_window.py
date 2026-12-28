"""On-demand crop candidates for the local browser's LFS window capture.

Only the window manager is queried. Screen coordinates never leave this
module. The browser may receive the visible frame, the full resize frame
or just the client, depending on how the window was shared.
"""

from __future__ import annotations

import ctypes
import sys
from ctypes import wintypes

from ..lfs_program import LFS_WINDOW_TITLE

_PER_MONITOR_AWARE_V2 = -4
_EXTENDED_FRAME_BOUNDS = 9


def _frames(client: wintypes.RECT, *bounds: wintypes.RECT | None) -> list[dict[str, int]]:
    if client.left >= client.right or client.top >= client.bottom:
        return []
    result = []
    for rect in (*bounds, client):
        if rect is None:
            continue
        frame = {
            "width": rect.right - rect.left,
            "height": rect.bottom - rect.top,
            "left": client.left - rect.left,
            "top": client.top - rect.top,
            "right": rect.right - client.right,
            "bottom": rect.bottom - client.bottom,
        }
        # A window can move between measurements. Never crop to a client
        # that lies outside the frame, or duplicate a borderless variant.
        if min(frame.values()) >= 0 and frame not in result:
            result.append(frame)
    return result


def _visible_frame(hwnd: int) -> wintypes.RECT | None:
    try:
        attribute = ctypes.WinDLL("dwmapi").DwmGetWindowAttribute
        attribute.argtypes = [wintypes.HWND, wintypes.DWORD, wintypes.LPVOID, wintypes.DWORD]
        attribute.restype = ctypes.c_long
        rect = wintypes.RECT()
        if attribute(hwnd, _EXTENDED_FRAME_BOUNDS, ctypes.byref(rect), ctypes.sizeof(rect)) == 0:
            return rect
    except (AttributeError, OSError):
        pass  # The full window and client still work without DWM.
    return None


def _windows_frames() -> list[dict[str, int]]:
    # Keep ctypes declarations private and compare all bounds in physical pixels.
    user = ctypes.WinDLL("user32", use_last_error=True)
    dpi = user.SetThreadDpiAwarenessContext
    dpi.argtypes = [wintypes.HANDLE]
    dpi.restype = wintypes.HANDLE
    find = user.FindWindowExW
    find.argtypes = [wintypes.HWND, wintypes.HWND, wintypes.LPCWSTR, wintypes.LPCWSTR]
    find.restype = wintypes.HWND
    for test in (user.IsWindowVisible, user.IsIconic):
        test.argtypes = [wintypes.HWND]
        test.restype = wintypes.BOOL
    for measure in (user.GetClientRect, user.GetWindowRect):
        measure.argtypes = [wintypes.HWND, wintypes.LPRECT]
        measure.restype = wintypes.BOOL
    map_points = user.MapWindowPoints
    map_points.argtypes = [wintypes.HWND, wintypes.HWND, wintypes.LPRECT, wintypes.UINT]
    map_points.restype = ctypes.c_int

    previous = dpi(_PER_MONITOR_AWARE_V2)
    if not previous:
        return []
    try:
        hwnd = find(None, None, None, LFS_WINDOW_TITLE)
        if (
            not hwnd
            or find(None, hwnd, None, LFS_WINDOW_TITLE)
            or not user.IsWindowVisible(hwnd)
            or user.IsIconic(hwnd)
        ):
            return []
        client = wintypes.RECT()
        if not user.GetClientRect(hwnd, ctypes.byref(client)):
            return []
        # Two points map a RECT. A zero translation at the screen origin
        # is a successful result unless Windows also reported an error.
        ctypes.set_last_error(0)
        if not map_points(hwnd, None, ctypes.byref(client), 2) and ctypes.get_last_error():
            return []
        visible = _visible_frame(hwnd)
        window = wintypes.RECT()
        full = window if user.GetWindowRect(hwnd, ctypes.byref(window)) else None
        return _frames(client, visible, full)
    finally:
        dpi(previous)


def window_frames() -> list[dict[str, int]]:
    """Return fresh sizes and insets, or no hints if the window is uncertain."""
    if sys.platform != "win32":
        return []
    try:
        return _windows_frames()
    except (AttributeError, OSError):
        return []
