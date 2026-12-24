"""Next-stop messages on one simulated, loopback-only InSim connection."""

import asyncio
import struct
from threading import Event

import pytest

from lfs_telemetry.telemetry.protocol import insim
from lfs_telemetry.telemetry.protocol.packets import (
    CCI_LAG,
    CCI_RETIRED,
    ISS_FRONT_END,
    ISS_GAME,
    ISS_MULTI,
    ISS_PAUSED,
    ISS_REPLAY,
    ISS_SHIFTU,
    PIF_INPITS,
    PTYPE_AI,
    PTYPE_REMOTE,
)
from tests._fake_insim import FakeInSim, is_mci, is_npl, is_pll, is_rst, is_sta, is_tiny, until
from tests._wire import ISP, TINY

_LINES = ("/pitins fuel 20", "/pitins tyres always", "/pitins ftyre r3")
_TARGET = {"track": "BL1", "mode": "race", "plid": 7, "is_current": lambda: True}


def _rip(req, *, error=4, mpr=0, paused=0, name=b""):
    return struct.pack("<8BII64s", 20, ISP["ISP_RIP"], req, error, mpr, paused, 0, 0, 0, 0, name)


def _game(*, flags=ISS_GAME, race=1, roster=None, position=None, final=None):
    def positions(req):
        packet = bytearray(position or is_mci(7))
        packet[2] = req
        return [bytes(packet)]

    return FakeInSim(
        on_tiny={
            TINY["TINY_SST"]: lambda req: [
                is_sta(req_i=req, flags=flags, race_in_prog=race, view_plid=7)
            ],
            TINY["TINY_NPL"]: lambda req: roster or [is_npl(7, req_i=req)],
            TINY["TINY_MCI"]: positions,
            TINY["TINY_RIP"]: final
            or (lambda req: [_rip(req, paused=int(bool(flags & ISS_PAUSED)))]),
        }
    )


async def _messages(game):
    assert len(game.connections) == 1
    conn = game.connections[0]
    await asyncio.wait_for(conn.closed.wait(), timeout=1)
    return [p for p in conn.received if p[1] == ISP["ISP_MST"]]


@pytest.mark.parametrize(
    ("flags", "race", "mode"),
    [
        (ISS_GAME, 0, "practice"),
        (ISS_GAME | ISS_PAUSED, 1, "race"),
        (ISS_GAME | ISS_MULTI, 2, "qualifying"),
    ],
)
async def test_only_a_verified_local_human_gets_individual_next_stop_packets(flags, race, mode):
    async with _game(flags=flags, race=race) as game:
        target = dict(_TARGET, port=game.port, mode=mode)
        assert await insim.InSimClient.send_pit_plan(_LINES, **target)
        assert await _messages(game) == [
            struct.pack("<4B64s", 17, ISP["ISP_MST"], 0, 0, line.encode("ascii")) for line in _LINES
        ]
        assert game.connections[0].tiny_requests()[-1] == (TINY["TINY_CLOSE"], 0)


@pytest.mark.parametrize(
    ("wire", "expected", "allowed"),
    [
        (b"XFG", "XFG", True),
        (b"XRG", "XFG", False),
        (b"", "XFG", False),
        (b"\xfe\xf1\x56", "56f1fe", True),
        (b"\xfe\xf1\x56", "56f1ff", False),
    ],
)
async def test_verify_car_before_applying_a_plan_to_a_reused_player_slot(wire, expected, allowed):
    async with _game(roster=[is_npl(7, req_i=1, cname=wire)]) as game:
        sent = await insim.InSimClient.send_pit_plan(
            _LINES, car=expected, port=game.port, **_TARGET
        )
        assert sent is allowed
        assert len(await _messages(game)) == (len(_LINES) if allowed else 0)


