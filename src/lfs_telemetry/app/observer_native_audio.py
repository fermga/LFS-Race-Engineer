"""Read the LFS process tree's output via Windows process loopback.

The caller supplies the game window's PID. The only device opened is
VAD\\Process_Loopback with INCLUDE_TARGET_PROCESS_TREE. There is no
endpoint, microphone, volume control or fallback to a mixed source.
"""

from __future__ import annotations

import ctypes as c
import ntpath
import struct
import sys
import threading
from ctypes import byref
from functools import cache
from uuid import UUID

_P = c.c_void_p
_U = c.c_uint32
_HR = c.c_int32
_FN = getattr(c, "WINFUNCTYPE", c.CFUNCTYPE)
_CLIENT = UUID("1cb9ad4c-dbfa-4c32-b178-c2f568a703b2").bytes_le
_CAPTURE = UUID("c8adbd64-e71e-48a0-a4de-185c395cd317").bytes_le
_INTERFACES = {
    UUID("00000000-0000-0000-c000-000000000046").bytes_le,  # IUnknown
    UUID("94ea2b94-e9cc-49e0-c0ff-ee64ca8f5b90").bytes_le,  # IAgileObject
    UUID("41d949ab-9862-444a-80f6-c261334da5eb").bytes_le,  # activation callback
}
_MAX_BYTES = 48000 * 4 // 10  # At most the freshest 100 ms.


@cache
def _library(name: str):
    return c.WinDLL(name)


class _Variant(c.Structure):
    """PROPVARIANT containing a VT_BLOB."""

    _fields_ = [("variant", c.c_uint64), ("size", _U), ("data", _P)]


class _Completion(c.Structure):
    _fields_ = [("vtable", _P)]

    def __init__(self) -> None:
        super().__init__(c.addressof(_TABLE))
        self.done = threading.Event()
        self.references = 1
        _callbacks[c.addressof(self)] = self


# Pin the COM object until the last native Release, including a late callback
# after a timeout. None of the callback methods access the user's audio.
_callbacks: dict[int, _Completion] = {}


@_FN(_U, _P)
def _add_ref(this):
    obj = _callbacks[this]
    obj.references += 1
    return obj.references


@_FN(_U, _P)
def _release(this):
    obj = _callbacks[this]
    obj.references -= 1
    if not obj.references:
        del _callbacks[this]
    return obj.references


@_FN(_HR, _P, _P, c.POINTER(_P))
def _query(this, iid, result):
    if c.string_at(iid, 16) not in _INTERFACES:
        result[0] = None
        return -2147467262  # E_NOINTERFACE
    result[0] = this
    _add_ref(this)
    return 0


@_FN(_HR, _P, _P)
def _complete(this, operation):
    _callbacks[this].done.set()
    return 0


_TABLE = (_P * 4)(*(c.cast(cb, _P) for cb in (_query, _add_ref, _release, _complete)))


def _check(hr: int) -> None:
    if hr < 0:
        raise OSError(f"LFS audio unavailable (HRESULT 0x{hr & 0xFFFFFFFF:08X})")


def _call(obj, slot, *args):
    vtable = c.cast(obj, c.POINTER(c.POINTER(_P)))[0]
    types = [type(arg) if isinstance(arg, (c.c_int64, _U)) else _P for arg in args]
    return _FN(_HR, _P, *types)(vtable[slot])(obj, *args)


def _drop(obj: _P) -> None:
    if obj:
        _call(obj, 2)  # IUnknown::Release
        obj.value = None


def _activate(pid: int, client: _P, stop: threading.Event | None) -> None:
    activate = _library("mmdevapi").ActivateAudioInterfaceAsync
    activate.argtypes = [c.c_wchar_p, _P, _P, _P, _P]
    activate.restype = _HR
    # AUDIOCLIENT_ACTIVATION_TYPE_PROCESS_LOOPBACK, PID, INCLUDE_TARGET_PROCESS_TREE
    params = (_U * 3)(1, pid, 0)
    blob = _Variant(65, c.sizeof(params), c.addressof(params))
    operation, unknown, result = _P(), _P(), _HR()
    callback = _Completion()
    try:
        _check(
            activate(
                r"VAD\Process_Loopback", _CLIENT, byref(blob), byref(callback), byref(operation)
            )
        )
        # A browser can leave while Windows is activating loopback. Never
        # hold its video reader for the full two-second timeout on revoke.
        for _ in range(40):
            if stop is not None and stop.is_set():
                raise InterruptedError("LFS audio activation cancelled")
            if callback.done.wait(0.05):
                break
        else:
            raise OSError("LFS audio activation timed out")
        _check(_call(operation, 3, byref(result), byref(unknown)))  # GetActivateResult
        _check(result.value)
        _check(_call(unknown, 0, _CLIENT, byref(client)))  # QueryInterface
    finally:
        _drop(unknown)
        _drop(operation)
        _release(c.addressof(callback))


