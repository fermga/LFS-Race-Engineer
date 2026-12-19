"""The corners of a track: where they are and how they are numbered.

Tracks with a table are stadiums and circles written as PTH bytes and run
through the real profile code; tracks without one are laps laid on a path
drawn from a list of straights and bends. The real Blackwood is asked
through the table the package ships.
"""

from __future__ import annotations

import itertools
import math
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from lfs_telemetry.telemetry import LapTelemetry, corners
from lfs_telemetry.telemetry.car_calibration import CarSpec
from lfs_telemetry.telemetry.corners import Corner, corner_at, corners_of
from lfs_telemetry.telemetry.track.loader import (
    cached_track_geometry,
    candidate_racing_lines_dirs,
    load_track_geometry,
)
from tests.track_builders import stadium_xyz
from tests.track_scenes import SyntheticTrack, make_lap, make_track, make_track_from

REPO = Path(__file__).resolve().parents[2]

STRAIGHT = 400.0
RADIUS = 50.0
STEP = 5.0
ARC = math.pi * RADIUS
STADIUM_LAP = 2.0 * STRAIGHT + 2.0 * ARC


@pytest.fixture
def known(monkeypatch: pytest.MonkeyPatch):
    """Make the tracks given to it the ones the application has a table for."""
    tables: dict[str, Path] = {}

    def geometry_of(name: str):
        path = tables.get(name)
        return load_track_geometry(name, path=path) if path is not None else None

    monkeypatch.setattr(corners, "cached_track_geometry", geometry_of)

    def add(track: SyntheticTrack) -> SyntheticTrack:
        tables[track.name] = track.table_path
        return track

    return add


@pytest.fixture
def stadium(tmp_path: Path, known) -> SyntheticTrack:
    """Two 400 m straights joined by two left-hand hairpins of 50 m; the line 100 m in."""
    return known(
        make_track_from(
            tmp_path, "ST1", stadium_xyz(STRAIGHT, RADIUS, STEP), finish_node=round(100.0 / STEP)
        )
    )


# ---------------------------------------------------------------------------
# A track the application knows
# ---------------------------------------------------------------------------


def test_stadium_has_two_corners_numbered_from_the_finish_line(stadium):
    found = corners_of(make_lap(stadium))
    assert [(c.number, c.kind) for c in found] == [(1, "left"), (2, "left")]
    first, second = found
    # The first hairpin begins 300 m after the line, the second one a
    # straight and a hairpin later.
    assert first.start_m == pytest.approx(300.0, abs=2.0 * STEP)
    assert first.end_m == pytest.approx(300.0 + ARC, abs=2.0 * STEP)
    assert second.start_m == pytest.approx(300.0 + ARC + STRAIGHT, abs=2.0 * STEP)
    for corner in found:
        assert corner.start_m < corner.apex_m < corner.end_m
        # A hairpin of constant radius is tightest all along: its apex is its middle.
        assert corner.apex_m == pytest.approx(0.5 * (corner.start_m + corner.end_m), abs=STEP)
        assert corner.radius_m == pytest.approx(RADIUS, rel=0.05)
    assert stadium.lap_length_m == pytest.approx(STADIUM_LAP, rel=0.01)


def test_the_same_track_has_the_same_corners_whatever_lap_is_asked(stadium):
    whole = corners_of(make_lap(stadium, "whole.csv"))
    from_the_grid = make_lap(stadium, "grid.csv", start_m=-60.0, length_m=STADIUM_LAP + 60.0)
    cut_short = make_lap(stadium, "short.csv", start_m=350.0, length_m=120.0)
    slow = make_lap(stadium, "slow.csv", speed_ms=17.0, hz=50.0)
    for lap in (from_the_grid, cut_short, slow):
        assert corners_of(lap) == whole


def test_a_corner_across_the_finish_line_is_the_last_one(tmp_path, known):
    """The line in the middle of the second hairpin: that hairpin ends the lap."""
    xyz = stadium_xyz(STRAIGHT, RADIUS, STEP)
    nodes_before = round((2.0 * STRAIGHT + 1.5 * ARC) / STEP)
    track = known(make_track_from(tmp_path, "ST2", xyz, finish_node=nodes_before))
    length = track.lap_length_m
    found = corners_of(make_lap(track))
    assert [c.number for c in found] == [1, 2]
    first, last = found
    # Number 1 is the first corner that *begins* after the line.
    assert first.start_m == pytest.approx(0.5 * ARC + STRAIGHT, abs=2.0 * STEP)
    assert 0.0 < last.start_m < length < last.end_m
    assert last.end_m - last.start_m == pytest.approx(ARC, abs=2.0 * STEP)
    assert corner_at(found, length - 1.0) is last
    # The few metres after the line are the start of this lap, not the end of it.
    assert corner_at(found, 1.0) is None


