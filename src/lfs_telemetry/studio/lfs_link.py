"""Studio's own link to LFS: is it running, is InSim open, what is on screen.

The capture bar has a light for the link to LFS, and it has to work when no
capture runs: the capture is another process, with an InSim connection of
its own. :class:`LfsLink` keeps one InSim connection open for as long as
LFS accepts it and reports what it learns as a :class:`LinkState`.

It only reads
-------------
What it sends is IS_ISI, the two requests that make LFS describe the state
it is in (``TINY_SST`` for IS_STA, ``TINY_NPL`` for one IS_NPL per player)
and the answer to the keep-alive LFS sends every 30 s. After that it
listens: LFS sends IS_STA whenever the track, the car on screen or the
camera changes, and IS_NPL / IS_PLP / IS_PLL as players come and go. No
command is ever sent. LFS accepts eight InSim connections, so this one
lives next to the capture's.

When LFS does not answer
------------------------
A refused connection means either "LFS is not running" or "LFS is running
and InSim is closed" (InSim is opened by typing ``/insim <port>`` in LFS).
The two are told apart by looking for the main window of LFS
(:func:`lfs_window_present`); where that cannot be done (another operating
system, LFS on another machine) the state says only that InSim cannot be
reached. The connection is tried again every two seconds, and one line is
logged per change of state.

Threads
-------
The connection lives on a worker thread that runs an asyncio loop:
cancelling a task is what lets :meth:`LfsLink.stop` return at once even in
the middle of a connection attempt (Windows takes two seconds to refuse
one). The worker (:class:`_Monitor`) is plain Python. The one Qt thing it
does is emit the signal of an outbox, which Qt queues to the GUI thread;
:class:`LfsLink` lives there and passes the state on. The worker creates
no Qt object, and Python's garbage collector never runs on it: the
application collects on the GUI thread only
(:class:`lfs_telemetry.studio.app.GuiThreadCollector`).
"""

from __future__ import annotations

import asyncio
import contextlib
import functools
import logging
import sys
import threading
from collections.abc import Callable
from dataclasses import dataclass

from PySide6.QtCore import QObject, Signal, Slot

from ..telemetry.constants import INSIM_DEFAULT_PORT
from ..telemetry.protocol.insim import RaceContext
from ..telemetry.protocol.packets import (
    INSIM_VERSION,
    ISP_NPL,
    ISP_PLL,
    ISP_PLP,
    ISP_STA,
    ISP_TINY,
    ISP_VER,
    ISS_FRONT_END,
    ISS_GAME,
    ISS_SHIFTU,
    TINY_NONE,
    TINY_NPL,
    TINY_SST,
    VIEW_CUSTOM,
    VIEW_DRIVER,
    InSimNewPlayer,
    InSimPlayerLeaves,
    InSimPlayerTelepit,
    InSimState,
    InSimTiny,
    InSimVersion,
    build_isi_packet,
    build_tiny_packet,
)

_LOG = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# The state
# ---------------------------------------------------------------------------

#: ``LinkState.status``: the monitor is not running.
OFF = "off"
#: Started, and the first connection attempt has not ended yet.
SEARCHING = "searching"
#: Nothing answers on the InSim port and LFS is not running on this machine.
NOT_RUNNING = "not_running"
#: LFS is running on this machine and its InSim port does not answer.
INSIM_CLOSED = "insim_closed"
#: Nothing answers on the InSim port, and whether LFS runs cannot be told.
UNREACHABLE = "unreachable"
#: Something took the connection and did not complete the InSim handshake.
REJECTED = "rejected"
#: LFS answered, and speaks an InSim version other than the capture's.
INCOMPATIBLE = "incompatible"
#: The connection is up.
CONNECTED = "connected"

#: ``LinkState.camera``: the car is seen from the driver's seat (or from a
#: custom view, which LFS treats the same). LFS sends OutSim and OutGauge.
CAMERA_INSIDE = "inside"
#: Any other camera: LFS sends no OutSim or OutGauge from there.
CAMERA_OUTSIDE = "outside"


