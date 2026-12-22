"""Shared CLI helpers: flag parsing, stream hardening, signal handling."""

from __future__ import annotations

import argparse
import contextlib
import signal
import sys
from collections.abc import Iterator
from types import FrameType
from typing import Any, TextIO

from ..telemetry.constants import (
    INSIM_DEFAULT_PORT,
    OUTGAUGE_DEFAULT_PORT,
    OUTSIM_DEFAULT_PORT,
)
from ..telemetry.protocol.packets import OSO_ALL
from . import _state

#: The command did what it was asked.
EXIT_OK = 0
#: It ended on an error (a port that is taken, a connection refused, a
#: failure while it ran). What could be written was written.
EXIT_FAILED = 1
#: The options cannot be used (argparse's own code for a usage error).
EXIT_USAGE = 2
#: A capture reached its time limit without having recorded a sample.
EXIT_NO_DATA = 3
#: Interrupted with Ctrl+C (the shell convention: 128 + SIGINT).
EXIT_INTERRUPTED = 130


def _request_stop(_signum: int = 0, _frame: FrameType | None = None) -> None:
    """Ask the running capture to stop (the handler of Ctrl+C and friends).

    The capture is not interrupted where it stands: a flag is set, which
    its loop looks at after each sample, and its task is cancelled, which
    wakes it when no samples arrive. It then closes its files as usual.
    """
    _state.STOP_REQUESTED = True
    loop = _state.CAPTURE_LOOP
    task = _state.CAPTURE_TASK
    if loop is not None and task is not None and not task.done():
        with contextlib.suppress(RuntimeError):
            loop.call_soon_threadsafe(task.cancel)
    # Said last, and never allowed to get in the way: stderr may be gone.
    with contextlib.suppress(Exception):
        print("[capture] stop requested, flushing…", file=sys.stderr)


@contextlib.contextmanager
def stop_signals() -> Iterator[None]:
    """Turn Ctrl+C, Ctrl+Break and a termination request into a clean stop.

    Only around ``capture``: it is the one command with something to
    finish (files to close) and a loop that looks at the stop flag. The
    other commands keep Python's own handling of Ctrl+C, which interrupts
    them. The previous handlers are put back afterwards.

    Without this, Ctrl+Break (Windows) and SIGTERM (elsewhere) would end
    the process on the spot, and Ctrl+C would abandon the capture half
    way through a write.
    """
    previous: dict[int, Any] = {}
    for name in ("SIGINT", "SIGBREAK", "SIGTERM"):
        signum = getattr(signal, name, None)
        if signum is None:
            continue
        # ValueError: not the main thread (a capture run from a test or
        # from another program's worker thread has no signals to handle).
        with contextlib.suppress(ValueError, OSError):
            previous[signum] = signal.signal(signum, _request_stop)
    try:
        yield
    finally:
        for signum, handler in previous.items():
            with contextlib.suppress(ValueError, OSError, TypeError):
                signal.signal(signum, handler)


def hex_flags(text: str) -> int:
    """An ``OutSim Opts`` value as LFS writes it in ``cfg.txt``: hexadecimal.

    ``1ff``, ``1FF`` and ``0x1ff`` are the same value.
    """
    try:
        value = int(text.strip(), 16)
    except ValueError:
        raise argparse.ArgumentTypeError(
            f"{text!r} is not a hexadecimal number (write it as in cfg.txt, e.g. 1ff)"
        ) from None
    if value < 0:
        raise argparse.ArgumentTypeError(f"{text!r}: the flags cannot be negative")
    return value


def forward_target(text: str) -> tuple[str, int]:
    """``HOST:PORT``, or ``PORT`` alone for this machine, of a ``--forward-*`` option."""
    host, _, port_text = text.strip().rpartition(":")
    try:
        port = int(port_text)
    except ValueError:
        raise argparse.ArgumentTypeError(
            f"{text!r}: write HOST:PORT, or PORT alone for this machine (e.g. 30000)"
        ) from None
    if not 1 <= port <= 65535:
        raise argparse.ArgumentTypeError(f"{text!r}: {port} is not a UDP port")
    return (host or "127.0.0.1", port)


def udp_port_error(args: argparse.Namespace) -> str | None:
    """Validate both listeners before opening sockets or creating output files."""
    for flag, port in (
        ("--outsim-port", args.outsim_port),
        ("--outgauge-port", args.outgauge_port),
    ):
        if not 0 <= port <= 65535:
            return f"{flag} must be between 0 and 65535"
    # Port zero asks the OS for an unused port on each bind.
    if args.outsim_port and args.outsim_port == args.outgauge_port:
        return "--outsim-port and --outgauge-port must use different UDP ports"
    return None