def test_a_circle_is_one_corner_all_the_way_round(tmp_path, known):
    track = known(make_track(tmp_path, "CI1", radius=100.0, n_nodes=120, finish_node=30))
    (only,) = corners_of(make_lap(track))
    assert (only.number, only.kind) == (1, "left")
    assert (only.start_m, only.end_m) == (0.0, pytest.approx(track.lap_length_m))
    assert only.radius_m == pytest.approx(100.0, rel=0.02)


def test_corner_at_tells_the_corner_from_its_start_to_its_end():
    found = [
        Corner(1, "left", 100.0, 150.0, 200.0, 40.0),
        Corner(2, "right", 210.0, 230.0, 260.0, 60.0),
    ]
    assert corner_at(found, 100.0) is found[0]
    assert corner_at(found, 200.0) is found[0]
    assert corner_at(found, 205.0) is None
    assert corner_at(found, 259.9) is found[1]
    assert corner_at(found, 99.9) is None and corner_at(found, 500.0) is None
    assert corner_at([], 10.0) is None


# ---------------------------------------------------------------------------
# The real Blackwood, from the table the package ships
# ---------------------------------------------------------------------------


def test_blackwood_has_its_seven_corners_and_the_two_kinks_are_not_corners():
    lap = LapTelemetry.from_csv(REPO / "assets" / "synthetic_BL1_FBM_lap01.csv")
    assert lap.track == "BL1"
    found = corners_of(lap)
    assert [c.kind for c in found] == ["right", "left", "right", "right", "left", "right", "left"]
    assert [c.number for c in found] == [1, 2, 3, 4, 5, 6, 7]
    apexes = [c.apex_m for c in found]
    assert apexes == pytest.approx([519.0, 687.0, 1978.0, 2250.0, 2326.0, 2751.0, 3010.0], abs=3.0)
    assert [round(c.radius_m) for c in found] == [29, 66, 60, 54, 80, 53, 58]
    # The right after corner 2 and the one onto the pit straight are taken flat.
    assert corner_at(found, 767.0) is None
    assert corner_at(found, 3125.0) is None
    # The other sample lap of the same track: the same answer.
    assert corners_of(LapTelemetry.from_csv(REPO / "assets" / "synthetic_BL1_FBM_lap02.csv")) == (
        found
    )


def _bundled_tracks() -> list[str]:
    names: set[str] = set()
    for folder in candidate_racing_lines_dirs():
        if folder.is_dir():
            names |= {path.name.removesuffix("_racing.csv") for path in folder.glob("*_racing.csv")}
    return sorted(names)


def test_every_corner_of_every_bundled_track_lies_where_the_track_says_it_bends():
    """A corner's apex is in a segment of its own kind (``segment_kind``)."""
    tracks = _bundled_tracks()
    assert "BL1" in tracks and len(tracks) > 50
    with_corners = 0
    for name in tracks:
        geometry = cached_track_geometry(name)
        assert geometry is not None, name
        lap = LapTelemetry(
            raw=pd.DataFrame({"time_ms": [0.0, 10.0], "ctx_track": [name, name]}), car=CarSpec()
        )
        found = corners_of(lap)
        with_corners += bool(found)
        length = geometry.lap_length_m
        assert [c.number for c in found] == list(range(1, len(found) + 1)), name
        assert all(a.start_m < b.start_m for a, b in itertools.pairwise(found)), name
        for corner in found:
            assert 0.0 <= corner.start_m < length, name
            assert corner.start_m <= corner.apex_m <= corner.end_m, name
            assert 3.0 < corner.radius_m <= corners.STRAIGHT_RADIUS_M, name
            node = int(np.argmin(np.abs(geometry.s_m - corner.apex_m % length)))
            assert geometry.segment_kind[node] == corner.kind, (name, corner)
    # The car parks and drag strips have no bends; every circuit has corners.
    assert with_corners >= len(tracks) - 10


# ---------------------------------------------------------------------------
# A track without a table: the path of the lap itself
# ---------------------------------------------------------------------------


def _lap_along(pieces: list[tuple[float, float]], *, speed_ms: float = 30.0) -> LapTelemetry:
    """A lap on an unknown track: ``(length_m, turn_deg)`` pieces, left positive."""
    step = speed_ms / 100.0  # 100 samples a second
    heading = [0.0]
    for length, turn_deg in pieces:
        n = max(round(length / step), 1)
        heading.extend(heading[-1] + math.radians(turn_deg) * (np.arange(n) + 1) / n)
    angle = np.asarray(heading)
    x = np.concatenate(([0.0], np.cumsum(step * np.cos(angle[:-1]))))
    y = np.concatenate(([0.0], np.cumsum(step * np.sin(angle[:-1]))))
    distance = 5.0 + step * np.arange(angle.size)  # the file begins 5 m after the line
    frame = pd.DataFrame(
        {
            "time_ms": 1000.0 * distance / speed_ms,
            "pos_x": x,
            "pos_y": y,
            "indexed_distance_m": distance,
            "current_lap_dist_m": distance,
        }
    )
    return LapTelemetry(raw=frame, car=CarSpec(), source_path=Path("unknown_track.csv"))


