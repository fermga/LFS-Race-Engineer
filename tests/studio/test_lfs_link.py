"""Studio's own look at LFS, against a scripted LFS (tests/_fake_insim.py).

The light of the capture bar must tell "LFS is not running" from "InSim is
closed" from "connected", name the track, the car and the camera, and do
it without a capture running. The monitor that feeds it holds an InSim
connection of its own on a worker thread: these tests check what it
reports, that it only reads, that it comes back by itself, and that
nothing of it is left once it is stopped.

No test here talks to a real LFS: the server is the fake one, on a port
the system picks, and the look for the LFS window is replaced by a stub.
"""

from __future__ import annotations

import asyncio
import logging
import socket
import sys
import threading
import time
from collections.abc import Callable

import pytest

pytest.importorskip("PySide6")

from PySide6.QtCore import QCoreApplication, QEvent

from lfs_telemetry.studio import lfs_link
from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.lfs_link import (
    CAMERA_INSIDE,
    CAMERA_OUTSIDE,
    CLIENT_NAME,
    CONNECTED,
    INCOMPATIBLE,
    INSIM_CLOSED,
    NOT_RUNNING,
    OFF,
    REJECTED,
    SEARCHING,
    UNREACHABLE,
    LfsLink,
    LinkState,
    state_from_context,
)
from lfs_telemetry.telemetry.protocol.insim import RaceContext
from lfs_telemetry.telemetry.protocol.packets import (
    InSimNewPlayer,
    InSimPlayerTelepit,
    InSimState,
    InSimVersion,
)
from tests._fake_insim import (
    WAIT_S,
    FakeInSim,
    is_npl,
    is_pll,
    is_sta,
    is_tiny,
    is_ver,
    until,
)
from tests._wire import ISP, TINY, insim_packet, read_cstruct

# InSim.txt: "struct IS_ISI // InSim Init - packet to initialise the InSim system".
IS_ISI = (
    ("byte", "Size"),
    ("byte", "Type"),
    ("byte", "ReqI"),
    ("byte", "Zero"),
    ("word", "UDPPort"),
    ("word", "Flags"),
    ("byte", "InSimVer"),
    ("byte", "Prefix"),
    ("word", "Interval"),
    ("char[16]", "Admin"),
    ("char[16]", "IName"),
)
# InSim.txt: "ISS state flags" and the "view identifiers" of InGameCam.
ISS_GAME, ISS_SHIFTU, ISS_FRONT_END = 1, 8, 256
VIEW_FOLLOW, VIEW_HELI, VIEW_CAM, VIEW_DRIVER, VIEW_CUSTOM = 0, 1, 2, 3, 4
PTYPE_REMOTE = 4
ISF_LOCAL = 4

# Long enough for a dozen retries of a link that should stay quiet.
QUIET_S = 0.4


@pytest.fixture(scope="module")
def qapp():
    return create_app([sys.argv[0]])


def _monitor_threads() -> list[threading.Thread]:
    return [t for t in threading.enumerate() if t.name == "lfs-link" and t.is_alive()]


@pytest.fixture
def link_to(qapp):
    """Build links that retry within milliseconds; all are stopped at the end."""
    links: list[LfsLink] = []

    def build(
        port: int,
        *,
        host: str = "127.0.0.1",
        probe: Callable[[], bool | None] | None = lambda: True,
        **options,
    ) -> LfsLink:
        # The short connection timeout matters on Windows, where a
        # connection to a closed local port takes two seconds to be refused.
        options.setdefault("retry_s", 0.05)
        options.setdefault("connect_timeout_s", 0.5)
        link = LfsLink(host=host, port=port, window_probe=probe, **options)
        links.append(link)
        return link

    yield build
    for link in links:
        link.stop()
    assert _monitor_threads() == [], "a monitor thread outlived its link"


def an_lfs(
    *,
    version: bytes = b"0.8D",
    track: bytes = b"BL1",
    car: bytes = b"XFG",
    cam: int = VIEW_DRIVER,
    flags: int = ISS_GAME,
) -> FakeInSim:
    """An LFS in a session, one local car on screen, that answers the two requests."""
    return FakeInSim(
        answer_isi=lambda req_i: [is_ver(req_i=req_i, version=version, product=b"S3")],
        on_tiny={
            TINY["TINY_SST"]: lambda req_i: [
                is_sta(req_i=req_i, track=track, view_plid=1, in_game_cam=cam, flags=flags)
            ],
            TINY["TINY_NPL"]: lambda req_i: [is_npl(1, req_i=req_i, cname=car)],
        },
    )