async def test_a_bad_line_rejects_the_whole_batch_before_connecting():
    async with _game() as game:
        for bad in (
            "",
            "/chat",
            "/pitins ",
            "/pitins fuel 2; /restart",
            "/pitins fuel 2/restart",
            "/pitins fuel 1\r\n/exit",
            "/pitins tyres always\0",
            "/pitins fuél 3",
            "/pitins " + "x" * 56,
            "/pitins fuel\t1",
            "/pitins fuel 1|exit",
            "/pitins ^1fuel 1",
            "/pitins cancel",
            "/pitins fuel 20 tyres always",
        ):
            assert not await insim.InSimClient.send_pit_plan(
                (*_LINES, bad), port=game.port, **_TARGET
            )
        for invalid in ([], list(_LINES), (), (None,), b"/pitins fuel 20"):
            assert not await insim.InSimClient.send_pit_plan(invalid, port=game.port, **_TARGET)
        for override in (
            {"plid": True},
            {"plid": 0},
            {"is_current": lambda: False},
            {"mode": "other"},
        ):
            assert not await insim.InSimClient.send_pit_plan(
                _LINES, port=game.port, **(_TARGET | override)
            )
        assert not game.connections


def _with_info(info):
    packet = bytearray(is_mci(7))
    packet[10] = info
    return bytes(packet)


def _in_pits():
    packet = bytearray(is_npl(7, req_i=1))
    struct.pack_into("<H", packet, 6, PIF_INPITS)
    return bytes(packet)


@pytest.mark.parametrize(
    "conditions",
    [
        {"flags": ISS_GAME | ISS_REPLAY},
        {"flags": ISS_GAME | ISS_SHIFTU},
        {"flags": ISS_FRONT_END},
        {"race": 2},
        {"roster": [is_npl(7, req_i=1, ptype=PTYPE_AI)]},
        {"roster": [is_npl(7, req_i=1, ptype=PTYPE_REMOTE)]},
        {
            "roster": [
                bytes((14, ISP["ISP_NCN"], 1, 0)) + bytes(50) + bytes((4, 0)),
                is_npl(7, req_i=1),
            ]
        },
        {"roster": [_in_pits()]},
        {"position": _with_info(CCI_LAG)},
        {"position": _with_info(CCI_RETIRED)},
        {"position": is_mci(7, 8)},
        {"final": lambda req: [_rip(req, error=0, mpr=1, name=b"race")]},
        {"final": lambda req: [_rip(req, error=0, name=b"practice")]},
        {"final": lambda req: [_rip(req, error=3)]},
        {"final": lambda req: [_rip(req, name=b"unexpected")]},
    ],
)
async def test_ambiguous_stale_or_replay_context_cannot_receive_instructions(conditions):
    async with _game(**conditions) as game:
        assert not await insim.InSimClient.send_pit_plan(_LINES, port=game.port, **_TARGET)
        assert not await _messages(game)


@pytest.mark.parametrize(
    "interruption",
    [
        is_rst(),
        is_tiny(TINY["TINY_REN"]),
        is_mci(7),  # Unsolicited MCI on a connection without a subscription.
        is_pll(7),
        is_npl(7, req_i=0),
        is_sta(view_plid=8),
        is_sta(track=b"SO4", view_plid=7),
        is_sta(race_in_prog=2, view_plid=7),
        is_sta(flags=ISS_GAME | ISS_MULTI, view_plid=7),
        bytes((1, ISP["ISP_PLP"], 0, 7)),
        bytes((2, ISP["ISP_TOC"], 0, 7, 0, 3, 0, 0)),
        bytes((6, ISP["ISP_PIT"], 0, 7)) + bytes(20),
        bytes((3, ISP["ISP_PSF"], 0, 7)) + bytes(8),
    ],
)
async def test_changes_during_the_final_live_check_abort_the_plan(interruption):
    async with _game(final=lambda req: [interruption, _rip(req)]) as game:
        assert not await insim.InSimClient.send_pit_plan(_LINES, port=game.port, **_TARGET)
        assert not await _messages(game)


async def test_revocation_while_waiting_for_the_last_reply_prevents_every_line():
    revoked = Event()

    def revoke(req):
        revoked.set()
        return [_rip(req)]

    async with _game(final=revoke) as game:
        target = dict(_TARGET, port=game.port, is_current=lambda: not revoked.is_set())
        assert not await insim.InSimClient.send_pit_plan(_LINES, **target)
        assert revoked.is_set()
        assert not await _messages(game)