def _arc(radius_m: float, turn_deg: float) -> tuple[float, float]:
    return (abs(math.radians(turn_deg)) * radius_m, turn_deg)


def test_unknown_track_gets_its_corners_from_the_path_of_the_lap():
    lap = _lap_along(
        [(300.0, 0.0), _arc(50.0, -90.0), (300.0, 0.0), _arc(80.0, 120.0), (200.0, 0.0)]
    )
    assert lap.track is None
    found = corners_of(lap)
    assert [(c.number, c.kind) for c in found] == [(1, "right"), (2, "left")]
    first, second = found
    first_arc = math.radians(90.0) * 50.0
    assert first.start_m == pytest.approx(305.0, abs=20.0)
    assert first.apex_m == pytest.approx(305.0 + 0.5 * first_arc, abs=10.0)
    assert first.radius_m == pytest.approx(50.0, rel=0.15)
    assert second.radius_m == pytest.approx(80.0, rel=0.10)
    assert second.start_m == pytest.approx(605.0 + first_arc, abs=20.0)


def test_a_kink_is_not_a_corner():
    lap = _lap_along(
        [
            (300.0, 0.0),
            _arc(100.0, 10.0),  # a flick: tight enough, but it hardly turns the car
            (300.0, 0.0),
            _arc(200.0, -24.0),  # a wide bend that turns it a little more
            (300.0, 0.0),
            _arc(60.0, 70.0),  # a corner
            (300.0, 0.0),
            _arc(200.0, 45.0),  # a wide bend that goes on: a fast corner
            (200.0, 0.0),
        ]
    )
    found = corners_of(lap)
    assert [(c.kind, round(c.radius_m, -1)) for c in found] == [("left", 60.0), ("left", 200.0)]
    assert [c.number for c in found] == [1, 2]


def test_the_two_halves_of_a_chicane_are_two_corners():
    lap = _lap_along([(300.0, 0.0), _arc(40.0, 60.0), _arc(40.0, -60.0), (300.0, 0.0)])
    found = corners_of(lap)
    assert [(c.number, c.kind) for c in found] == [(1, "left"), (2, "right")]
    assert found[0].end_m <= found[1].start_m
    assert found[1].start_m - found[0].end_m < 20.0


def test_bends_the_same_way_are_one_corner_unless_the_road_straightens_between_them():
    eased = _lap_along(
        [(300.0, 0.0), _arc(60.0, 60.0), _arc(320.0, 8.0), _arc(60.0, 60.0), (300.0, 0.0)]
    )
    (one,) = corners_of(eased)
    assert one.kind == "left"
    assert one.end_m - one.start_m == pytest.approx(
        2.0 * math.radians(60.0) * 60.0 + 45.0, abs=25.0
    )

    apart = _lap_along(
        [(300.0, 0.0), _arc(60.0, 60.0), (80.0, 0.0), _arc(60.0, 60.0), (300.0, 0.0)]
    )
    assert [(c.number, c.kind) for c in corners_of(apart)] == [(1, "left"), (2, "left")]


def test_what_a_file_holds_before_the_line_is_not_a_corner_of_this_lap():
    """A lap from the grid: the bend on the way to the line belongs to the lap before."""
    lap = _lap_along(
        [(100.0, 0.0), _arc(50.0, 90.0), (300.0, 0.0), _arc(50.0, -90.0), (200.0, 0.0)]
    )
    lap.raw["indexed_distance_m"] -= 300.0  # the line is in the middle of the first straight
    lap.raw["current_lap_dist_m"] -= 300.0
    found = corners_of(lap)
    assert [(c.number, c.kind) for c in found] == [(1, "right")]
    assert found[0].start_m > 0.0


def test_a_lap_without_position_or_path_has_no_corners():
    lap = _lap_along([(300.0, 0.0), _arc(50.0, 90.0), (300.0, 0.0)])
    no_position = LapTelemetry(
        raw=lap.raw.drop(columns=["indexed_distance_m", "current_lap_dist_m"]), car=CarSpec()
    )
    assert corners_of(no_position) == []
    no_path = LapTelemetry(raw=lap.raw.drop(columns=["pos_x", "pos_y"]), car=CarSpec())
    assert corners_of(no_path) == []
    assert corners_of(LapTelemetry(raw=pd.DataFrame(), car=CarSpec())) == []
