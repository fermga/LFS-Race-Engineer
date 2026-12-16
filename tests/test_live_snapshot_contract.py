"""The live snapshot keeps its exact content (MEJ-04).

``tests/_snapshot_golden.json`` holds what ``build_snapshot`` returned for
the situations of :mod:`tests._snapshot_cases` before the function was
split into parts. Any difference, in a key or in a rounding, shows here.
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


def test_a_colour_code_like_text_in_a_name_is_kept():
    """Names arrive decoded; what looks like a colour code is part of the name."""
    ctx = context(1)
    ctx.players[2].player_name = "Bo ^1 Racing"

    snap = build_snapshot(ctx, armed=True, samples_count=1)

    assert "Bo ^1 Racing" in [row["name"] for row in snap["standings"]]
