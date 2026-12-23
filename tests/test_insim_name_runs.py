"""LFS colours are optional formatting, never part of a driver's identity."""

import json

import pytest

from lfs_telemetry.telemetry.live_publisher import build_snapshot
from lfs_telemetry.telemetry.observer_events import EventWatch
from lfs_telemetry.telemetry.observer_feed import observer_state
from lfs_telemetry.telemetry.protocol.insim import RaceContext
from lfs_telemetry.telemetry.protocol.packets import (
    PTYPE_AI,
    PTYPE_REMOTE,
    InSimTakeOverCar,
    decode_lfs_text,
)
from tests._capture_sim import feed
from tests._fake_insim import is_lap, is_mci, is_npl, is_pll, is_sta
from tests._wire import ISP, insim_packet


def _ncn(ucid, name):
    return insim_packet(
        ("byte", "Size", 56 // 4),
        ("byte", "Type", ISP["ISP_NCN"]),
        ("byte", "ReqI", 1),
        ("byte", "UCID", ucid),
        ("char[24]", "UName", b"account"),
        ("char[24]", "PName", name),
        ("byte[4]", "Admin Total Flags Sp3", (0, 2, 4, 0)),
    )


def _cpr(ucid, name):
    return insim_packet(
        ("byte", "Size", 36 // 4),
        ("byte", "Type", ISP["ISP_CPR"]),
        ("byte", "ReqI", 0),
        ("byte", "UCID", ucid),
        ("char[24]", "PName", name),
        ("char[8]", "Plate", b"^2PLATE"),
    )


def _check(ctx, plid, name, runs):
    snap = build_snapshot(ctx, armed=False, samples_count=0)
    assert json.loads(json.dumps(snap)) == snap
    for rows in (
        snap["standings"],
        observer_state(snap)["rows"],
        observer_state(snap, public_only=True)["rows"],
    ):
        row = next(r for r in rows if r["plid"] == plid)
        assert row["name"] == name
        if runs:
            assert row["name_runs"] == runs
            assert "".join(text for _, text in runs) == row["name"]
        else:
            assert "name_runs" not in row


@pytest.mark.parametrize(
    ("raw", "name", "runs"),
    [
        (b"^0A^1B^2C^3D^4E^5F^6G^7H", "ABCDEFGH", [[i, chr(65 + i)] for i in range(8)]),
        (b"[A] ^1Red ^7Baron^8", "[A] Red Baron", [[8, "[A] "], [1, "Red "], [7, "Baron"]]),
        (b"^1^2Jo^2s\xe9^9 ^^1", "José ^1", [[2, "José"], [8, " ^1"]]),
        (b"^1^C\xc8^9\xc8^2^L\xe9", "ИИé", [[1, "И"], [8, "И"], [2, "é"]]),
        (b"^3^C\xc8^8\xc8^4^C\xc8^:\xc8", "ИÈИÈ", [[3, "И"], [8, "È"], [4, "И"], [8, "È"]]),
        (b"^6^J\x83\x5e1^L^v^lA^r", "タ1|<A>", [[6, "タ1|<A>"]]),
        (b" ^1 ^5 A ^8B ^7 ", "A B", [[5, "A "], [8, "B"]]),
        (b"^8plain^9^1", "plain", None),
        (b"^^2plain\0^2other", "^2plain", None),
        (b"^C\xc8^9\xc8", "ИИ", None),
        (b"^1   ^8Plain ", "Plain", None),
        (b"  ^3", "PLID 1", None),
    ],
)
def test_escaped_text_and_colours_survive_the_standings_and_observer(raw, name, runs):
    ctx = RaceContext(connected=True)
    feed(ctx, is_npl(1, pname=raw), is_mci(1))
    assert ctx.players[1].player_name == decode_lfs_text(raw)
    _check(ctx, 1, name, runs)


def test_renames_and_driver_swaps_replace_the_colours_without_changing_an_ai_name():
    ctx = RaceContext(connected=True)
    feed(
        ctx,
        _ncn(3, b"^4Alex"),
        _ncn(4, b"^7Terry"),
        is_npl(1, ucid=3, pname=b"^4Alex"),
        is_npl(2, ucid=3, pname=b"^0AI", ptype=PTYPE_AI),
        is_mci(1, 2),
        _cpr(3, b"^3Alex"),
    )
    _check(ctx, 1, "Alex", [[3, "Alex"]])
    _check(ctx, 2, "AI", [[0, "AI"]])
    ctx.update(InSimTakeOverCar(1, 3, 4))
    _check(ctx, 1, "Terry", [[7, "Terry"]])
    feed(ctx, _cpr(4, b"Terry"))
    _check(ctx, 1, "Terry", None)
    ctx.update(InSimTakeOverCar(1, 4, 3))
    _check(ctx, 1, "Alex", [[3, "Alex"]])
    ctx.update(InSimTakeOverCar(1, 3, 5))
    assert not ctx.players[1].name_runs
    feed(ctx, is_npl(1, ucid=5, pname=b"Sky"))
    _check(ctx, 1, "Sky", None)


def test_a_changed_plain_name_cannot_inherit_another_drivers_formatting():
    ctx = RaceContext(connected=True)
    feed(ctx, is_npl(1, pname=b"^1Alex"), is_mci(1))
    ctx.players[1].player_name = "Sky"
    _check(ctx, 1, "Sky", None)


def test_malformed_multibyte_names_keep_the_original_plain_text():
    # This CP936 pair is invalid. The second byte starts another character
    # when the plain decoder removes the colour code before decoding bytes.
    raw = b"^S\xf9\xf1^2\x8b"
    ctx = RaceContext(connected=True)
    feed(ctx, is_npl(1, pname=raw), is_mci(1))
    expected = b"\xf9\xf1\x8b".decode("cp936", "replace")
    assert decode_lfs_text(raw) == ctx.players[1].player_name == expected
    _check(ctx, 1, expected, None)


@pytest.mark.parametrize(
    "runs",
    [
        None,
        "Alex",
        [],
        [None],
        [[9, "Alex"]],
        [[True, "Alex"]],
        [[1, 7]],
        [[3, "Other"]],
        [[8, "Alex"]],
    ],
)
def test_malformed_or_stale_snapshot_colours_leave_the_plain_text_intact(runs):
    snap = {"standings": [{"name": "Alex", "name_runs": runs}]}
    row = observer_state(snap)["rows"][0]
    assert row["name"] == "Alex" and "name_runs" not in row


def test_local_driver_and_both_neighbours_keep_their_own_symbols_and_colours():
    ctx = RaceContext(connected=True)
    feed(
        ctx,
        is_sta(view_plid=2),
        is_npl(1, ucid=1, ptype=PTYPE_REMOTE, pname=b"^1^vA\x99", num_p=3),
        is_npl(2, ucid=2, pname=b"^4^vA^7\x99", num_p=3),
        is_npl(3, ucid=3, ptype=PTYPE_REMOTE, pname=b"^2^vA\x99", num_p=3),
        is_mci(1, 2, 3),
        is_lap(2, ltime=60_000),
        is_lap(3, ltime=60_000),
        is_mci(1, 2, 3, lap=2),
    )
    snap = json.loads(json.dumps(build_snapshot(ctx, armed=True, samples_count=1)))
    assert snap["view_local_driver"]
    own = next(row for row in snap["standings"] if row["view"])
    assert own["name"] == "|A™" and own["name_runs"] == [[4, "|A"], [7, "™"]]
    state = observer_state(snap)
    assert state["rows"][state["me"]["row"]]["name_runs"] == own["name_runs"]
    assert state["me"]["ahead"]["name_runs"] == [[1, "|A™"]]
    assert state["me"]["behind"]["name_runs"] == [[2, "|A™"]]
    for mode in (state, observer_state(snap, public_only=True)):
        assert mode["fastest"] == {"name": "|A™", "ms": 60_000, "name_runs": own["name_runs"]}
    feed(ctx, _cpr(2, b"^5^hA^v^6^^3"))
    _check(ctx, 2, "#A|^3", [[5, "#A|"], [6, "^3"]])


@pytest.mark.parametrize("public_only", [True, False])
def test_history_keeps_original_colours_after_rename_departure_and_slot_reuse(public_only):
    watch = EventWatch()
    ctx = RaceContext(connected=True)

    def frame():
        return observer_state(
            build_snapshot(ctx, armed=not public_only, samples_count=0), public_only=public_only
        )

    feed(
        ctx,
        is_sta(view_plid=1),
        is_npl(1, ucid=1, pname=b"^1Sky^6\x99"),
        is_npl(2, ucid=2, ptype=PTYPE_REMOTE),
        is_mci(1, 2),
    )
    assert watch.update(frame(), 0) == []
    feed(ctx, is_lap(1), is_mci(1, 2, lap=2))
    state = frame()
    events = watch.update(state, 1)
    assert events[0]["kind"] == "fastest"
    state["rows"][0]["name_runs"][0][0] = 3
    feed(ctx, _cpr(1, b"^2Sky\x99"))
    assert watch.update(frame(), 2) is events
    feed(ctx, _cpr(1, b"^5Other"), is_pll(1))
    assert watch.update(frame(), 3) is events
    feed(ctx, is_npl(1, ucid=3, pname=b"^4Sky\x99"), is_mci(1, 2, lap=2))
    assert watch.update(frame(), 4) is events
    assert events[0]["name"] == "Sky™"
    assert events[0]["name_runs"] == [[1, "Sky"], [6, "™"]]