def closed_port() -> int:
    """A local port nobody listens on."""
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return int(probe.getsockname()[1])


async def seen(link: LfsLink, wanted: Callable[[LinkState], bool]) -> LinkState:
    """Wait for a state of the link, delivering what its thread has queued."""
    deadline = time.monotonic() + WAIT_S
    while True:
        QCoreApplication.processEvents()
        state = link.state
        if wanted(state):
            return state
        if time.monotonic() > deadline:
            raise AssertionError(f"the link stayed at {state}")
        await asyncio.sleep(0.01)


async def quiet(link: LfsLink) -> None:
    """Let time pass, with the event loops running, for things that must not happen."""
    deadline = time.monotonic() + QUIET_S
    while time.monotonic() < deadline:
        QCoreApplication.processEvents()
        await asyncio.sleep(0.01)


def _on_xfg(state: LinkState) -> bool:
    return state.connected and state.car == "XFG"


# ---------------------------------------------------------------------------
# Connected
# ---------------------------------------------------------------------------


async def test_it_connects_and_reports_version_track_car_and_camera(link_to):
    async with an_lfs() as lfs:
        link = link_to(lfs.port)
        assert link.state == LinkState(OFF, "127.0.0.1", lfs.port)
        assert not link.running

        link.start()
        assert link.state.status == SEARCHING, "known at once, before any answer"
        assert link.running

        state = await seen(link, _on_xfg)
        assert state == LinkState(
            CONNECTED,
            "127.0.0.1",
            lfs.port,
            lfs_version="0.8D",
            lfs_product="S3",
            track="BL1",
            car="XFG",
            camera=CAMERA_INSIDE,
        )


async def test_it_only_reads(link_to):
    """IS_ISI, the two requests for the present state, and the keep-alive answer."""
    async with an_lfs() as lfs:
        link = link_to(lfs.port)
        link.start()
        await seen(link, _on_xfg)
        conn = await lfs.connection(0)

        isi = read_cstruct(conn.isi, *IS_ISI)
        assert isi["IName"].rstrip(b"\x00") == CLIENT_NAME.encode() == b"RaceEngineer UI"
        assert isi["InSimVer"] == 10 and isi["ReqI"] != 0
        # No IS_MCI or IS_NLP, no contact, object-hit or hot-lap reports.
        assert isi["Flags"] == ISF_LOCAL
        assert (isi["Interval"], isi["UDPPort"], isi["Prefix"]) == (0, 0, 0)
        assert isi["Admin"] == bytes(16)
        assert conn.tiny_requests() == [(TINY["TINY_SST"], 1), (TINY["TINY_NPL"], 1)]

        # "LFS will send a blank IS_TINY packet like this every 30 seconds ...
        # You should reply with a blank IS_TINY packet".
        await conn.send(is_tiny(TINY["TINY_NONE"]))
        await until(lambda: (TINY["TINY_NONE"], 0) in conn.tiny_requests())

        # Whatever LFS reports afterwards, nothing more is sent to it.
        await conn.send(
            is_sta(track=b"AS5R", view_plid=1, in_game_cam=VIEW_HELI),
            is_npl(2, ptype=PTYPE_REMOTE, cname=b"FBM", num_p=2),
            is_pll(2),
        )
        await seen(link, lambda s: s.track == "AS5R")
        await quiet(link)
        assert len(conn.received) == 4, "IS_ISI, TINY_SST, TINY_NPL and one keep-alive answer"
        assert len(lfs.connections) == 1, "one connection, kept open"