@dataclass(frozen=True, slots=True)
class LinkState:
    """What Studio knows of LFS at one moment. Immutable: it crosses threads."""

    status: str = OFF
    host: str = "127.0.0.1"
    port: int = INSIM_DEFAULT_PORT
    #: IS_VER: "0.8D" and DEMO / S1 / S2 / S3. Empty unless connected
    #: (``lfs_version`` is also set when the version is the obstacle).
    lfs_version: str = ""
    lfs_product: str = ""
    #: The InSim version LFS speaks, when that is the obstacle.
    insim_version: int = 0
    #: Short track name ("BL1"); empty in the entry screen.
    track: str = ""
    #: Car of the player on screen ("XFG"); empty when there is none.
    car: str = ""
    #: ``CAMERA_INSIDE`` / ``CAMERA_OUTSIDE`` while a car is on screen in a
    #: session, else empty.
    camera: str = ""

    @property
    def connected(self) -> bool:
        return self.status == CONNECTED


# ---------------------------------------------------------------------------
# Is LFS running?
# ---------------------------------------------------------------------------

#: Title of the main window of LFS (seen with 0.8D).
LFS_WINDOW_TITLE = "Live for Speed"

_LOCAL_HOSTS = frozenset({"", "localhost", "127.0.0.1", "::1"})


def lfs_window_present() -> bool | None:
    """Whether the main window of LFS exists on this machine.

    ``None`` when that cannot be told: not Windows, or the call failed.
    It asks the window manager for a window by title and touches nothing
    of LFS.
    """
    if sys.platform != "win32":
        return None
    try:
        return bool(_find_window()(None, LFS_WINDOW_TITLE))
    except Exception:  # the answer is "cannot tell", never an error
        _LOG.debug("LFS link: the window probe failed", exc_info=True)
        return None


@functools.cache
def _find_window() -> Callable[[str | None, str | None], object]:
    """``FindWindowW`` of user32, with its types declared. Windows only."""
    if sys.platform != "win32":
        raise OSError("FindWindowW is a Windows call")
    import ctypes
    from ctypes import wintypes

    # A library object of our own: restype and argtypes set on the shared
    # ``ctypes.windll.user32`` would change them for everybody.
    find_window = ctypes.WinDLL("user32").FindWindowW
    find_window.argtypes = [wintypes.LPCWSTR, wintypes.LPCWSTR]
    find_window.restype = wintypes.HWND
    return find_window


def is_local_host(host: str) -> bool:
    """Is ``host`` this machine (the only place a window can be looked for)?"""
    return host.strip().lower() in _LOCAL_HOSTS


# ---------------------------------------------------------------------------
# The worker
# ---------------------------------------------------------------------------

#: The name this connection gives LFS (IS_ISI ``IName``). Not the capture's,
#: so the two can be told apart in LFS.
CLIENT_NAME = "RaceEngineer UI"

#: Seconds between two connection attempts while LFS does not answer.
RETRY_S = 2.0
#: Seconds before trying again after a handshake that failed. Much longer:
#: an LFS that turns the connection away (another InSim version, an admin
#: password) would be turning it away every two seconds, and may say so on
#: its screen each time.
REJECTED_RETRY_S = 30.0
#: Seconds a connection attempt may take (for LFS on another machine; a
#: local one is refused, or taken, well before).
CONNECT_TIMEOUT_S = 3.0
_HANDSHAKE_TIMEOUT_S = 5.0
# LFS sends a keep-alive every 30 s and drops a client that is silent for
# 70 s. A link on which nothing arrives for that long is dead even if TCP
# has not noticed (LFS on a machine that left the network).
_SILENCE_TIMEOUT_S = 70.0
# ReqI of the requests: LFS echoes it, and complains on screen about a
# request with none.
_REQ_I = 1

#: The packets that tell which track, which car and which camera.
_PARSERS: dict[int, Callable[[bytes], object]] = {
    ISP_TINY: InSimTiny.parse,  # race ended, players cleared, left the host
    ISP_STA: InSimState.parse,
    ISP_NPL: InSimNewPlayer.parse,
    ISP_PLP: InSimPlayerTelepit.parse,
    ISP_PLL: InSimPlayerLeaves.parse,
}

#: Why a connection that was open ended, or could not be used.
_LinkLost = (asyncio.IncompleteReadError, OSError)


class _Rejected(Exception):
    """The handshake did not complete; ``state`` says how."""

    def __init__(self, state: LinkState, why: str) -> None:
        super().__init__(why)
        self.state = state


async def _read_packet(reader: asyncio.StreamReader) -> bytes:
    """One whole InSim packet (its Size byte holds the size divided by 4)."""
    head = await reader.readexactly(1)
    size = head[0] * 4
    if size < 4:
        raise ConnectionError("not an InSim stream (a packet with Size 0)")
    return head + await reader.readexactly(size - 1)