def _add_lfs_flags(parser: argparse.ArgumentParser, *, insim: str = "the race context") -> None:
    """The options of the listener, shared by ``capture`` and ``calibrate``.

    ``insim`` says, in the help, what the command gains from InSim.
    """
    parser.add_argument(
        "--outsim-port",
        type=int,
        default=OUTSIM_DEFAULT_PORT,
        metavar="PORT",
        help="UDP port to receive OutSim on: 'OutSim Port' in LFS's cfg.txt",
    )
    parser.add_argument(
        "--outgauge-port",
        type=int,
        default=OUTGAUGE_DEFAULT_PORT,
        metavar="PORT",
        help="UDP port to receive OutGauge on: 'OutGauge Port' in cfg.txt",
    )
    parser.add_argument(
        "--outsim-opts",
        type=hex_flags,
        default=OSO_ALL,
        metavar="HEX",
        help="'OutSim Opts' as written in cfg.txt, in hexadecimal (default 1ff, "
        "the full extended packet). It must be the value LFS uses: packets of "
        "another layout are ignored.",
    )
    parser.add_argument(
        "--bind-host",
        default=None,
        metavar="ADDRESS",
        help="local address to receive OutSim / OutGauge on. Default: 127.0.0.1, "
        "or every interface (0.0.0.0) when --insim-host names another machine. "
        "Pass 0.0.0.0 to capture from an LFS on another machine without InSim.",
    )
    parser.add_argument(
        "--forward-outsim",
        type=forward_target,
        action="append",
        default=None,
        metavar="[HOST:]PORT",
        help="send a copy of every OutSim datagram to another program: LFS sends "
        "OutSim to one port only, and this shares it (with Crew Chief, a dashboard, a "
        "motion rig). PORT alone means this machine. Set 'OutSim Port' in cfg.txt and "
        "--outsim-port to a port of this capture's own, and forward to the port the "
        "other program listens on. Can be given more than once.",
    )
    parser.add_argument(
        "--forward-outgauge",
        type=forward_target,
        action="append",
        default=None,
        metavar="[HOST:]PORT",
        help="the same for OutGauge.",
    )
    parser.add_argument(
        "--insim-host",
        default=None,
        metavar="HOST",
        help=f"connect to LFS's InSim on this host (e.g. 127.0.0.1) for {insim}. "
        "Optional: without it only OutSim and OutGauge are used.",
    )
    parser.add_argument(
        "--insim-port",
        type=int,
        default=INSIM_DEFAULT_PORT,
        metavar="PORT",
        help="TCP port of InSim (in LFS: /insim 29999); only used with --insim-host",
    )
    parser.add_argument(
        "--insim-admin",
        default="",
        metavar="PASSWORD",
        help="LFS admin password (if the host has one); only used with --insim-host",
    )


class _ResilientTextStream:
    """A standard stream whose writes never raise.

    The commands report what they do on ``sys.stdout`` / ``sys.stderr``,
    and those can fail under them: the program that started the command
    closes its end of the pipe (Studio is closed, ``... | head``), or a
    windowed PyInstaller build hands out a handle that starts failing
    with ``OSError [Errno 22]``. A message that cannot be delivered must
    not decide what the command does next: an ``OSError`` out of a
    ``print`` used to abort a capture before its files were closed.

    Writes, flushes and ``isatty`` swallow ``OSError`` and ``ValueError``
    (a closed stream); everything else is the wrapped stream's.
    """

    def __init__(self, inner: Any) -> None:
        self._inner = inner

    def writable(self) -> bool:
        return True

    def write(self, s: str) -> int:
        if self._inner is None:
            return len(s)
        try:
            written = self._inner.write(s)
        except (OSError, ValueError):
            return len(s)
        return len(s) if written is None else int(written)

    def flush(self) -> None:
        if self._inner is None:
            return
        with contextlib.suppress(OSError, ValueError):
            self._inner.flush()

    def isatty(self) -> bool:
        if self._inner is None:
            return False
        try:
            return bool(self._inner.isatty())
        except (OSError, ValueError):
            return False

    def __getattr__(self, name: str) -> Any:
        # ``encoding``, ``errors``, ``buffer``, ``fileno``...: the wrapped
        # stream's own, for whoever asks (argparse, logging).
        inner = self.__dict__.get("_inner")
        if inner is None:
            raise AttributeError(name)
        return getattr(inner, name)


def _as_utf8(stream: Any) -> None:
    """Have a redirected standard stream written as UTF-8.

    A pipe or a file gets the ANSI code page by default on Windows, and
    the program on the other end of the pipe (Studio) reads UTF-8: every
    dash and ellipsis of the messages arrived as a replacement character.
    A console is left alone (it has its own encoding), and so is a stream
    that somebody else put in place of the process's own.
    """
    if stream is None or stream not in (sys.__stdout__, sys.__stderr__):
        return
    try:
        if stream.isatty():
            return
        stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, OSError, ValueError):
        return


@contextlib.contextmanager
def protected_std_streams() -> Iterator[None]:
    """Run a command with standard streams that cannot fail under it.

    In every mode, not only in the packaged executable: a command started
    with ``python -m lfs_telemetry`` loses its pipe just the same when
    Studio goes away. The streams that were there are put back
    afterwards, so a program that calls :func:`lfs_telemetry.cli.main`
    keeps its own.
    """
    saved: dict[str, TextIO | Any] = {}
    for name in ("stdout", "stderr"):
        stream = getattr(sys, name, None)
        if isinstance(stream, _ResilientTextStream):
            continue
        _as_utf8(stream)
        saved[name] = stream
        setattr(sys, name, _ResilientTextStream(stream))
    try:
        yield
    finally:
        for name, stream in saved.items():
            with contextlib.suppress(Exception):
                getattr(sys, name).flush()
            setattr(sys, name, stream)