async def test_an_outside_camera_is_reported_and_so_is_coming_back_inside(link_to):
    async with an_lfs() as lfs:
        link = link_to(lfs.port)
        link.start()
        assert (await seen(link, _on_xfg)).camera == CAMERA_INSIDE
        conn = await lfs.connection(0)

        for outside in (VIEW_FOLLOW, VIEW_HELI, VIEW_CAM):
            await conn.send(is_sta(view_plid=1, in_game_cam=outside))
            state = await seen(link, lambda s: s.camera == CAMERA_OUTSIDE)
            assert state.connected and state.car == "XFG", "still connected: a warning, no more"

            await conn.send(is_sta(view_plid=1, in_game_cam=VIEW_CUSTOM))
            await seen(link, lambda s: s.camera == CAMERA_INSIDE)

        # Free view (Shift+U): the selected camera is still the cockpit, and
        # LFS sends nothing from there either.
        await conn.send(is_sta(view_plid=1, in_game_cam=VIEW_DRIVER, flags=ISS_GAME | ISS_SHIFTU))
        await seen(link, lambda s: s.camera == CAMERA_OUTSIDE)


def is_plp(plid: int) -> bytes:
    """IS_PLP: "Player Pits (go to settings - stays in player list)"."""
    return insim_packet(
        ("byte", "Size", 4 // 4),
        ("byte", "Type", ISP["ISP_PLP"]),
        ("byte", "ReqI", 0),
        ("byte", "PLID", plid),
    )


async def test_the_car_is_the_one_on_screen(link_to):
    async with an_lfs() as lfs:
        link = link_to(lfs.port)
        link.start()
        await seen(link, _on_xfg)
        conn = await lfs.connection(0)

        # Somebody else's car is put on screen.
        await conn.send(
            is_npl(2, ptype=PTYPE_REMOTE, cname=b"FBM", num_p=2),
            is_sta(view_plid=2, in_game_cam=VIEW_DRIVER),
        )
        await seen(link, lambda s: s.car == "FBM")

        # It leaves the race: no car is named until LFS says which one is on screen.
        await conn.send(is_pll(2))
        state = await seen(link, lambda s: s.car == "")
        assert state.connected and state.track == "BL1" and state.camera == ""

        await conn.send(is_sta(view_plid=1, in_game_cam=VIEW_DRIVER))
        await seen(link, lambda s: s.car == "XFG" and s.camera == CAMERA_INSIDE)

        # In the garage (Shift+P) there is no camera to warn about ...
        await conn.send(is_plp(1))
        await seen(link, lambda s: s.car == "XFG" and s.camera == "")
        # ... and leaving the pits brings it back.
        await conn.send(is_npl(1, cname=b"XFG"))
        await seen(link, lambda s: s.camera == CAMERA_INSIDE)


async def test_states_arrive_on_the_gui_thread(link_to):
    async with an_lfs() as lfs:
        link = link_to(lfs.port)
        arrivals: list[tuple[int, str]] = []
        link.state_changed.connect(lambda s: arrivals.append((threading.get_ident(), s.status)))
        link.start()
        await seen(link, _on_xfg)

    assert {thread for thread, _status in arrivals} == {threading.get_ident()}
    assert [status for _thread, status in arrivals][:2] == [SEARCHING, CONNECTED]


# ---------------------------------------------------------------------------
# LFS goes away, comes back, or was never there
# ---------------------------------------------------------------------------


async def test_lfs_going_away_is_noticed_and_coming_back_is_too(link_to):
    async with an_lfs() as lfs:
        link = link_to(lfs.port)
        link.start()
        await seen(link, _on_xfg)

        await lfs.pause()  # LFS exits, or "/insim 0"
        state = await seen(link, lambda s: not s.connected)
        assert state == LinkState(INSIM_CLOSED, "127.0.0.1", lfs.port), "nothing kept of before"

        await lfs.resume()  # the same port again
        await seen(link, _on_xfg)  # by itself
        assert len(lfs.connections) == 2
        assert lfs.connections[1].isi is not None, "the whole handshake again"


async def test_a_stream_that_is_no_longer_insim_is_dropped_and_tried_again(link_to):
    """No packet has size 0: what comes after it would be read out of step."""
    async with an_lfs() as lfs:
        link = link_to(lfs.port)
        link.start()
        await seen(link, _on_xfg)
        first = await lfs.connection(0)
        await first.send(bytes(4))
        await lfs.connection(1)  # by itself
        await seen(link, _on_xfg)


@pytest.mark.parametrize(
    ("window", "status"),
    [(True, INSIM_CLOSED), (False, NOT_RUNNING), (None, UNREACHABLE)],
    ids=["LFS is running", "LFS is not running", "nobody can tell"],
)
async def test_a_port_that_does_not_answer(link_to, window, status):
    port = closed_port()
    link = link_to(port, probe=lambda: window)
    link.start()

    state = await seen(link, lambda s: s.status not in (SEARCHING, OFF))
    assert state == LinkState(status, "127.0.0.1", port)


async def test_the_window_is_looked_for_once_per_attempt_and_off_the_gui_thread(link_to):
    calls: list[int] = []

    def probe() -> bool:
        calls.append(threading.get_ident())
        return False

    link = link_to(closed_port(), probe=probe, retry_s=30.0)
    link.start()
    await seen(link, lambda s: s.status == NOT_RUNNING)
    await quiet(link)

    assert len(calls) == 1, "one attempt so far, one look"
    assert calls[0] != threading.get_ident()


async def test_the_default_way_to_look_for_lfs_is_the_module_function(link_to, monkeypatch):
    monkeypatch.setattr(lfs_link, "lfs_window_present", lambda: True)
    link = link_to(closed_port(), probe=None)
    link.start()
    await seen(link, lambda s: s.status == INSIM_CLOSED)


def test_a_window_is_only_looked_for_on_this_machine():
    def probe() -> bool:
        raise AssertionError("LFS on another machine has no window here")

    for host in ("192.168.1.20", "lfs.example"):
        monitor = lfs_link._Monitor(
            host,
            29999,
            retry_s=1.0,
            rejected_retry_s=1.0,
            connect_timeout_s=1.0,
            window_probe=probe,
            publish=lambda _state: None,
        )
        assert monitor._no_answer() == LinkState(UNREACHABLE, host, 29999)

    for host in ("127.0.0.1", "localhost", "LocalHost", "::1", ""):
        assert lfs_link.is_local_host(host)
    assert not lfs_link.is_local_host("192.168.1.20")


def test_a_probe_that_fails_means_nobody_can_tell():
    def probe() -> bool:
        raise OSError("no window manager")

    monitor = lfs_link._Monitor(
        "127.0.0.1",
        29999,
        retry_s=1.0,
        rejected_retry_s=1.0,
        connect_timeout_s=1.0,
        window_probe=probe,
        publish=lambda _state: None,
    )
    assert monitor._no_answer().status == UNREACHABLE


def test_looking_for_the_lfs_window_never_raises(monkeypatch):
    # The real call: a question to the window manager, nothing sent to LFS.
    assert lfs_link.lfs_window_present() in (True, False, None)
    if sys.platform == "win32":
        assert lfs_link.lfs_window_present() is not None

        asked: list[tuple[object, object]] = []

        def find(class_name, title):
            asked.append((class_name, title))
            return 0x1234

        monkeypatch.setattr(lfs_link, "_find_window", lambda: find)
        assert lfs_link.lfs_window_present() is True
        assert asked == [(None, "Live for Speed")]

        def broken():
            raise OSError("user32 is not there")

        monkeypatch.setattr(lfs_link, "_find_window", broken)
        assert lfs_link.lfs_window_present() is None

    monkeypatch.setattr(sys, "platform", "linux")
    assert lfs_link.lfs_window_present() is None


# ---------------------------------------------------------------------------
# Something answers, and it cannot be used
# ---------------------------------------------------------------------------


async def test_a_handshake_that_fails_is_rejected_and_not_hammered(link_to):
    """LFS hangs up on IS_ISI (an admin password): one line on its screen, not one every 2 s."""
    async with FakeInSim(answer_isi=lambda _req_i: "close") as lfs:
        link = link_to(lfs.port)
        link.start()

        state = await seen(link, lambda s: s.status not in (SEARCHING, OFF))
        assert state == LinkState(REJECTED, "127.0.0.1", lfs.port)
        await quiet(link)
        assert len(lfs.connections) == 1


async def test_a_rejected_handshake_is_tried_again_later(link_to):
    async with FakeInSim(answer_isi=lambda _req_i: "close") as lfs:
        link = link_to(lfs.port, rejected_retry_s=0.05)
        link.start()
        await seen(link, lambda s: s.status == REJECTED)
        await lfs.connection(2)


async def test_a_server_that_says_nothing_is_rejected(link_to, monkeypatch):
    monkeypatch.setattr(lfs_link, "_HANDSHAKE_TIMEOUT_S", 0.2)
    async with FakeInSim(answer_isi=lambda _req_i: None) as lfs:
        link = link_to(lfs.port)
        link.start()
        await seen(link, lambda s: s.status == REJECTED)


async def test_an_lfs_that_speaks_another_insim_is_incompatible(link_to):
    def answer(req_i: int) -> list[bytes]:
        return [is_ver(req_i=req_i, version=b"0.6R", product=b"S2", insim_ver=8)]

    async with FakeInSim(answer_isi=answer) as lfs:
        link = link_to(lfs.port)
        link.start()

        state = await seen(link, lambda s: s.status not in (SEARCHING, OFF))
        assert state == LinkState(
            INCOMPATIBLE,
            "127.0.0.1",
            lfs.port,
            lfs_version="0.6R",
            lfs_product="S2",
            insim_version=8,
        )
        await quiet(link)
        assert len(lfs.connections) == 1
        assert lfs.connections[0].tiny_requests() == [], "nothing is asked of an LFS we cannot read"


# ---------------------------------------------------------------------------
# Stopping
# ---------------------------------------------------------------------------


async def test_stop_closes_the_connection_and_ends_the_thread(link_to):
    async with an_lfs() as lfs:
        link = link_to(lfs.port)
        link.start()
        await seen(link, _on_xfg)
        conn = await lfs.connection(0)

        link.stop()

        assert not link.running and _monitor_threads() == []
        assert link.state == LinkState(OFF, "127.0.0.1", lfs.port)
        await asyncio.wait_for(conn.closed.wait(), WAIT_S)
        await quiet(link)
        assert len(lfs.connections) == 1, "no attempt after stop"
        assert link.state.status == OFF, "and no late state either"


async def test_no_attempt_is_left_running_after_stop(link_to):
    """Stopped while LFS is away: it must not connect when LFS comes back."""
    async with an_lfs() as lfs:
        await lfs.pause()
        link = link_to(lfs.port)
        link.start()
        await seen(link, lambda s: s.status == INSIM_CLOSED)

        link.stop()
        await lfs.resume()
        await quiet(link)

        assert lfs.connections == []
        assert _monitor_threads() == []


def test_stop_does_not_wait_for_a_connection_attempt(link_to):
    """Windows takes two seconds to refuse a local connection; closing the window does not."""
    link = link_to(closed_port(), connect_timeout_s=30.0, retry_s=30.0)
    link.start()
    time.sleep(0.05)  # the attempt is under way

    began = time.monotonic()
    link.stop()

    assert time.monotonic() - began < 1.0
    assert not link.running and _monitor_threads() == []


async def test_a_monitor_that_breaks_does_not_leave_the_light_on(link_to, monkeypatch, caplog):
    """An error nobody foresaw ends the thread: the state must not stay "connected"."""
    async with an_lfs() as lfs:
        link = link_to(lfs.port)
        link.start()
        await seen(link, _on_xfg)

        def broken(_context, _host, _port):
            raise RuntimeError("a bug in the monitor")

        monkeypatch.setattr(lfs_link, "state_from_context", broken)
        conn = await lfs.connection(0)
        await conn.send(is_sta(view_plid=1, in_game_cam=VIEW_HELI))

        await seen(link, lambda s: s.status == OFF)
        assert not link.running
        errors = [r for r in caplog.records if r.levelno >= logging.ERROR]
        assert len(errors) == 1 and "a bug in the monitor" in str(errors[0].exc_info[1])
        await asyncio.wait_for(conn.closed.wait(), WAIT_S)


def test_start_and_stop_can_be_repeated(link_to):
    link = link_to(closed_port(), retry_s=30.0)
    link.stop()  # never started
    assert link.state.status == OFF

    link.start()
    link.start()
    assert len(_monitor_threads()) == 1

    link.stop()
    link.stop()
    assert _monitor_threads() == []

    link.start()  # and again
    assert len(_monitor_threads()) == 1


def test_a_link_destroyed_without_stop_ends_its_thread(qapp):
    link = LfsLink(port=closed_port(), retry_s=30.0, connect_timeout_s=30.0, window_probe=bool)
    link.start()
    threads = _monitor_threads()
    assert len(threads) == 1

    link.deleteLater()
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete.value)

    threads[0].join(WAIT_S)
    assert _monitor_threads() == []


