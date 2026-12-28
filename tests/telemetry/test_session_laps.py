"""The laps of a session reduced for the engineer's page (``telemetry.session_laps``)."""

from __future__ import annotations

import itertools
import json
import math
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from lfs_telemetry.telemetry import LapTelemetry
from lfs_telemetry.telemetry.car_laps import CarLap
from lfs_telemetry.telemetry.comparison import LapComparison
from lfs_telemetry.telemetry.corner_report import (
    corner_figures,
    slowing_points,
    zone_times,
    zones,
)
from lfs_telemetry.telemetry.corners import corners_of
from lfs_telemetry.telemetry.session_laps import (
    MAX_POINTS,
    SAME_LENGTH_M,
    STEP_M,
    SessionLaps,
    _listed,
    digest_lap,
    lap_grid,
    official_sectors_ms,
    rival_document,
    stint_figures,
)
from lfs_telemetry.telemetry.stint import StintTelemetry
from tests.lap_builders import (
    LENGTH,
    as_lap,
    drive,
    flying_lap,
    row_at,
    wavy_speed,
    write_capture,
)

#: The two laps of Blackwood that the repository carries.
SAMPLES = Path(__file__).resolve().parents[2] / "assets"


def _sample(number: int) -> LapTelemetry:
    return LapTelemetry.from_csv(SAMPLES / f"synthetic_BL1_FBM_lap{number:02d}.csv")


@dataclass(frozen=True)
class Corner:
    number: int
    start_m: float
    apex_m: float
    end_m: float


CORNERS = (Corner(1, 200.0, 250.0, 300.0), Corner(2, 600.0, 640.0, 700.0))


def _reported(frame: pd.DataFrame, splits_m: tuple[float, ...] = ()) -> pd.DataFrame:
    """``frame`` with what LFS reports as the lap goes: each split, and the lap at the line."""
    lap = as_lap(frame)
    columns: dict[str, np.ndarray] = {}
    for number, at_m in enumerate(splits_m, start=1):
        seen = np.zeros(len(frame))
        seen[row_at(frame, at_m) :] = round(float(lap.progress.time_at(at_m)) * 1000.0)
        columns[f"ctx_view_last_split{number}_ms"] = seen
    timed = np.zeros(len(frame))
    timed[row_at(frame, LENGTH) :] = round(float(lap.facts.lap_time_s) * 1000.0)
    return frame.assign(ctx_view_last_lap_ms=timed, **columns)


def _lap(
    number: int = 1,
    *,
    scale: float = 1.0,
    splits_m: tuple[float, ...] = (300.0, 700.0),
    **columns: object,
) -> LapTelemetry:
    """A flying lap of the made-up track, ``scale`` times as fast, timed by LFS.

    A column is an array as long as the lap, or what makes one from its number of rows.
    """
    frame = flying_lap(speed=lambda at: wavy_speed(at, scale=scale), t0_ms=5_000 + 100_000 * number)
    made = {
        name: value(len(frame)) if callable(value) else value for name, value in columns.items()
    }
    return as_lap(_reported(frame.assign(**made), splits_m), name=f"s_lap{number:02d}.csv")


# ---------------------------------------------------------------------------
# The grid
# ---------------------------------------------------------------------------


def test_the_grid_goes_from_the_line_to_the_line_in_steps_of_two_metres():
    grid = lap_grid(1000.0)
    assert grid[0] == 0.0 and grid[-1] == 1000.0
    assert np.allclose(np.diff(grid), STEP_M)


def test_a_lap_that_does_not_divide_by_the_step_still_ends_at_the_line():
    grid = lap_grid(3296.53)
    assert grid[0] == 0.0 and grid[-1] == pytest.approx(3296.53)
    assert np.diff(grid).max() <= STEP_M


def test_a_very_long_lap_takes_longer_steps_and_never_more_points():
    grid = lap_grid(8800.0)
    assert grid.size == MAX_POINTS and grid[-1] == 8800.0
    assert np.diff(grid).min() > STEP_M


# ---------------------------------------------------------------------------
# Sectors
# ---------------------------------------------------------------------------


def test_the_sectors_are_what_lies_between_the_splits_and_add_up_to_the_lap():
    lap = _lap()
    sectors = official_sectors_ms(lap)
    assert sectors is not None and len(sectors) == 3
    assert sum(sectors) == round(lap.facts.lap_time_s * 1000.0)
    assert sectors[0] == round(float(lap.progress.time_at(300.0)) * 1000.0)


def test_a_track_with_one_split_has_two_sectors():
    sectors = official_sectors_ms(_lap(splits_m=(500.0,)))
    assert sectors is not None and len(sectors) == 2