def _mso(value, *, user=0, ucid=0, plid=0, start=0, codepage=0):
    text = value + bytes(4 - len(value) % 4)
    return bytes([2 + len(text) // 4, ISP["ISP_MSO"], 0, codepage, ucid, plid, user, start]) + text


async def test_only_requested_system_echoes_reach_the_caller_in_plan_order(caplog):
    from lfs_telemetry.app.observer_pit_client import send_plan
    from lfs_telemetry.app.observer_pit_plan import accepted_values

    replies = []
    lines = (
        "/pitins fuel 20",
        "/pitins fpressure_l 1.37",
        "/pitins ftyre r3",
        "/pitins rcamber_r 4.5",
        "/pitins fwing 27",
        "/pitins symmetric no",
        "/pitins repair no",
        "/pitins tyres always",
    )
    async with _game() as game:
        task = asyncio.create_task(
            asyncio.to_thread(send_plan, lines, port=game.port, **_TARGET, on_reply=replies.append)
        )
        conn = await game.connection(0)
        await until(lambda: any(p[1] == ISP["ISP_MST"] for p in conn.received))
        await conn.send(
            _mso(b"fuel 44", user=1),
            _mso(b"fuel 45", ucid=5),
            _mso(b"fuel 46", plid=7),
            _mso(b"fuel 47", start=3),
            _mso(b"fuel 48 private message"),
            _mso(b"fuel 120"),
            _mso(b"fpressure_l 3.2 private"),
            _mso(b"rpressure_r 1.5 bar"),
            _mso(b"tyres 99"),
            _mso(b"fpressure_l 0,55 bar", codepage=1),
            _mso(b"rcamber_r -4.5"),
            _mso(b"fuel 23"),
            _mso(b"ftyre R4"),
            _mso(b"fwing 24"),
            _mso(b"symmetric no"),
            _mso(b"repair no"),
        )
        assert await task
        assert replies == [
            (
                "fuel 23",
                "fpressure_l 0.55 bar",
                "ftyre r4",
                "rcamber_r -4.5",
                "fwing 24",
                "symmetric no",
                "repair no",
                "tyres 99",
            )
        ]
        assert accepted_values(lines, replies[0])["fpressure_l"] == "0.55 bar"
        assert "private" not in caplog.text
        assert len(await _messages(game)) == len(lines)


async def test_missing_echo_is_not_an_acknowledgement_or_a_reason_to_retry(monkeypatch):
    monkeypatch.setattr(insim, "_PIT_REPLY_S", 0.2)
    replies = []
    async with _game() as game:
        task = asyncio.create_task(
            insim.InSimClient.send_pit_plan(
                _LINES, port=game.port, **_TARGET, on_reply=replies.append
            )
        )
        conn = await game.connection(0)
        await until(lambda: any(p[1] == ISP["ISP_MST"] for p in conn.received))
        await conn.send(_mso(b"tyres never"), _mso(b"ftyre unknown"))
        assert await task
        assert replies == [("", "tyres never", "")]
        assert len(await _messages(game)) == len(_LINES)


async def test_temporary_sender_does_not_reconnect_or_send_a_previous_plan():
    from lfs_telemetry.app.observer_pit_client import send_plan

    async with _game(final=lambda _: []) as game:
        pending = asyncio.create_task(
            asyncio.to_thread(send_plan, _LINES, port=game.port, **_TARGET)
        )
        conn = await game.connection(0)
        await until(lambda: any(t == TINY["TINY_RIP"] for t, _ in conn.tiny_requests()))
        await conn.close()
        assert not await pending
        assert not await _messages(game)
        game.on_tiny[TINY["TINY_RIP"]] = lambda req: [_rip(req)]
        assert await asyncio.to_thread(send_plan, ("/pitins cancel",), port=game.port, **_TARGET)
        await until(lambda: len(game.connections) == 2 and game.connections[1].closed.is_set())
        sent = [p for p in game.connections[1].received if p[1] == ISP["ISP_MST"]]
        assert len(sent) == 1 and sent[0][4:].rstrip(b"\0") == b"/pitins cancel"
        assert (TINY["TINY_SST"], insim._PIT_FENCE) in game.connections[1].tiny_requests()


async def test_application_requires_known_plans_and_a_matching_live_reply(monkeypatch):
    from lfs_telemetry.app.observer_pit_client import send_plan

    monkeypatch.setattr(insim, "_PIT_VERIFY_S", 0.3)
    async with _game(final=lambda _: [_rip(255)]) as game:
        assert not await asyncio.to_thread(
            send_plan, (*_LINES, "/pitins unknown 10"), port=game.port, **_TARGET
        )
        assert not game.connections
        assert not await asyncio.to_thread(send_plan, _LINES, port=game.port, **_TARGET)
        assert not await _messages(game)