async def _close(writer: asyncio.StreamWriter) -> None:
    """Close the connection and give the transport a moment to let go."""
    try:
        writer.close()
        async with asyncio.timeout(1.0):
            await writer.wait_closed()
    except Exception as exc:  # the other end went first: nothing left to close
        _LOG.debug("LFS link: closing the connection: %s", exc)


def state_from_context(context: RaceContext, host: str, port: int) -> LinkState:
    """The connected state, from what InSim has said so far."""
    plid = context.view_player_id
    player = context.players.get(plid) if plid is not None else None
    flags = context.state_flags or 0
    camera = ""
    in_session = bool(flags & ISS_GAME) and not flags & ISS_FRONT_END
    if player is not None and in_session and plid not in context.tele_pits:
        # InSim.txt: a car "can output data to an external program while in
        # VIEW_DRIVER or VIEW_CUSTOM". InGameCam keeps naming the selected
        # camera in free view (Shift+U), where nothing is sent either.
        inside = context.in_game_cam in (VIEW_DRIVER, VIEW_CUSTOM) and not flags & ISS_SHIFTU
        camera = CAMERA_INSIDE if inside else CAMERA_OUTSIDE
    return LinkState(
        status=CONNECTED,
        host=host,
        port=port,
        lfs_version=context.lfs_version or "",
        lfs_product=context.lfs_product or "",
        track=context.track or "",
        car=player.car_name if player is not None else "",
        camera=camera,
    )


