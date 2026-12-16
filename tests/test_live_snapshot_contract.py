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
    race = {row["plid"]: row for row in GOLDEN["race"]["standings"]}
    assert race[1]["laps_down"] == 1 and race[1]["in_pit"] is True
    assert race[2]["gap_to_leader_s"] is not None and race[2]["pit_stops"] == 1
    assert race[4]["gap_to_leader_m"] is None  # its node is not in the table
    qualifying = {row["plid"]: row for row in GOLDEN["qualifying"]["standings"]}
    assert qualifying[2]["gap_to_leader_ms"] == 200
    assert len(GOLDEN["race"]["tyres"]) == 2  # the row that cannot be read is left out


def test_a_colour_code_like_text_in_a_name_is_kept():
    """Names arrive decoded; what looks like a colour code is part of the name."""
    ctx = context(1)
    ctx.players[2].player_name = "Bo ^1 Racing"

    snap = build_snapshot(ctx, armed=True, samples_count=1)

    assert {row["plid"]: row["name"] for row in snap["standings"]}[2] == "Bo ^1 Racing"