def _open_game(pid: int) -> _P:
    kernel = _library("kernel32")
    kernel.OpenProcess.restype = _P
    handle = _P(
        kernel.OpenProcess(0x101000, False, _U(pid))
    )  # SYNCHRONIZE | QUERY_LIMITED_INFORMATION
    if not handle:
        raise OSError("Cannot access the game process")
    try:
        size = _U(32768)
        path = c.create_unicode_buffer(size.value)
        if (
            not kernel.QueryFullProcessImageNameW(handle, 0, path, byref(size))
            or ntpath.basename(path.value).lower() != "lfs.exe"
        ):
            raise OSError("Source is not Live for Speed")
        return handle
    except BaseException:
        kernel.CloseHandle(handle)
        raise


def _packet(capture: _P) -> bytes:
    count, data, flags = _U(), _P(), _U()
    _check(_call(capture, 5, byref(count)))  # GetNextPacketSize
    if not count.value:
        return b""
    result = _call(capture, 3, byref(data), byref(count), byref(flags), None, None)
    if result == 0x08890001:  # AUDCLNT_S_BUFFER_EMPTY, no buffer to release
        return b""
    _check(result)
    try:
        size = count.value * 4
        if flags.value & 2:  # AUDCLNT_BUFFERFLAGS_SILENT
            return bytes(min(size, _MAX_BYTES))
        if not data.value and size:
            raise OSError("Empty LFS audio packet")
        return c.string_at((data.value or 0) + max(0, size - _MAX_BYTES), min(size, _MAX_BYTES))
    finally:
        _check(_call(capture, 4, count))  # ReleaseBuffer


class GameAudio:
    """Open, poll and close on the same worker thread. PCM16 stereo at 48 kHz."""

    def __init__(self, pid: int, stop: threading.Event | None = None) -> None:
        if type(pid) is not int or not 0 < pid < 2**32:
            raise RuntimeError("Invalid LFS window owner")
        if sys.platform != "win32" or sys.getwindowsversion().build < 20348:
            raise OSError("Windows process loopback unavailable")
        self._stop = stop
        self._process = _open_game(pid)
        self._client, self._capture = _P(), _P()
        self._com = self._started = False
        try:
            _check(_library("ole32").CoInitializeEx(None, 0))  # multithreaded apartment
            self._com = True
            self._ensure_running()
            _activate(pid, self._client, stop)
            self._ensure_running()
            # WAVEFORMATEX, PCM, 2 channels, 48 kHz, 16 bit.
            fmt = struct.pack("<HHIIHHH", 1, 2, 48000, 192000, 4, 16, 0)
            _check(
                _call(
                    self._client, 3, _U(0), _U(0x20000), c.c_int64(800000), c.c_int64(0), fmt, None
                )
            )
            _check(_call(self._client, 14, _CAPTURE, byref(self._capture)))
            _check(_call(self._client, 10))  # Start
            self._started = True
        except BaseException:
            self.close()
            raise

    def _ensure_running(self) -> None:
        if self._stop is not None and self._stop.is_set():
            raise InterruptedError("LFS audio capture cancelled")
        if _library("kernel32").WaitForSingleObject(self._process, 0) != 258:  # WAIT_TIMEOUT
            raise OSError("LFS has stopped")

    def read(self) -> bytes:
        """Drain ready packets without waiting for new ones."""
        if not self._started:
            return b""
        self._ensure_running()
        latest = bytearray()
        for _ in range(32):
            data = _packet(self._capture)
            if not data:
                break
            latest.extend(data)
            if len(latest) > _MAX_BYTES:
                del latest[:-_MAX_BYTES]
        return bytes(latest)

    def close(self) -> None:
        """Stop the stream and release COM on its owner thread."""
        if self._started:
            self._started = False
            _call(self._client, 11)  # Stop
        _drop(self._capture)
        _drop(self._client)
        if self._com:
            self._com = False
            _library("ole32").CoUninitialize()
        if self._process:
            _library("kernel32").CloseHandle(self._process)
            self._process.value = None