class _Monitor:
    """The worker: connect, listen, report; again when the connection ends.

    :meth:`run` is the body of the thread. :meth:`cancel` may be called
    from any thread, once. ``publish`` is called on the worker thread with
    each state that differs from the one before.
    """

    def __init__(
        self,
        host: str,
        port: int,
        *,
        retry_s: float,
        rejected_retry_s: float,
        connect_timeout_s: float,
        window_probe: Callable[[], bool | None] | None,
        publish: Callable[[LinkState], None],
    ) -> None:
        self._host = host
        self._port = int(port)
        self._retry_s = float(retry_s)
        self._rejected_retry_s = float(rejected_retry_s)
        self._connect_timeout_s = float(connect_timeout_s)
        self._window_probe = window_probe
        self._publish_state = publish
        self._last: LinkState | None = None
        self._cancelled = threading.Event()
        # The loop and its main task, for cancel(); set by the worker.
        self._lock = threading.Lock()
        self._loop: asyncio.AbstractEventLoop | None = None
        self._task: asyncio.Task[None] | None = None

    # -- from any thread ------------------------------------------------------

    def cancel(self) -> None:
        """End :meth:`run` as soon as possible, whatever it is waiting for."""
        self._cancelled.set()
        with self._lock:
            loop, task = self._loop, self._task
        if loop is not None and task is not None:
            # The loop may have closed meanwhile: then there is nothing to end.
            with contextlib.suppress(RuntimeError):
                loop.call_soon_threadsafe(task.cancel)

    # -- on the worker thread -------------------------------------------------

    def run(self) -> None:
        try:
            asyncio.run(self._main())
        except Exception:
            _LOG.exception("LFS link: the monitor stopped on an error")
            # Nobody is looking any more: the light must not go on saying
            # what was true before.
            self._publish_state(LinkState(OFF, self._host, self._port))

    async def _main(self) -> None:
        with self._lock:
            self._loop = asyncio.get_running_loop()
            self._task = asyncio.current_task()
        # cancel() sets the flag before it looks for the task: one that came
        # too early to find it is seen here.
        if self._cancelled.is_set():
            return
        with contextlib.suppress(asyncio.CancelledError):
            await self._watch()

    async def _watch(self) -> None:
        while True:
            delay = self._retry_s
            try:
                reader, writer = await self._connect()
            except (OSError, UnicodeError) as exc:
                # Refused, timed out, or a host name that does not resolve.
                self._publish(self._no_answer(), cause=exc)
            else:
                try:
                    await self._serve(reader, writer)
                except _Rejected as exc:
                    self._publish(exc.state, cause=exc)
                    delay = self._rejected_retry_s
                except _LinkLost as exc:
                    # LFS closed (IncompleteReadError), the network dropped,
                    # or nothing came for too long (TimeoutError).
                    self._publish(self._no_answer(), cause=exc)
                finally:
                    await _close(writer)
            await asyncio.sleep(delay)

    async def _connect(self) -> tuple[asyncio.StreamReader, asyncio.StreamWriter]:
        async with asyncio.timeout(self._connect_timeout_s):
            return await asyncio.open_connection(self._host, self._port)

    async def _serve(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        """Shake hands, then follow LFS until the connection ends (by raising)."""
        context = RaceContext()
        context.update(await self._handshake(reader, writer))
        context.connected = True
        for request in (TINY_SST, TINY_NPL):
            writer.write(build_tiny_packet(request, req_i=_REQ_I))
        await writer.drain()
        self._publish(state_from_context(context, self._host, self._port))
        while True:
            async with asyncio.timeout(_SILENCE_TIMEOUT_S):
                packet = await _read_packet(reader)
            if packet[1] == ISP_TINY and packet[3] == TINY_NONE:
                # "LFS will send a blank IS_TINY packet like this every 30
                # seconds ... You should reply with a blank IS_TINY packet".
                writer.write(build_tiny_packet(TINY_NONE))
                continue
            parse = _PARSERS.get(packet[1])
            if parse is None:
                continue
            try:
                context.update(parse(packet))
            except Exception:  # one odd packet must not end the link
                _LOG.debug("LFS link: packet type %d not understood", packet[1], exc_info=True)
                continue
            self._publish(state_from_context(context, self._host, self._port))

    async def _handshake(
        self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter
    ) -> InSimVersion:
        """Send IS_ISI and return the IS_VER it asks for."""
        rejected = LinkState(REJECTED, self._host, self._port)
        try:
            # "ReqI: If non-zero LFS will send an IS_VER packet". No flags
            # beyond the default: no IS_MCI, no IS_NLP, no contact reports.
            writer.write(build_isi_packet(iname=CLIENT_NAME, req_i=_REQ_I))
            await writer.drain()
            async with asyncio.timeout(_HANDSHAKE_TIMEOUT_S):
                while True:
                    packet = await _read_packet(reader)
                    if packet[1] == ISP_VER:
                        break
            version = InSimVersion.parse(packet)
        except TimeoutError:
            raise _Rejected(rejected, "no IS_VER in answer to IS_ISI: not LFS?") from None
        except _LinkLost as exc:
            raise _Rejected(
                rejected, f"the connection was closed during the handshake ({type(exc).__name__})"
            ) from None
        except Exception as exc:  # an IS_VER that cannot be read
            raise _Rejected(rejected, f"malformed IS_VER ({exc})") from None
        if version.insim_ver != INSIM_VERSION:
            state = LinkState(
                INCOMPATIBLE,
                self._host,
                self._port,
                lfs_version=version.version,
                lfs_product=version.product,
                insim_version=version.insim_ver,
            )
            raise _Rejected(
                state,
                f"LFS {version.version} speaks InSim {version.insim_ver}, not {INSIM_VERSION}",
            )
        return version

    def _no_answer(self) -> LinkState:
        """The state when nothing takes the connection: is LFS there at all?"""
        present: bool | None = None
        if is_local_host(self._host):
            probe = self._window_probe or lfs_window_present
            try:
                present = probe()
            except Exception:
                _LOG.debug("LFS link: the window probe failed", exc_info=True)
        if present is None:
            return LinkState(UNREACHABLE, self._host, self._port)
        return LinkState(INSIM_CLOSED if present else NOT_RUNNING, self._host, self._port)

    def _publish(self, state: LinkState, cause: BaseException | None = None) -> None:
        if state == self._last:
            return
        if self._last is None or state.status != self._last.status:
            # One line per change of status; not per track, car or camera.
            if state.connected:
                _LOG.info(
                    "LFS link: connected to LFS %s %s at %s:%d",
                    state.lfs_version,
                    state.lfs_product,
                    state.host,
                    state.port,
                )
            else:
                _LOG.info(
                    "LFS link: %s at %s:%d (%s: %s)",
                    state.status,
                    state.host,
                    state.port,
                    type(cause).__name__,
                    cause,
                )
        self._last = state
        self._publish_state(state)


# ---------------------------------------------------------------------------
# The Qt side
# ---------------------------------------------------------------------------


class _Outbox(QObject):
    """Carries the states of one worker to the GUI thread."""

    report = Signal(int, object)  # the run that reports, its LinkState


class LfsLink(QObject):
    """Follows LFS and tells the GUI thread what it sees.

    Nothing happens until :meth:`start`: building a window opens no
    connection (the launcher starts the link; tests and the self-test of
    the build do not). ``window_probe`` replaces :func:`lfs_window_present`.
    """

    #: The state changed. Argument: the new :class:`LinkState`. Emitted on
    #: the GUI thread.
    state_changed = Signal(object)

    def __init__(
        self,
        parent: QObject | None = None,
        *,
        host: str = "127.0.0.1",
        port: int = INSIM_DEFAULT_PORT,
        retry_s: float = RETRY_S,
        rejected_retry_s: float = REJECTED_RETRY_S,
        connect_timeout_s: float = CONNECT_TIMEOUT_S,
        window_probe: Callable[[], bool | None] | None = None,
    ) -> None:
        super().__init__(parent)
        self._host = host
        self._port = int(port)
        self._retry_s = float(retry_s)
        self._rejected_retry_s = float(rejected_retry_s)
        self._connect_timeout_s = float(connect_timeout_s)
        self._window_probe = window_probe
        self._state = LinkState(OFF, self._host, self._port)
        # Counts the runs: a state still in the event queue when its run
        # was stopped is not this run's, and is dropped.
        self._run = 0
        self._monitor: _Monitor | None = None
        self._thread: threading.Thread | None = None

    # ------------------------------------------------------------------

    @property
    def state(self) -> LinkState:
        """The last state reported (``OFF`` while not running)."""
        return self._state

    @property
    def running(self) -> bool:
        return self._thread is not None and self._thread.is_alive()

    def start(self) -> None:
        """Start following LFS. Does nothing if already started."""
        if self._thread is not None:
            return
        self._run += 1
        run = self._run
        # Without a parent: the worker holds it (through ``publish``), and
        # it must outlive a link destroyed while its thread is still ending.
        outbox = _Outbox()
        outbox.report.connect(self._on_report)

        def publish(state: LinkState) -> None:
            try:
                outbox.report.emit(run, state)
            except RuntimeError:
                # The application is going away and took the outbox with it.
                _LOG.debug("LFS link: state dropped, the receiver is gone")

        monitor = _Monitor(
            self._host,
            self._port,
            retry_s=self._retry_s,
            rejected_retry_s=self._rejected_retry_s,
            connect_timeout_s=self._connect_timeout_s,
            window_probe=self._window_probe,
            publish=publish,
        )
        # A link destroyed without stop() must not leave its thread behind.
        self.destroyed.connect(lambda *_, monitor=monitor: monitor.cancel())
        thread = threading.Thread(target=monitor.run, name="lfs-link", daemon=True)
        self._monitor, self._thread = monitor, thread
        self._set_state(LinkState(SEARCHING, self._host, self._port))
        thread.start()

    def stop(self, wait_s: float = 3.0) -> None:
        """Close the connection and end the thread. Safe to call twice."""
        monitor, thread = self._monitor, self._thread
        self._monitor = self._thread = None
        self._run += 1  # whatever the stopped run still has in the queue is stale
        if monitor is not None:
            monitor.cancel()
        if thread is not None:
            thread.join(wait_s)
            if thread.is_alive():  # pragma: no cover - cancelling ends every wait
                _LOG.warning("LFS link: the monitor thread did not end within %g s", wait_s)
        self._set_state(LinkState(OFF, self._host, self._port))

    def set_target(self, host: str, port: int) -> None:
        """Follow the LFS at ``host:port`` from now on."""
        host, port = host or "127.0.0.1", int(port)
        if (host, port) == (self._host, self._port):
            return
        was_running = self._thread is not None
        if was_running:
            self.stop()
        self._host, self._port = host, port
        if was_running:
            self.start()
        else:
            self._set_state(LinkState(OFF, host, port))

    # ------------------------------------------------------------------

    @Slot(int, object)
    def _on_report(self, run: int, state: object) -> None:
        if run == self._run and isinstance(state, LinkState):
            self._set_state(state)

    def _set_state(self, state: LinkState) -> None:
        if state != self._state:
            self._state = state
            self.state_changed.emit(state)


__all__ = [
    "CAMERA_INSIDE",
    "CAMERA_OUTSIDE",
    "CLIENT_NAME",
    "CONNECTED",
    "CONNECT_TIMEOUT_S",
    "INCOMPATIBLE",
    "INSIM_CLOSED",
    "LFS_WINDOW_TITLE",
    "NOT_RUNNING",
    "OFF",
    "REJECTED",
    "REJECTED_RETRY_S",
    "RETRY_S",
    "SEARCHING",
    "UNREACHABLE",
    "LfsLink",
    "LinkState",
    "is_local_host",
    "lfs_window_present",
    "state_from_context",
]
