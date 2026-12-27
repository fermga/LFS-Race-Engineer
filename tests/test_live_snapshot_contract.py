"""The live snapshot keeps its exact content (MEJ-04).

``tests/_snapshot_golden.json`` preserves the original fields and rounding
from before the publisher was split into parts. Standings also include
the track nodes, nose headings and InSim speeds from :mod:`tests._snapshot_cases`.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from lfs_telemetry.telemetry.live_publisher import build_snapshot
from tests._snapshot_cases import SAMPLE_FIELDS, context

GOLDEN = json.loads(Path(__file__).with_name("_snapshot_golden.json").read_text(encoding="utf-8"))


def _snapshot(case: str) -> dict:
    if case == "race":
        return build_snapshot(context(1), **SAMPLE_FIELDS)
    if case == "qualifying":
        return build_snapshot(context(2), **SAMPLE_FIELDS)
    if case == "practice_no_table":
        return build_snapshot(context(0), armed=False, samples_count=0)
    return build_snapshot(None, **SAMPLE_FIELDS)


@pytest.mark.parametrize("case", sorted(GOLDEN))
def test_the_snapshot_is_what_it_was(case):
    snap = json.loads(json.dumps(_snapshot(case)))

    # These historical contexts never received an explicit InSim camera target.
    assert snap.pop("view_local_driver") is False
    assert snap.pop("view_car_id") is None
    assert snap.pop("view_last_stop") is None
    # Participation IDs are unique to a live session, not fixture constants.
    ids = [row.pop("entry_id") for row in snap["standings"]]
    assert all(type(value) is int and value > 0 for value in ids)
    assert len(set(ids)) == len(ids)
    # These samples predate clutch, steering and the exact place of the car.
    assert snap.pop("view_clutch") is None
    assert snap.pop("view_steer_deg") is None
    assert snap.pop("view_pose") is None
    # And the trend of the tyres, which takes whole laps that LFS has numbered.
    assert snap.pop("tyre_trend") is None
    assert sorted(snap) == sorted(GOLDEN[case])
    for key, expected in GOLDEN[case].items():
        assert snap[key] == expected, key


def test_the_cases_cover_gaps_laps_down_and_pits():
    race = {row["name"]: row for row in GOLDEN["race"]["standings"]}
    assert race["Ann"]["laps_down"] == 1 and race["Ann"]["in_pit"] is True
    assert race["Bo"]["gap_to_leader_s"] is not None and race["Bo"]["pit_stops"] == 1
    # Its node is not in the table: no gap, rather than a made-up one.
    assert race["PLID 4"]["gap_to_leader_s"] is None and race["PLID 4"]["laps_down"] == 0
    qualifying = {row["name"]: row for row in GOLDEN["qualifying"]["standings"]}
    assert qualifying["Bo"]["gap_to_leader_ms"] == 200
    assert len(GOLDEN["race"]["tyres"]) == 2  # the row that cannot be read is left out


def test_the_cases_cover_the_sectors_and_the_pedals():
    for case in ("race", "qualifying", "practice_no_table"):
        assert GOLDEN[case]["num_sectors"] == 3
        rows = {row["name"]: row for row in GOLDEN[case]["standings"]}
        # The best first sector of them all, that car's best second one, a third like any other.
        assert (rows["Cy"]["sectors_ms"], rows["Cy"]["sector_marks"]) == (
            [19_800, 20_200, 20_100],
            [2, 1, 0],
        )
        assert rows["Bo"]["sector_marks"] == [0, 2, 0]
        # Its last lap lacks a split; the car without a lap has none either.
        for name in ("Ann", "PLID 4"):
            assert rows[name]["sectors_ms"] is None and rows[name]["sector_marks"] is None
    assert GOLDEN["no_context"]["num_sectors"] is None
    assert (GOLDEN["race"]["view_throttle"], GOLDEN["race"]["view_brake"]) == (0.835, 0.0)
    assert GOLDEN["practice_no_table"]["view_throttle"] is None  # no sample, no pedals


def test_map_ai_status_comes_from_player_type_not_name():
    from lfs_telemetry.telemetry.protocol.packets import PTYPE_AI, PTYPE_REMOTE

    ctx = context(1)
    ctx.players[1].player_name = "Pat"
    ctx.players[1].player_type = PTYPE_AI | PTYPE_REMOTE
    ctx.players[2].player_name = "AI 2"
    ctx.players[2].player_type = PTYPE_REMOTE
    rows = build_snapshot(ctx, armed=True, samples_count=1)["standings"]
    assert {row["plid"]: row["is_ai"] for row in rows} == {1: True, 2: False, 3: False, 4: None}


def test_a_colour_code_like_text_in_a_name_is_kept():
    """Names arrive decoded; what looks like a colour code is part of the name."""
    ctx = context(1)
    ctx.players[2].player_name = "Bo ^1 Racing"

    snap = build_snapshot(ctx, armed=True, samples_count=1)

    assert "Bo ^1 Racing" in [row["name"] for row in snap["standings"]]