def test_no_sectors_without_splits_or_without_the_lap_time_of_lfs():
    assert official_sectors_ms(_lap(splits_m=())) is None
    untimed = as_lap(flying_lap().assign(ctx_view_last_split1_ms=20_000.0), name="s_lap01.csv")
    assert untimed.facts.lap_time_source != "official"
    assert official_sectors_ms(untimed) is None


def test_splits_that_do_not_grow_up_to_the_lap_time_are_not_of_this_lap():
    """A split left from the lap before is later than the next one, or than the lap."""
    late = _lap(ctx_view_last_split1_ms=10_000_000.0, splits_m=())
    assert late.facts.lap_time_source == "official"
    assert official_sectors_ms(late) is None
    lap = _lap()
    swapped = lap.raw.rename(
        columns={
            "ctx_view_last_split1_ms": "ctx_view_last_split2_ms",
            "ctx_view_last_split2_ms": "ctx_view_last_split1_ms",
        }
    )
    assert official_sectors_ms(as_lap(swapped, name="s_lap01.csv")) is None


# ---------------------------------------------------------------------------
# One lap
# ---------------------------------------------------------------------------


def test_what_is_not_a_whole_timed_lap_is_not_reduced():
    cut_short = as_lap(drive(start_m=-30.0, end_m=600.0), name="s_lap01.csv")
    assert not cut_short.facts.complete
    assert digest_lap(cut_short, ()) is None
    several = as_lap(drive(start_m=-30.0, end_m=3.0 * LENGTH + 30.0))
    assert several.facts.is_session
    assert digest_lap(several, ()) is None
    no_position = as_lap(flying_lap().drop(columns=["indexed_distance_m", "current_lap_dist_m"]))
    assert digest_lap(no_position, ()) is None


def test_a_lap_that_lfs_timed_but_the_file_does_not_hold_whole_is_not_reduced(tmp_path):
    """A lap out of the pits: LFS gives it a time at the line, the file joins after it."""
    meta = '# meta {"kind":"lap","lap_index":1,"complete":false,"lap_time_ms":61234}'
    path = write_capture(tmp_path / "s_lap01.csv", flying_lap(), meta_line=meta)
    lap = LapTelemetry.from_csv(path)
    assert lap.facts.lap_time_s == 61.234 and not lap.facts.complete
    assert digest_lap(lap, ()) is None


def test_the_lap_clock_runs_from_zero_at_the_line_to_the_lap_time():
    lap = _lap()
    digest = digest_lap(lap, ())
    assert digest is not None
    clock = digest.traces["t"]
    assert digest.length_m == pytest.approx(LENGTH, abs=0.5)
    assert len(clock) == lap_grid(digest.length_m).size
    assert clock[0] == 0
    assert clock[-1] == pytest.approx(lap.facts.lap_time_s * 1000.0, abs=1.0)
    assert all(later > earlier for earlier, later in itertools.pairwise(clock))
    assert digest.time_ms == round(lap.facts.lap_time_s * 1000.0) and digest.official


def test_the_channels_are_read_at_the_places_of_the_grid_in_the_units_shown():
    frame = flying_lap()
    rows = len(frame)
    lap = _lap(
        throttle=np.full(rows, 0.5),
        brake=np.full(rows, 0.25),
        input_steer=np.full(rows, math.radians(10.0)),
    )
    digest = digest_lap(lap, ())
    assert digest is not None
    grid = lap_grid(digest.length_m)
    at = int(np.searchsorted(grid, 250.0))
    assert digest.traces["speed"][at] == pytest.approx(wavy_speed(grid[at]) * 3.6, abs=0.2)
    assert set(digest.traces["throttle"]) == {50} and set(digest.traces["brake"]) == {25}
    assert set(digest.traces["steer"]) == {10.0}


