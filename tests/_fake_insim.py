"""A scripted stand-in for the InSim side of LFS, for client tests.

:class:`FakeInSim` listens on a local TCP port, frames what the client sends
by the InSim Size byte and answers IS_ISI the way LFS does. The packets it
sends are laid out from the structs of ``docs/InSim.txt`` with
:mod:`tests._wire`, not with the code under test.
"""

from __future__ import annotations

import asyncio
import contextlib
from collections.abc import Callable

from tests._wire import ISP, TINY, cstruct, insim_packet

# How long a test waits for something the client or the server must do.
WAIT_S = 5.0

# ---------------------------------------------------------------------------
# Packets LFS sends (InSim.txt structs)
# ---------------------------------------------------------------------------


def is_ver(
    *, req_i: int = 1, version: bytes = b"0.8B", product: bytes = b"S3", insim_ver: int = 10
):
    return insim_packet(
        ("byte", "Size", 20 // 4),
        ("byte", "Type", ISP["ISP_VER"]),
        ("byte", "ReqI", req_i),
        ("byte", "Zero", 0),
        ("char[8]", "Version", version),
        ("char[6]", "Product", product),
        ("byte", "InSimVer", insim_ver),
        ("byte", "Spare", 0),
    )


def is_tiny(sub_t: int, *, req_i: int = 0) -> bytes:
    return insim_packet(
        ("byte", "Size", 4 // 4),
        ("byte", "Type", ISP["ISP_TINY"]),
        ("byte", "ReqI", req_i),
        ("byte", "SubT", sub_t),
    )


def is_sta(
    *,
    req_i: int = 0,
    track: bytes = b"BL1",
    view_plid: int = 0,
    race_in_prog: int = 1,
    flags: int = 1,  # ISS_GAME
    in_game_cam: int = 3,  # VIEW_DRIVER
    replay_speed: float = 1.0,
):
    return insim_packet(
        ("byte", "Size", 28 // 4),
        ("byte", "Type", ISP["ISP_STA"]),
        ("byte", "ReqI", req_i),
        ("byte", "Zero", 0),
        ("float", "ReplaySpeed", replay_speed),
        ("word", "Flags", flags),
        ("byte", "InGameCam", in_game_cam),
        ("byte", "ViewPLID", view_plid),
        ("byte", "NumP", 1),
        ("byte", "NumConns", 1),
        ("byte", "NumFinished", 0),
        ("byte", "RaceInProg", race_in_prog),
        ("byte", "QualMins", 0),
        ("byte", "RaceLaps", 5),
        ("byte", "Sp2", 0),
        ("byte", "ServerStatus", 0),
        ("char[6]", "Track", track),
        ("byte", "Weather", 1),
        ("byte", "Wind", 0),
    )


def is_rst(
    *,
    req_i: int = 0,
    track: bytes = b"BL1",
    timing: int = 0x40 | 2,
    flags: int = 64 | 128,
    num_nodes: int = 402,
    finish: int = 364,
    splits: tuple[int, int, int] = (120, 250, 65535),
) -> bytes:
    return insim_packet(
        ("byte", "Size", 28 // 4),
        ("byte", "Type", ISP["ISP_RST"]),
        ("byte", "ReqI", req_i),
        ("byte", "Zero", 0),
        ("byte", "RaceLaps", 5),
        ("byte", "QualMins", 0),
        ("byte", "NumP", 1),
        ("byte", "Timing", timing),
        ("char[6]", "Track", track),
        ("byte", "Weather", 1),
        ("byte", "Wind", 0),
        ("word", "Flags", flags),
        ("word", "NumNodes", num_nodes),
        ("word", "Finish", finish),
        ("word", "Split1", splits[0]),
        ("word", "Split2", splits[1]),
        ("word", "Split3", splits[2]),
    )


def is_npl(
    plid: int,
    *,
    req_i: int = 0,
    ucid: int = 0,
    ptype: int = 0,
    pname: bytes = b"Driver",
    plate: bytes = b"PLATE",
    cname: bytes = b"XFG",
    num_p: int = 1,
    fuel: int = 50,
) -> bytes:
    return insim_packet(
        ("byte", "Size", 76 // 4),
        ("byte", "Type", ISP["ISP_NPL"]),
        ("byte", "ReqI", req_i),
        ("byte", "PLID", plid),
        ("byte", "UCID", ucid),
        ("byte", "PType", ptype),
        ("word", "Flags", 0),
        ("char[24]", "PName", pname),
        ("char[8]", "Plate", plate),
        ("char[4]", "CName", cname),
        ("char[16]", "SName", b"DEFAULT"),
        ("byte[4]", "Tyres", (2, 2, 2, 2)),
        ("byte", "H_Mass", 0),
        ("byte", "H_TRes", 0),
        ("byte", "Model", 0),
        ("byte", "Pass", 0),
        ("byte", "RWAdj", 0),
        ("byte", "FWAdj", 0),
        ("byte", "RIFlags", 0),
        ("byte", "Sp3", 0),
        ("byte", "SetF", 0),
        ("byte", "NumP", num_p),
        ("byte", "Config", 0),
        ("byte", "Fuel", fuel),
    )


def is_plp(plid: int) -> bytes:
    return insim_packet(
        ("byte", "Size", 4 // 4),
        ("byte", "Type", ISP["ISP_PLP"]),
        ("byte", "ReqI", 0),
        ("byte", "PLID", plid),
    )


def is_pll(plid: int) -> bytes:
    return insim_packet(
        ("byte", "Size", 4 // 4),
        ("byte", "Type", ISP["ISP_PLL"]),
        ("byte", "ReqI", 0),
        ("byte", "PLID", plid),
    )


def is_lap(
    plid: int, *, ltime: int = 90_000, etime: int = 90_000, fuel200: int = 100, laps_done: int = 1
) -> bytes:
    return insim_packet(
        ("byte", "Size", 20 // 4),
        ("byte", "Type", ISP["ISP_LAP"]),
        ("byte", "ReqI", 0),
        ("byte", "PLID", plid),
        ("unsigned", "LTime", ltime),
        ("unsigned", "ETime", etime),
        ("word", "LapsDone", laps_done),
        ("word", "Flags", 0),
        ("byte", "Sp0", 0),
        ("byte", "Penalty", 0),
        ("byte", "NumStops", 0),
        ("byte", "Fuel200", fuel200),
    )


def is_mci(*plids: int, lap: int = 1) -> bytes:
    cars = [
        cstruct(
            ("word", "Node", 10 + plid),
            ("word", "Lap", lap),
            ("byte", "PLID", plid),
            ("byte", "Position", index + 1),
            ("byte", "Info", 0),
            ("byte", "Sp3", 0),
            ("int", "X", plid * 65536),
            ("int", "Y", 0),
            ("int", "Z", 0),
            ("word", "Speed", 3276),
            ("word", "Direction", 0),
            ("word", "Heading", 0),
            ("short", "AngVel", 0),
        )
        for index, plid in enumerate(plids)
    ]
    return insim_packet(
        ("byte", "Size", (4 + 28 * len(cars)) // 4),
        ("byte", "Type", ISP["ISP_MCI"]),
        ("byte", "ReqI", 0),
        ("byte", "NumC", len(cars)),
        (f"CompCar[{len(cars)}]", "Info", cars),
    )


# ---------------------------------------------------------------------------
# The server
# ---------------------------------------------------------------------------


class FakeConnection:
    """One accepted client connection."""

    def __init__(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        self.reader = reader
        self.writer = writer
        self.received: list[bytes] = []  # whole packets, in arrival order
        self.closed = asyncio.Event()

    @property
    def isi(self) -> bytes | None:
        return next((p for p in self.received if p[1] == ISP["ISP_ISI"]), None)

    def tiny_requests(self) -> list[tuple[int, int]]:
        """``(SubT, ReqI)`` of every IS_TINY the client sent."""
        return [(p[3], p[2]) for p in self.received if p[1] == ISP["ISP_TINY"]]

    async def send(self, *packets: bytes) -> None:
        for packet in packets:
            self.writer.write(packet)
        await self.writer.drain()

    async def close(self) -> None:
        """Drop the connection, as LFS does when it exits or on ``/insim=0``."""
        self.writer.close()
        with contextlib.suppress(Exception):
            await self.writer.wait_closed()


class FakeInSim:
    """Accept InSim connections on ``127.0.0.1`` and play LFS.

    ``answer_isi`` — the packets sent in answer to IS_ISI, given its ReqI
    (default: one IS_VER announcing InSim 10); return ``None`` to stay
    silent and ``"close"`` to hang up, as LFS does on a wrong admin password.
    A list that ends with ``"close"`` is sent and the connection dropped
    right after it. ``on_tiny`` maps a TINY subtype to the packets sent in
    answer to that request, given its ReqI.
    """

    def __init__(
        self,
        *,
        answer_isi: Callable[[int], list | str | None] | None = None,
        on_tiny: dict[int, Callable[[int], list[bytes]]] | None = None,
    ) -> None:
        self.answer_isi = answer_isi or (lambda req_i: [is_ver(req_i=req_i)])
        self.on_tiny = on_tiny or {}
        self.connections: list[FakeConnection] = []
        self.port = 0
        self._server: asyncio.Server | None = None
        self._accepted = asyncio.Condition()

    async def __aenter__(self) -> FakeInSim:
        await self.resume()
        return self

    async def __aexit__(self, *exc) -> None:
        await self.pause()

    async def resume(self) -> None:
        """Listen (again): LFS is running with InSim enabled, on the same port."""
        self._server = await asyncio.start_server(self._serve, "127.0.0.1", self.port)
        self.port = self._server.sockets[0].getsockname()[1]

    async def pause(self) -> None:
        """Stop listening and drop every connection: LFS has gone away."""
        server, self._server = self._server, None
        if server is None:
            return
        server.close()
        for conn in self.connections:
            await conn.close()
        with contextlib.suppress(Exception):
            await asyncio.wait_for(server.wait_closed(), 2.0)

    async def connection(self, index: int) -> FakeConnection:
        """The ``index``-th connection accepted so far, waiting for it if needed."""
        async with self._accepted:
            await asyncio.wait_for(
                self._accepted.wait_for(lambda: len(self.connections) > index), WAIT_S
            )
        return self.connections[index]

    async def _serve(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        conn = FakeConnection(reader, writer)
        async with self._accepted:
            self.connections.append(conn)
            self._accepted.notify_all()
        try:
            while True:
                head = await reader.readexactly(1)
                packet = head + await reader.readexactly(head[0] * 4 - 1)
                conn.received.append(packet)
                if packet[1] == ISP["ISP_ISI"]:
                    answer = self.answer_isi(packet[2])
                    if answer == "close":
                        break
                    if answer:
                        hang_up = answer[-1] == "close"
                        await conn.send(*(answer[:-1] if hang_up else answer))
                        if hang_up:
                            break
                elif packet[1] == ISP["ISP_TINY"]:
                    if packet[3] == TINY["TINY_CLOSE"]:
                        break
                    reply = self.on_tiny.get(packet[3])
                    if reply is not None:
                        await conn.send(*reply(packet[2]))
        except (asyncio.IncompleteReadError, ConnectionError):
            pass
        finally:
            writer.close()
            conn.closed.set()


async def until(condition: Callable[[], object]) -> None:
    """Wait until ``condition()`` is truthy; fail the test after ``WAIT_S``."""
    deadline = asyncio.get_running_loop().time() + WAIT_S
    while not condition():
        if asyncio.get_running_loop().time() > deadline:
            raise AssertionError("condition not met in time")
        await asyncio.sleep(0.01)