async def test_set_target_moves_the_link_to_another_lfs(link_to):
    async with an_lfs(track=b"BL1") as first, an_lfs(track=b"SO4", car=b"FZ5") as second:
        link = link_to(first.port)
        link.set_target("127.0.0.1", first.port)  # the same: nothing happens
        assert not link.running

        link.set_target("127.0.0.1", second.port)  # not running: only remembered
        assert not link.running and link.state == LinkState(OFF, "127.0.0.1", second.port)
        link.set_target("127.0.0.1", first.port)

        link.start()
        await seen(link, lambda s: s.track == "BL1" and s.car == "XFG")
        old = await first.connection(0)

        link.set_target("127.0.0.1", second.port)

        state = await seen(link, lambda s: s.connected and s.car == "FZ5")
        assert (state.port, state.track) == (second.port, "SO4")
        await asyncio.wait_for(old.closed.wait(), WAIT_S)
        assert len(_monitor_threads()) == 1


# ---------------------------------------------------------------------------
# The log
# ---------------------------------------------------------------------------


async def test_one_log_line_per_change_of_status(link_to, caplog):
    caplog.set_level(logging.INFO, logger=lfs_link.__name__)

    def lines() -> list[str]:
        return [r.getMessage() for r in caplog.records if r.name == lfs_link.__name__]

    async with an_lfs() as lfs:
        link = link_to(lfs.port)
        link.start()
        await seen(link, _on_xfg)
        conn = await lfs.connection(0)
        for cam in (VIEW_HELI, VIEW_DRIVER, VIEW_CAM, VIEW_CUSTOM):
            await conn.send(is_sta(view_plid=1, in_game_cam=cam))
        await seen(link, lambda s: s.camera == CAMERA_INSIDE)
        assert len(lines()) == 1 and "connected to LFS 0.8D S3" in lines()[0]

        await lfs.pause()
        await seen(link, lambda s: s.status == INSIM_CLOSED)
        await quiet(link)  # a dozen failed attempts later
        assert len(lines()) == 2 and "insim_closed" in lines()[1]