def test_a_gear_is_never_one_between_two():
    """Second and fourth by turns, every ten metres: the page must never see third."""
    position = as_lap(flying_lap()).axis.position_m
    gear = np.where((position // 10.0) % 2 == 0, 3.0, 5.0)  # OutGauge: 2nd, 4th
    digest = digest_lap(_lap(gear=gear), ())
    assert digest is not None
    assert set(digest.traces["gear"]) == {2, 4}
    grid = lap_grid(digest.length_m)
    assert digest.traces["gear"][int(np.searchsorted(grid, 505.0))] == 2
    assert digest.traces["gear"][int(np.searchsorted(grid, 515.0))] == 4


def test_the_path_is_the_one_driven_and_a_channel_the_capture_lacks_is_left_out():
    frame = flying_lap()
    along = np.arange(len(frame), dtype=float)
    digest = digest_lap(_lap(pos_x=along * 0.5, pos_y=-along), ())
    assert digest is not None
    x, y = digest.traces["x"], digest.traces["y"]
    assert len(x) == len(y) == lap_grid(digest.length_m).size
    assert x[-1] > x[0] and y[-1] < y[0]
    bare = digest_lap(_lap(), ())
    assert bare is not None
    assert not {"x", "y", "throttle", "brake", "steer", "gear"} & set(bare.traces)
    assert {"t", "speed"} <= set(bare.traces)


def test_the_corners_carry_the_figures_of_the_corner_table_of_studio():
    frame = flying_lap()
    pressed = np.zeros(len(frame))
    pressed[row_at(frame, 180.0) : row_at(frame, 240.0)] = 0.8
    floored = np.zeros(len(frame))
    floored[row_at(frame, 280.0) :] = 1.0
    lap = _lap(brake=pressed, throttle=floored)
    digest = digest_lap(lap, CORNERS)
    assert digest is not None and len(digest.corners) == 2
    first = digest.corners[0]
    figures = corner_figures(lap, CORNERS[0])
    assert first is not None and figures is not None
    assert first["n"] == 1
    assert first["min_kmh"] == pytest.approx(figures.min_kmh, abs=0.05)
    assert first["time_ms"] == round(figures.time_s * 1000.0)
    # Metres before the apex and metres after it, as the table reads them.
    assert first["brake_m"] == pytest.approx(250.0 - figures.brake_from_m, abs=0.05)
    assert first["brake_m"] == pytest.approx(70.0, abs=1.0)
    assert first["floored_m"] == pytest.approx(figures.full_throttle_from_m - 250.0, abs=0.05)


def test_the_zones_add_up_to_the_lap_from_line_to_line():
    lap = _lap()
    digest = digest_lap(lap, CORNERS)
    assert digest is not None
    expected = zone_times(lap, zones(CORNERS, digest.length_m))
    assert digest.zones_s == tuple(round(float(seconds), 3) for seconds in expected)
    assert sum(digest.zones_s) == pytest.approx(digest.traces["t"][-1] / 1000.0, abs=0.005)


def test_the_top_speed_of_the_lap_is_the_one_studio_gives_it():
    lap = _lap()
    digest = digest_lap(lap, ())
    assert digest is not None
    assert digest.top_kmh == pytest.approx(lap.summary["top_speed_kmh"])
    assert digest.entry()["top_kmh"] == round(lap.summary["top_speed_kmh"], 1)
    faster = digest_lap(_lap(2, scale=1.1), ())
    assert faster is not None
    assert faster.top_kmh == pytest.approx(1.1 * digest.top_kmh, rel=1e-3)


def test_a_lap_is_plain_json_without_a_nan_in_it():
    rows = len(flying_lap())
    hole = np.full(rows, 0.5)
    hole[100:200] = np.nan
    digest = digest_lap(_lap(throttle=hole, brake=hole), CORNERS)
    assert digest is not None
    text = json.dumps(digest.document(), allow_nan=False)
    document = json.loads(text)
    assert document["points"] == lap_grid(digest.length_m).size
    assert all(len(trace) == document["points"] for trace in document["traces"].values())


def test_a_place_without_a_value_is_null_in_what_goes_to_the_page():
    rows = len(flying_lap())
    unknown = np.full(rows, 4.0)
    unknown[rows // 2 :] = np.nan  # the dashboard stopped reporting the gear
    digest = digest_lap(_lap(gear=unknown), ())
    assert digest is not None
    assert digest.traces["gear"][0] == 3 and digest.traces["gear"][-1] is None
    assert _listed(np.array([1.26, np.nan, np.inf]), 1) == [1.3, None, None]
    assert _listed(np.array([1.6, np.nan]), 0) == [2, None]


# ---------------------------------------------------------------------------
# Two laps: what the page subtracts is what Studio compares
# ---------------------------------------------------------------------------


def test_the_difference_of_two_lap_clocks_is_the_delta_of_the_comparison_of_studio():
    reference, lap = _sample(1), _sample(2)
    corners = corners_of(reference)
    one, other = digest_lap(reference, corners), digest_lap(lap, corners)
    assert one is not None and other is not None
    grid = lap_grid(one.length_m)
    difference = (np.array(other.traces["t"]) - np.array(one.traces["t"])) / 1000.0
    studio = LapComparison.from_laps(reference, lap, n_points=grid.size)
    expected = np.interp(grid, studio.distance_grid_m, studio.delta_time_s)
    # Studio counts from the first place both files hold, a few metres after the line.
    start = int(np.searchsorted(grid, studio.distance_grid_m[0]))
    assert np.abs((difference - difference[start]) - expected)[start:].max() < 0.003
    assert difference[-1] == pytest.approx(studio.total_delta_s, abs=0.003)


def test_the_time_lost_in_each_corner_is_the_one_of_the_table_of_studio():
    reference, lap = _sample(1), _sample(2)
    corners = corners_of(reference)
    assert corners
    one, other = digest_lap(reference, corners), digest_lap(lap, corners)
    assert one is not None and other is not None
    for corner, before, after in zip(corners, one.corners, other.corners, strict=True):
        ours = (after["time_ms"] - before["time_ms"]) / 1000.0
        theirs = corner_figures(lap, corner).time_s - corner_figures(reference, corner).time_s
        assert ours == pytest.approx(theirs, abs=0.001)


# ---------------------------------------------------------------------------
# The stint
# ---------------------------------------------------------------------------


def _stint() -> list[LapTelemetry]:
    """Seven laps: a launch, three flying, one into the pits, the one out, one more."""
    laps = []
    fuel = 0.60
    for number, scale in enumerate((0.9, 1.0, 1.02, 0.99, 0.97, 0.8, 1.01), start=1):
        used = 0.012 if number != 6 else -0.2  # the car is refuelled during the lap out

        def level(rows: int, start: float = fuel, used: float = used) -> np.ndarray:
            return np.linspace(start, start - used, rows)

        def stops(rows: int, number: int = number) -> np.ndarray:
            entered = number == 5  # the lap that ends in the pit lane
            return np.where((np.arange(rows) >= rows - 20) & entered, 1.0, 0.0)

        fuel -= used
        if number == 1:
            frame = drive(
                start_m=-30.0,
                end_m=LENGTH + 30.0,
                travelled="zero",
                speed=lambda at: wavy_speed(at, scale=0.9),
                t0_ms=105_000,
            )
            frame = frame.assign(fuel=level(len(frame)), ctx_pit_stop_count=0.0)
            laps.append(as_lap(_reported(frame), name="s_lap01.csv"))
        else:
            laps.append(
                _lap(number, scale=scale, splits_m=(), fuel=level, ctx_pit_stop_count=stops)
            )
    return laps


def test_the_stint_figures_are_those_of_the_stint_table_of_studio():
    laps = _stint()
    digests = [digest_lap(lap, ()) for lap in laps]
    assert all(digest is not None for digest in digests)
    figures = stint_figures(digests)
    studio = StintTelemetry.from_laps(laps)
    trends = studio.trends
    # Laps 2, 3, 4 and 7: not the launch, the lap into the pits or the one after it.
    assert [digests[place].lap for place in figures["counted"]] == studio.stint_lap_indices
    assert [digests[place].lap for place in figures["counted"]] == [2, 3, 4, 7]
    assert figures["mean_ms"] == round(trends["lap_time_mean_s"] * 1000.0)
    assert figures["best_ms"] == round(trends["lap_time_best_s"] * 1000.0)
    assert figures["spread_ms"] == round(trends["lap_time_stdev_s"] * 1000.0)
    assert figures["trend_ms_per_lap"] == round(trends["pace_dropoff_s_per_lap"] * 1000.0)
    assert figures["fuel_pct_per_lap"] == pytest.approx(trends["fuel_pct_per_lap_mean"], abs=1e-3)
    assert figures["fuel_laps"] == pytest.approx(trends["fuel_laps_remaining"], abs=0.01)


def test_one_lap_has_a_mean_and_no_trend_and_none_has_no_figures():
    one = stint_figures([digest_lap(_lap(2), ())])
    assert one["counted"] == [0] and one["mean_ms"] == one["best_ms"]
    assert one["spread_ms"] == 0 and one["trend_ms_per_lap"] is None
    empty = stint_figures([])
    assert empty["counted"] == [] and empty["mean_ms"] is None and empty["fuel_laps"] is None


def test_the_theoretical_best_adds_up_the_best_sector_of_each_kind():
    """The second lap is the faster one, but loses the middle of the lap to the first."""

    def faster_in_the_middle(at: float) -> float:
        return wavy_speed(at, scale=1.3 if 300.0 <= at % LENGTH < 700.0 else 1.0)

    first = as_lap(
        _reported(flying_lap(speed=faster_in_the_middle, t0_ms=105_000), (300.0, 700.0)),
        name="s_lap01.csv",
    )
    second = _lap(2, scale=1.2)
    digests = [digest_lap(first, ()), digest_lap(second, ())]
    figures = stint_figures(digests)
    assert figures["best_sectors"] == [1, 0, 1]
    assert figures["theoretical_ms"] == (
        digests[1].sectors_ms[0] + digests[0].sectors_ms[1] + digests[1].sectors_ms[2]
    )
    assert figures["theoretical_ms"] < min(digest.time_ms for digest in digests)


def test_a_launch_from_the_grid_sets_no_best_sector():
    frame = drive(
        start_m=-30.0,
        end_m=LENGTH + 30.0,
        travelled="zero",
        speed=lambda at: wavy_speed(at, scale=2.0),
        t0_ms=105_000,
    )
    launch = as_lap(_reported(frame, (300.0, 700.0)), name="s_lap01.csv")
    assert launch.is_race_start
    digests = [digest_lap(launch, ()), digest_lap(_lap(2), ())]
    assert digests[0].sectors_ms is not None and not digests[0].flying
    assert stint_figures(digests)["best_sectors"] == [1, 1, 1]


# ---------------------------------------------------------------------------
# The session
# ---------------------------------------------------------------------------


def test_the_laps_come_out_in_the_order_driven_whatever_the_order_given():
    session = SessionLaps()
    third, first, second = _lap(3), _lap(1), _lap(2)
    ids = [session.add(lap)[0] for lap in (third, first, second)]
    assert ids == [1, 2, 3] and len(session) == 3
    listing = session.listing()
    assert [entry["lap"] for entry in listing["laps"]] == [1, 2, 3]
    assert [entry["id"] for entry in listing["laps"]] == [2, 3, 1]
    assert [entry["stint"] for entry in listing["laps"]] == [1, 1, 1]
    assert listing["stint"]["counted"] == [0, 1, 2]
    json.dumps(listing, allow_nan=False)


def test_a_lap_is_handed_out_once_as_a_document_and_an_id_is_never_given_twice():
    session = SessionLaps()
    assert session.add(as_lap(drive(start_m=-30.0, end_m=600.0), name="s_lap01.csv")) is None
    first, _document = session.add(_lap(2))
    second, document = session.add(_lap(3))
    assert (first, second) == (1, 2)
    assert document["id"] == second and document["lap"] == 3
    assert document["points"] == len(document["traces"]["t"]) > 400
    json.dumps(document, allow_nan=False)


def test_the_session_keeps_the_line_of_each_lap_and_not_its_channels():
    """A race of three hours must not grow in memory by the channels of every lap."""
    session = SessionLaps()
    for number in (1, 2):
        session.add(_sample(number))
    kept = list(session._lines.values())
    assert len(kept) == 2
    assert all(line.traces == {} and line.corners == () and line.zones_s == () for line in kept)
    assert [line.time_ms for line in kept] == [78096, 78752]


def test_a_lap_of_another_car_or_track_does_not_join_the_session():
    session = SessionLaps()
    assert session.add(_lap(1))[0] == 1
    assert (session.track, session.car) == (None, "XFG")
    other_car = as_lap(_reported(flying_lap(car="FBM")), name="s_lap02.csv")
    assert not session.accepts(other_car) and session.add(other_car) is None
    other_track = as_lap(flying_lap(track="BL1"), name="s_lap02.csv")
    assert not session.accepts(other_track) and session.add(other_track) is None
    assert len(session) == 1


def test_the_list_carries_the_corners_of_the_track_and_the_lap_cut_at_them():
    session = SessionLaps()
    documents = [session.add(_sample(number))[1] for number in (1, 2)]
    listing = session.listing()
    assert (listing["track"], listing["car"]) == ("BL1", "FBM")
    corners = listing["corners"]
    assert [corner["n"] for corner in corners] == list(range(1, len(corners) + 1))
    assert all(corner["start_m"] < corner["apex_m"] < corner["end_m"] for corner in corners)
    # Which way each one turns, for the arrow beside its number: this circuit has both.
    assert {corner["kind"] for corner in corners} == {"left", "right"}
    cut = listing["zones"]
    assert cut[0]["start_m"] == 0.0 and cut[-1]["end_m"] == pytest.approx(
        listing["length_m"], abs=0.1
    )
    assert all(a["end_m"] == b["start_m"] for a, b in itertools.pairwise(cut))
    assert [zone["n"] for zone in cut if zone["n"]] == [corner["n"] for corner in corners]
    for document in documents:
        assert len(document["corners"]) == len(corners) and len(document["zones_s"]) == len(cut)
        assert [corner["n"] for corner in document["corners"]] == [c["n"] for c in corners]


def test_every_lap_of_a_session_is_read_at_the_same_places():
    """A track without a table is measured in each file, and no two files agree to the metre."""
    session = SessionLaps()
    _first, one = session.add(_lap(1))
    longer = flying_lap(length_m=LENGTH + 3.0, t0_ms=205_000)
    _second, other = session.add(as_lap(_reported(longer), name="s_lap02.csv"))
    assert one["length_m"] == other["length_m"] == session.listing()["length_m"]
    assert one["points"] == other["points"]
    assert len(other["traces"]["t"]) == one["points"]


def _in_stint(folder: str, number: int, scale: float, written: float) -> LapTelemetry:
    """Lap ``number`` of the stint kept in ``folder``, timed by LFS and written at ``written``."""
    frame = flying_lap(speed=lambda at: wavy_speed(at, scale=scale), t0_ms=5_000 + 100_000 * number)
    lap = as_lap(_reported(frame, (300.0, 700.0)), name=f"{folder}/s_lap{number:02d}.csv")
    lap.meta["created_utc"] = f"2026-12-27T10:{int(written):02d}:00Z"
    return lap


def test_the_laps_of_two_stints_are_told_apart_and_only_the_last_is_summed_up():
    """Qualifying and then the race: the lap numbers start again, the list goes on."""
    session = SessionLaps()
    for number, scale in ((1, 1.10), (2, 1.20)):
        session.add(_in_stint("qualifying", number, scale, written=number))
    for number, scale in ((1, 1.00), (2, 1.02), (3, 1.01)):
        session.add(_in_stint("race", number, scale, written=10 + number))
    listing = session.listing()
    assert [(entry["stint"], entry["lap"]) for entry in listing["laps"]] == [
        (1, 1),
        (1, 2),
        (2, 1),
        (2, 2),
        (2, 3),
    ]
    race = listing["laps"][2:]
    figures = listing["stint"]
    # The figures are those of the race, and their places are places in the whole list.
    assert figures["counted"] == [2, 3, 4]
    assert figures["best_ms"] == min(entry["time_ms"] for entry in race)
    assert figures["best_ms"] > listing["laps"][1]["time_ms"]  # qualifying was faster
    assert set(figures["best_sectors"]) <= {2, 3, 4}
    assert figures["theoretical_ms"] <= figures["best_ms"]


def test_an_empty_session_is_an_empty_list():
    listing = SessionLaps().listing()
    assert listing["laps"] == [] and listing["corners"] == [] and listing["zones"] == []
    assert listing["stint"]["counted"] == [] and listing["track"] is None
    json.dumps(listing, allow_nan=False)


# ---------------------------------------------------------------------------
# What the map of the page takes from the map of Studio
# ---------------------------------------------------------------------------


def test_the_number_of_each_corner_goes_where_the_map_of_studio_writes_it():
    from lfs_telemetry.telemetry.track.loader import cached_track_geometry
    from lfs_telemetry.telemetry.track_map import TrackAxis

    lap = _sample(1)
    session = SessionLaps()
    assert session.add(lap) is not None
    axis = TrackAxis.from_geometry(cached_track_geometry(lap.track))
    listed = session.listing()["corners"]
    corners = corners_of(lap)
    assert len(listed) == len(corners) >= 5
    for corner, entry in zip(corners, listed, strict=True):
        place = axis.outside(corner.apex_m, corner.kind)
        at = axis.at(corner.apex_m)
        assert place is not None and at is not None
        x, y, east, north = entry["number"]
        assert (x, y) == pytest.approx(place[:2], abs=0.051)
        assert (east, north) == pytest.approx(place[2:], abs=0.00051)
        assert math.hypot(east, north) == pytest.approx(1.0, abs=0.002)
        # At the edge of the road, on the side the bend turns away from.
        edge = at.right_m if corner.kind == "left" else at.left_m
        assert edge > 2.0
        assert math.hypot(x - at.x_m, y - at.y_m) == pytest.approx(edge, abs=0.1)
        side = east * at.right_x + north * at.right_y
        assert side == pytest.approx(1.0 if corner.kind == "left" else -1.0, abs=0.002)
    assert json.loads(json.dumps(listed)) == listed


def test_without_a_table_of_the_track_the_numbers_go_beside_the_line_of_the_first_lap(monkeypatch):
    from lfs_telemetry.telemetry import session_laps
    from lfs_telemetry.telemetry.track_map import TrackAxis, lap_trace

    monkeypatch.setattr(session_laps, "cached_track_geometry", lambda track: None)
    first, second = _sample(1), _sample(2)
    session = SessionLaps()
    assert session.add(first) is not None and session.add(second) is not None
    axis = TrackAxis.from_trace(lap_trace(first))
    assert axis is not None
    for corner, entry in zip(corners_of(first), session.listing()["corners"], strict=True):
        at = axis.at(corner.apex_m)
        assert entry["number"][:2] == pytest.approx([at.x_m, at.y_m], abs=0.051)


def test_the_scale_of_the_speed_is_the_one_studio_paints_the_lap_with():
    from lfs_telemetry.telemetry.track_map import PAINT_SPEED, lap_trace, line_paint

    lap = _sample(2)
    digest = digest_lap(lap, corners_of(lap))
    paint = line_paint(PAINT_SPEED, lap, lap_trace(lap))
    assert digest is not None and paint is not None
    assert digest.speed_scale == (paint.low, paint.high) == (80.0, 220.0)
    assert digest.document()["speed_scale"] == [80.0, 220.0]
    assert "speed_scale" not in digest.entry()
    # A lap that the map of Studio cannot paint by its speed has no scale for it.
    still = digest_lap(_lap(), ())
    assert still is not None and still.speed_scale is None
    assert still.document()["speed_scale"] is None


def test_the_worst_tyre_of_a_stretch_is_the_worst_of_its_samples(tmp_path):
    from lfs_telemetry.telemetry.session_laps import _worst_tyre
    from lfs_telemetry.telemetry.track_map import TYRE_FAR, TYRE_GOOD, TYRE_NEAR
    from tests.telemetry.test_line_paint import _with_tyres
    from tests.track_scenes import make_lap, make_track

    track = make_track(tmp_path, "XX1", radius=100.0, n_nodes=120, finish_node=30)
    grid = lap_grid(2.0 * math.pi * 100.0)

    def marked(hz: float, row: int) -> tuple[list, int]:
        lap = _with_tyres(make_lap(track, hz=hz))
        lap.raw.loc[row, "wheel_RR_slip_fraction"] = 1.0
        lap.raw.loc[row, "wheel_RR_slip_ratio"] = -1.0  # locked solid for one sample
        tyre = _worst_tyre(lap, grid)
        assert tyre is not None and len(tyre) == grid.size
        at = np.asarray(lap.progress.position_m)[np.asarray(lap.progress.index) == row][0]
        return tyre, int(np.searchsorted(grid, at, side="right") - 1)

    # Five samples to a stretch: the one of the lock-up says so, and no other.
    tyre, stretch = marked(100.0, 1003)
    assert [i for i, band in enumerate(tyre) if band == TYRE_FAR] == [stretch]
    assert all(band == TYRE_GOOD for i, band in enumerate(tyre) if i != stretch)
    assert tyre[-1] == tyre[-2]
    # A sample every four metres: the stretch it skips takes the one before it.
    tyre, stretch = marked(10.0, 100)
    assert [i for i, band in enumerate(tyre) if band == TYRE_FAR] == [stretch, stretch + 1]
    assert None not in tyre[1:]
    # Near the limit for a while, and a capture without tyres.
    lap = _with_tyres(make_lap(track, hz=100.0))
    lap.raw.loc[1200:1220, "wheel_FL_slip_fraction"] = 0.8
    near = [i for i, band in enumerate(_worst_tyre(lap, grid)) if band == TYRE_NEAR]
    assert 4 <= len(near) <= 6 and near == list(range(near[0], near[-1] + 1))
    assert _worst_tyre(make_lap(track, "bare.csv"), grid) is None


def test_the_worst_tyre_goes_to_the_page_with_the_other_channels():
    from lfs_telemetry.telemetry.track_map import worst_tyre_band

    lap = _sample(1)
    digest = digest_lap(lap, corners_of(lap))
    assert digest is not None
    tyre = digest.traces["tyre"]
    assert len(tyre) == lap_grid(digest.length_m).size == len(digest.traces["t"])
    bands = worst_tyre_band(lap.enriched)
    assert bands is not None
    assert {band for band in tyre if band is not None} == set(np.unique(bands[np.isfinite(bands)]))
    assert all(band is None or type(band) is int for band in tyre)
    assert "tyre" not in digest_lap(_lap(), ()).traces


# ---------------------------------------------------------------------------
# The best lap of another car, known by the places it was seen at
# ---------------------------------------------------------------------------


def _seen(document: dict, *, driver: str = "Ana", number: int = 5) -> CarLap:
    """A car seen at every place of the lap of ``document``, at the moment the lap was there."""
    traces = document["traces"]
    return CarLap(
        number=number,
        time_ms=document["time_ms"],
        driver=driver,
        along_m=lap_grid(document["length_m"]),
        clock_s=np.array(traces["t"], dtype=float) / 1000.0,
        kmh=np.array(traces["speed"], dtype=float),
        x=np.array(traces["x"], dtype=float),
        y=np.array(traces["y"], dtype=float),
    )


def test_a_corner_says_where_the_lap_began_to_slow_down_by_its_speed_alone():
    lap = _lap()
    digest = digest_lap(lap, CORNERS)
    grid = lap_grid(digest.length_m)
    places = slowing_points(grid, np.array(digest.traces["speed"]), CORNERS)
    # The lap is quickest at 83 m and at 417 m, and half a km/h slower some 7 m after each.
    assert places[0] == pytest.approx(90.0, abs=2.5) and places[1] == pytest.approx(424.0, abs=2.5)
    for corner, figures, place in zip(CORNERS, digest.corners, places, strict=True):
        assert figures["slows_m"] == round(corner.apex_m - place, 1)
    # It is not where the brake went on, which this lap never touches.
    assert all(figures["brake_m"] is None for figures in digest.corners)
    # A lap that hardly slows down for a corner did not slow down for it.
    steady = as_lap(_reported(flying_lap(speed=lambda at: 40.0 - at / 500.0)), name="s_lap02.csv")
    flat = digest_lap(steady, CORNERS)
    assert [figures["slows_m"] for figures in flat.corners] == [None, None]


def test_a_car_seen_at_the_places_of_a_lap_gives_that_lap_back():
    session = SessionLaps()
    _lap_id, own = session.add(_sample(1))
    corners = session._corners
    rival = rival_document(_seen(own), corners, own["length_m"])
    assert set(rival) == {"lap", "time_ms", "driver", "length_m", "points", "traces", "corners"}
    assert (rival["lap"], rival["driver"]) == (5, "Ana")
    assert all(rival[key] == own[key] for key in ("time_ms", "length_m", "points"))
    # The lap clock, the speed and the path, read at the same places; nothing else.
    assert set(rival["traces"]) == {"t", "speed", "x", "y"}
    for name in ("t", "speed", "x", "y"):
        assert rival["traces"][name] == own["traces"][name], name
    # Every corner of the track, with what the places tell of it.
    assert len(rival["corners"]) == len(own["corners"]) == len(corners) > 3
    for theirs, mine in zip(rival["corners"], own["corners"], strict=True):
        assert set(theirs) == {"n", "entry_kmh", "min_kmh", "exit_kmh", "slows_m", "time_ms"}
        assert theirs["n"] == mine["n"]
        assert theirs["time_ms"] == pytest.approx(mine["time_ms"], abs=1.5)
        for speed in ("entry_kmh", "min_kmh", "exit_kmh"):
            assert theirs[speed] == pytest.approx(mine[speed], abs=1.0), speed
        assert theirs["slows_m"] == mine["slows_m"]
    assert any(figures["slows_m"] is not None for figures in rival["corners"])
    # It goes to the page as it is.
    assert json.loads(json.dumps(rival, allow_nan=False)) == rival


def test_a_lap_seen_ten_times_a_second_is_read_between_its_places():
    session = SessionLaps()
    _lap_id, own = session.add(_sample(1))
    seen = _seen(own)
    # Ten places a second, the first before the line and the last after the next crossing.
    clock = np.arange(-0.04, seen.clock_s[-1] + 0.1, 0.1)
    along = np.interp(clock, seen.clock_s, seen.along_m)
    along[0] = clock[0] * seen.kmh[0] / 3.6
    along[-1] = seen.along_m[-1] + (clock[-1] - seen.clock_s[-1]) * seen.kmh[-1] / 3.6
    sparse = seen._replace(
        along_m=along,
        clock_s=clock,
        kmh=np.interp(clock, seen.clock_s, seen.kmh),
        x=np.interp(clock, seen.clock_s, seen.x),
        y=np.interp(clock, seen.clock_s, seen.y),
    )
    rival = rival_document(sparse, session._corners, own["length_m"])
    assert rival["traces"]["t"][0] == 0
    assert rival["traces"]["t"][-1] == pytest.approx(own["traces"]["t"][-1], abs=1)
    assert rival["points"] == own["points"] == len(rival["traces"]["x"])
    for theirs, mine in zip(rival["corners"], own["corners"], strict=True):
        assert theirs["time_ms"] == pytest.approx(mine["time_ms"], abs=8.0)
        assert theirs["min_kmh"] == pytest.approx(mine["min_kmh"], abs=1.5)
    # The slowest speed of a corner is the slowest of the places inside it and of its two ends.
    first = session._corners[0]
    inside = (sparse.along_m >= first.start_m) & (sparse.along_m <= first.end_m)
    ends = np.interp([first.start_m, first.end_m], sparse.along_m, sparse.kmh)
    assert rival["corners"][0]["min_kmh"] == round(min(sparse.kmh[inside].min(), *ends), 1)
    short = Corner(9, first.apex_m, first.apex_m + 0.5, first.apex_m + 1.0)  # no place falls in it
    lone = rival_document(sparse, [short], own["length_m"])["corners"][0]
    assert lone["min_kmh"] == min(lone["entry_kmh"], lone["exit_kmh"])


def test_the_session_reduces_the_lap_of_another_car_along_its_own_length_and_corners():
    session = SessionLaps()
    lap = _sample(1)
    seen = _seen(digest_lap(lap, corners_of(lap)).document())
    length = float(lap.axis.track_length_m)
    # Without a lap of the driver there is nothing to compare it with.
    assert session.rival(seen, length) is None
    _lap_id, own = session.add(lap)
    rival = session.rival(seen, length)
    assert rival == rival_document(seen, session._corners, length)
    assert rival["length_m"] == own["length_m"] and rival["points"] == own["points"]
    assert [corner["n"] for corner in rival["corners"]] == [
        corner["n"] for corner in session.listing()["corners"]
    ]
    # A car that was followed along a lap of another length was on another track: the
    # table of a track and the laps driven on it agree to less than a metre.
    assert session.rival(seen, length + SAME_LENGTH_M - 0.01) == rival
    assert session.rival(seen, length - SAME_LENGTH_M + 0.01) == rival
    assert session.rival(seen, length + SAME_LENGTH_M + 0.01) is None
    assert session.rival(seen, length - SAME_LENGTH_M - 0.01) is None
    # The corners in any order: they are gone through in the order driven.
    assert rival_document(seen, list(reversed(session._corners)), length) == rival
