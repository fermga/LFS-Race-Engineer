"""``lfs-race-engineer.exe --mcp``: the server that the user's assistant starts.

The assistant runs it as a child process and talks to it over its standard
input and output (:mod:`.assistant_protocol`). It opens no window, no port and
no connection. It ends when the assistant closes its end, and when the
installer has to replace the program (:data:`STOP_EVENT`): an assistant left
open must not hold the files of an update.
"""

from __future__ import annotations

import contextlib
import logging
import os
import sys
import threading
import time
import warnings
from typing import IO

from . import assistant_link as link
from .assistant_protocol import Server, serve
from .assistant_tools import CONVENTIONS, Reader, tools

_LOG = logging.getLogger(__name__)

#: The installer sets this event before it copies files (installer/lfs-race-engineer.iss).
STOP_EVENT = "Local\\LFSRaceEngineer_StopAssistant"


def _pipes() -> tuple[IO[bytes], IO[bytes]] | None:
    """Both ends of the conversation, for this module and nobody else.

    The standard streams of the process are left pointing elsewhere. What a
    library prints goes to the standard error and not into a message. And on
    Windows a library that is loaded looks at the standard input: if that is
    a pipe which another thread is waiting to read, it waits as well, and
    numpy would only load when the client said something else.

    ``None`` when nobody is at the other end: the program was started by
    hand, and it has no window.
    """
    if sys.stdin is None or sys.stdout is None:
        return None
    source = os.fdopen(os.dup(sys.stdin.fileno()), "rb")
    sink = os.fdopen(os.dup(sys.stdout.fileno()), "wb", buffering=0)
    nowhere = os.open(os.devnull, os.O_RDWR)
    if sys.stderr is None:
        # It stays open for as long as the process lives.
        sys.stderr = open(os.devnull, "w", encoding="utf-8")  # noqa: SIM115
    sys.stdout = sys.stderr
    os.dup2(nowhere, 0)
    os.dup2(sys.stderr.fileno(), 1)
    if sys.platform == "win32":
        import ctypes
        import msvcrt

        # A windowed program does not do this by itself.
        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel.SetStdHandle.argtypes = [ctypes.c_uint32, ctypes.c_void_p]
        for number, standard in ((0, -10), (1, -11)):
            kernel.SetStdHandle(standard & 0xFFFFFFFF, msvcrt.get_osfhandle(number))
    return source, sink


def _end_with_the_installer() -> None:
    """Wait for :data:`STOP_EVENT` in the background, and then leave at once (Windows only)."""
    if sys.platform != "win32":
        return
    import ctypes
    from ctypes import wintypes

    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateEventW.argtypes = [wintypes.LPVOID, wintypes.BOOL, wintypes.BOOL, wintypes.LPCWSTR]
    kernel.OpenEventW.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.LPCWSTR]
    kernel.CreateEventW.restype = kernel.OpenEventW.restype = wintypes.HANDLE
    kernel.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
    # Manual reset: every server that is open hears it, not only the first. One
    # that an installer with administrator rights made can only be waited for.
    event = kernel.CreateEventW(None, True, False, STOP_EVENT) or kernel.OpenEventW(
        0x00100000,  # SYNCHRONIZE
        False,
        STOP_EVENT,
    )
    if not event:
        return

    def wait() -> None:
        if kernel.WaitForSingleObject(event, 0xFFFFFFFF) == 0:
            _LOG.info("the installer asked to stop")
            logging.shutdown()
            os._exit(0)

    threading.Thread(target=wait, name="assistant-stop", daemon=True).start()


def make_server(sink: IO[bytes]) -> Server:
    """The server with its tools, writing to *sink*."""
    from ..build_info import get_build_info

    def send(line: bytes) -> None:
        sink.write(line)
        sink.flush()

    def seen(tool: str) -> None:
        state = link.read(link.STATE)
        name, version = server.client
        now = time.time()
        me = {"client": name, "version": version, "met": now}
        if state.get("allowed") is not True:
            # Studio asks the user whether to let it in. Once they have said no, only
            # when they ask it something. In a folder made from here, an app that
            # Windows keeps apart would be leaving the note for itself.
            if (tool or "allowed" not in state) and link.folder().is_dir():
                link.write(link.ASKS, me)
            return
        note = {**link.read(link.SEEN), **me}
        if tool:
            note |= {"tool": tool, "at": now}
        link.write(link.SEEN, note)

    server = Server(
        tools(Reader()),
        send,
        name=link.NAME,
        title="LFS Race Engineer",
        version=get_build_info().version,
        instructions=CONVENTIONS,
        on_call=seen,
    )
    return server


def main() -> int:
    pipes = _pipes()
    if pipes is None:
        return 2
    source, sink = pipes
    # What a library warns of is for whoever writes the program. An assistant shows
    # it as errors, and one that does not read it leaves the server waiting.
    warnings.simplefilter("ignore")
    from ..logging_setup import configure_logging

    with contextlib.suppress(OSError):
        configure_logging("assistant", level=logging.WARNING)
    _end_with_the_installer()
    serve(source, make_server(sink))
    return 0


__all__ = ["STOP_EVENT", "main", "make_server"]