# ---------------------------------------------------------------------------
# From what InSim said to the state (no connection needed)
# ---------------------------------------------------------------------------


def _context(*packets: bytes) -> RaceContext:
    context = RaceContext()
    parsers = {
        ISP["ISP_VER"]: InSimVersion.parse,
        ISP["ISP_STA"]: InSimState.parse,
        ISP["ISP_NPL"]: InSimNewPlayer.parse,
        ISP["ISP_PLP"]: InSimPlayerTelepit.parse,
    }
    for packet in packets:
        context.update(parsers[packet[1]](packet))
    return context


def test_the_entry_screen_names_no_track_car_or_camera():
    context = _context(
        is_ver(version=b"0.8D"), is_sta(track=b"", flags=ISS_FRONT_END, in_game_cam=VIEW_DRIVER)
    )
    assert state_from_context(context, "127.0.0.1", 29999) == LinkState(
        CONNECTED, "127.0.0.1", 29999, lfs_version="0.8D", lfs_product="S3"
    )


def test_a_camera_is_only_reported_for_a_car_on_screen_in_a_session():
    def camera(*packets: bytes) -> str:
        return state_from_context(_context(is_ver(), *packets), "h", 1).camera

    in_car = is_sta(view_plid=1, in_game_cam=VIEW_DRIVER)
    assert camera(in_car) == "", "no player known yet"
    assert camera(in_car, is_npl(1)) == CAMERA_INSIDE
    assert camera(is_sta(view_plid=1, in_game_cam=VIEW_CUSTOM), is_npl(1)) == CAMERA_INSIDE
    assert camera(is_sta(view_plid=1, in_game_cam=VIEW_FOLLOW), is_npl(1)) == CAMERA_OUTSIDE
    assert camera(is_sta(view_plid=1, in_game_cam=VIEW_DRIVER, flags=0), is_npl(1)) == ""
    assert camera(in_car, is_npl(1), is_plp(1)) == "", "in the garage"
