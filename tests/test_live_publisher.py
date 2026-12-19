"""Tests for the live snapshot publisher (radar projection + JSON I/O)."""

from __future__ import annotations

import json
import math
from pathlib import Path

import pytest

from lfs_telemetry.telemetry import live_publisher
from lfs_telemetry.telemetry.live_publisher import (
    FinishLineSeam,
    RadarCar,
    build_radar_cars,
    build_snapshot,
    project_to_local,
    write_snapshot_atomic,
)
from lfs_telemetry.telemetry.protocol.insim import RaceContext
from lfs_telemetry.telemetry.protocol.packets import CompCar, InSimMCI
from tests._capture_sim import new_context


def _car(
    *,
    plid: int,
    x: float = 0.0,
    y: float = 0.0,
    heading_rad: float = 0.0,
    speed_ms: float = 0.0,
    position: int = 1,
    lap: int = 0,
) -> CompCar:
    return CompCar(
        node=0,
        lap=lap,
        player_id=plid,
        position=position,
        info=0,
        x_m=x,
        y_m=y,
        z_m=0.0,
        speed_ms=speed_ms,
        direction_rad=0.0,
        heading_rad=heading_rad,
        ang_vel_rads=0.0,
    )


# ---------------------------------------------------------------- projection


def test_project_to_local_north_facing_returns_world_offset() -> None:
    """heading=0 (facing +y world) → local frame == world offset."""
    view = _car(plid=1, x=0.0, y=0.0, heading_rad=0.0)
    other = _car(plid=2, x=0.0, y=10.0)
    x_l, y_l = project_to_local(view, other)
    assert math.isclose(x_l, 0.0, abs_tol=1e-9)
    assert math.isclose(y_l, 10.0, abs_tol=1e-9)


def test_project_to_local_west_facing_swaps_axes() -> None:
    """heading=π/2 (LFS = facing world -x, i.e. west) projects correctly.

    LFS InSim heading convention: 0 = world +y (north), increases
    anticlockwise. So at h=π/2 the car forward axis points to -x.
    A car at world +x is therefore directly behind the view car
    (y_local < 0, x_local = 0); a car at world -y is to the driver's
    right (x_local > 0, y_local = 0).
    """
    view = _car(plid=1, x=0.0, y=0.0, heading_rad=math.pi / 2)
    behind = _car(plid=2, x=10.0, y=0.0)
    x_l, y_l = project_to_local(view, behind)
    assert math.isclose(x_l, 0.0, abs_tol=1e-9)
    assert math.isclose(y_l, -10.0, abs_tol=1e-9)
    # And a car at world south (dy=-10): the view faces west (-x), so
    # its right-hand side points north (+y). A car at -y is therefore
    # on the driver's LEFT (x_local < 0).
    left = _car(plid=3, x=0.0, y=-10.0)
    x_l, y_l = project_to_local(view, left)
    assert math.isclose(x_l, -10.0, abs_tol=1e-9)
    assert math.isclose(y_l, 0.0, abs_tol=1e-9)


def test_build_radar_cars_marks_view_and_computes_distance() -> None:
    view = _car(plid=1, x=0.0, y=0.0, heading_rad=0.0, speed_ms=30.0)
    other = _car(plid=2, x=3.0, y=4.0, speed_ms=25.0)
    radar = build_radar_cars(view, [view, other])
    by_plid = {c.plid: c for c in radar}
    assert by_plid[1].is_view is True
    assert by_plid[1].distance_m == 0.0
    assert by_plid[2].is_view is False
    assert math.isclose(by_plid[2].distance_m, 5.0, abs_tol=1e-9)
    assert math.isclose(by_plid[2].relative_speed_ms, -5.0, abs_tol=1e-9)


def test_radar_car_to_dict_uses_short_keys() -> None:
    rc = RadarCar(
        plid=7,
        x_local_m=1.234,
        y_local_m=-2.345,
        distance_m=2.6,
        relative_speed_ms=1.1,
        is_view=False,
    )
    d = rc.to_dict()
    # Only what the radar reads: where the car is around the view car and
    # which way it points against it (degrees, + to the left).
    assert d == {"plid": 7, "x": 1.23, "y": -2.35, "d": 2.6, "h": 0.0, "view": False}
    turned = RadarCar(7, 1.0, 2.0, 2.2, 0.0, False, relative_heading_rad=math.radians(-31.26))
    assert turned.to_dict()["h"] == -31.3


# ---------------------------------------------------------------- snapshot


def test_build_snapshot_no_ctx_only_view_sample_fields() -> None:
    snap = build_snapshot(
        None,
        armed=False,
        samples_count=0,
        last_sample_speed_ms=20.0,
        last_sample_rpm=4500.0,
        last_sample_gear=3,
        last_sample_fuel_pct=50.0,
        monotonic_ts=1.5,
    )
    assert snap["ts"] == 1.5
    assert snap["armed"] is False
    assert snap["samples"] == 0
    assert snap["view_speed_kmh"] == 72.0
    assert snap["view_rpm"] == 4500
    assert snap["view_gear"] == 3
    assert snap["view_fuel_pct"] == 50.0
    assert snap["cars"] == []
    assert snap["traffic"] is None
    # Must round-trip through JSON.
    assert json.loads(json.dumps(snap)) == snap


def test_build_snapshot_with_mci_populates_cars_and_traffic() -> None:
    ctx = RaceContext()
    ctx.track = "BL1"
    ctx.weather = 0
    ctx.race_in_progress = 1
    ctx.view_player_id = 1
    ctx.lap_count = {1: 2}
    ctx.last_lap_ms = {1: 90_500}
    ctx.lap_times_ms = {1: [92_000, 90_500]}
    view = _car(plid=1, x=0.0, y=0.0, heading_rad=0.0, position=2, lap=2)
    behind = _car(plid=2, x=0.0, y=-15.0, position=3, lap=2)
    ctx.last_mci = InSimMCI(cars=[view, behind])

    snap = build_snapshot(
        ctx,
        armed=True,
        samples_count=42,
        current_lap_ms=89_900,
        monotonic_ts=10.0,
    )
    assert snap["track"] == "BL1"
    assert snap["view_position"] == 2
    assert [row["view"] for row in snap["standings"]].count(True) == 1
    assert snap["last_lap_ms"] == 90_500
    assert snap["best_lap_ms"] == 90_500
    # Without a ``delta_to_best_ms`` from the capture's delta tracker
    # the snapshot leaves delta_vs_best_ms unset (None); the crude
    # ``current_lap_ms - best_lap_ms`` fallback was removed because it
    # behaves like "time-to-start/finish-line" rather than a real
    # pace-vs-PB signal.
    assert snap["delta_vs_best_ms"] is None
    cars = snap["cars"]
    assert len(cars) == 2
    # JSON-serialisable.
    json.dumps(snap)
    # Traffic dict has at least the basic shape.
    traffic = snap["traffic"]
    assert traffic is not None
    assert traffic["num_cars"] == 2


# ------------------------------------------- standings at the finish line

TRACK_M = 1000.0
NODE_TO_S_M = [10.0 * node for node in range(100)]  # node 0 is the finish node
SPEED_MS = 50.0


def _race(*cars: tuple[int, int, int, int]) -> RaceContext:
    """A race with cars given as ``(plid, position, node, lap)``; car 2 is viewed."""
    ctx = RaceContext()
    ctx.track = "XX1"
    ctx.race_in_progress = 1
    ctx.view_player_id = 2
    ctx.last_mci = InSimMCI(
        cars=[
            CompCar(
                node=node,
                lap=lap,
                player_id=plid,
                position=position,
                info=0,
                x_m=0.0,
                y_m=float(10 * node),
                z_m=0.0,
                speed_ms=SPEED_MS,
                direction_rad=0.0,
                heading_rad=0.0,
                ang_vel_rads=0.0,
            )
            for plid, position, node, lap in cars
        ]
    )
    return ctx


def _standings(ctx: RaceContext, seam: FinishLineSeam | None) -> dict[int, dict]:
    """The standings rows of ``ctx`` by position."""
    snap = build_snapshot(
        ctx,
        armed=True,
        samples_count=1,
        node_to_s_m=NODE_TO_S_M,
        track_length_m=TRACK_M,
        seam=seam,
    )
    return {row["pos"]: row for row in snap["standings"]}


def test_a_car_between_the_finish_node_and_the_timing_line_is_not_a_lap_down() -> None:
    """ERR-22: for an update or two it has the start of the ruler and the old lap.

    The second car follows the leader by 300 m. When it passes the finish
    node it is at ``s = 0`` and LFS has not counted its lap yet: a whole
    lap less than a moment before.
    """
    seam = FinishLineSeam()
    # (plid, position, node, lap): the leader is on lap 4, 300 m up the road.
    before = _standings(_race((1, 1, 29, 4), (2, 2, 99, 3)), seam)
    assert before[2]["laps_down"] == 0
    assert before[2]["gap_to_leader_s"] == 300.0 / SPEED_MS

    at_the_node = _standings(_race((1, 1, 30, 4), (2, 2, 0, 3)), seam)
    assert at_the_node[2]["laps_down"] == 0
    assert at_the_node[2]["gap_to_leader_s"] == 300.0 / SPEED_MS

    counted = _standings(_race((1, 1, 30, 4), (2, 2, 0, 4)), seam)  # IS_LAP: lap 4
    assert counted[2]["gap_to_leader_s"] == 300.0 / SPEED_MS
    further = _standings(_race((1, 1, 31, 4), (2, 2, 1, 4)), seam)
    assert further[2]["laps_down"] == 0
    assert further[2]["gap_to_leader_s"] == 300.0 / SPEED_MS


def test_without_the_seam_that_car_shows_a_lap_down() -> None:
    """What one snapshot alone says: this is the fault the seam mends."""
    _standings(_race((1, 1, 29, 4), (2, 2, 99, 3)), None)
    at_the_node = _standings(_race((1, 1, 30, 4), (2, 2, 0, 3)), None)

    assert at_the_node[2]["laps_down"] == 1


def test_the_car_behind_the_leader_keeps_its_gap_while_the_leader_crosses() -> None:
    """The leader at the finish node with its old lap: the car behind read "no gap"."""
    seam = FinishLineSeam()
    _standings(_race((1, 1, 99, 3), (2, 2, 94, 3)), seam)

    crossing = _standings(_race((1, 1, 0, 3), (2, 2, 95, 3)), seam)

    assert crossing[2]["gap_to_leader_s"] == 50.0 / SPEED_MS
    assert crossing[2]["interval_s"] == 50.0 / SPEED_MS


def test_the_same_update_seen_twice_changes_nothing() -> None:
    """Snapshots are built more often than IS_MCI reports the cars."""
    seam = FinishLineSeam()
    _standings(_race((1, 1, 30, 4), (2, 2, 99, 3)), seam)
    rows = [_standings(_race((1, 1, 30, 4), (2, 2, 0, 3)), seam) for _ in range(3)]

    assert [row[2]["laps_down"] for row in rows] == [0, 0, 0]
    assert [row[2]["gap_to_leader_s"] for row in rows] == [300.0 / SPEED_MS] * 3


def test_the_credit_ends_when_the_car_drives_on_without_a_new_lap() -> None:
    """A car whose lap LFS never counts is where its lap count says after 100 m."""
    seam = FinishLineSeam()
    assert seam.credit_m(7, 3, 990.0, TRACK_M) == 0.0
    assert seam.credit_m(7, 3, 0.0, TRACK_M) == TRACK_M
    assert seam.credit_m(7, 3, 90.0, TRACK_M) == TRACK_M
    assert seam.credit_m(7, 3, 110.0, TRACK_M) == 0.0
    assert seam.credit_m(7, 3, 120.0, TRACK_M) == 0.0


def test_a_car_put_back_at_the_start_of_the_lap_gets_no_credit() -> None:
    """A reset to the pits from the middle of the lap is not a finish crossing."""
    seam = FinishLineSeam()
    assert seam.credit_m(7, 3, 500.0, TRACK_M) == 0.0
    assert seam.credit_m(7, 3, 20.0, TRACK_M) == 0.0


def test_cars_that_left_are_forgotten() -> None:
    seam = FinishLineSeam()
    seam.credit_m(7, 3, 990.0, TRACK_M)
    seam.keep_only([8])

    # Back with the same number: nothing is known of where it was.
    assert seam.credit_m(7, 3, 0.0, TRACK_M) == 0.0


# ---------------------------------------------------------------- I/O


def test_write_snapshot_atomic_roundtrip(tmp_path: Path) -> None:
    target = tmp_path / "live.json"
    snap = {"ts": 0.0, "armed": True, "samples": 1, "cars": []}
    write_snapshot_atomic(target, snap)
    assert target.exists()
    assert json.loads(target.read_text(encoding="utf-8")) == snap

    # Overwriting must still work (os.replace handles existing target).
    snap2 = dict(snap, samples=2)
    write_snapshot_atomic(target, snap2)
    assert json.loads(target.read_text(encoding="utf-8")) == snap2


def test_write_snapshot_atomic_creates_parent_dir(tmp_path: Path) -> None:
    target = tmp_path / "nested" / "deeper" / "live.json"
    write_snapshot_atomic(target, {"hello": "world"})
    assert target.exists()
    assert json.loads(target.read_text(encoding="utf-8")) == {"hello": "world"}


def test_module_exposes_expected_public_api() -> None:
    for name in (
        "FinishLineSeam",
        "RadarCar",
        "project_to_local",
        "build_radar_cars",
        "build_snapshot",
        "write_snapshot_atomic",
    ):
        assert hasattr(live_publisher, name), name


def test_laps_to_go_of_a_race_over_a_number_of_laps():
    ctx = new_context()  # a race of 5 laps, car 1 viewed
    assert live_publisher.race_laps_to_go(ctx, 1) == 5
    ctx.lap_count[1] = 2
    assert live_publisher.race_laps_to_go(ctx, 1) == 3
    assert live_publisher.race_laps_to_go(ctx, 7) == 5  # another car, no lap yet
    ctx.lap_count[1] = 5
    assert live_publisher.race_laps_to_go(ctx, 1) is None  # it has finished
    assert live_publisher.race_laps_to_go(ctx, None) is None
    assert live_publisher.race_laps_to_go(None, 1) is None


@pytest.mark.parametrize(
    ("race_in_progress", "race_laps", "to_go"),
    [
        (1, 3, 3),
        (1, 100, 100),  # LFS's code for 100 laps
        (1, 110, 200),  # and for 200
        (1, 191, None),  # a race of one hour: no number of laps to go
        (1, 0, None),  # practice
        (2, 5, None),  # qualifying
        (0, 5, None),  # no race in progress
    ],
)
def test_laps_to_go_only_in_a_race_by_laps(race_in_progress, race_laps, to_go):
    ctx = new_context()
    ctx.race_in_progress = race_in_progress
    ctx.race_laps = race_laps
    assert live_publisher.race_laps_to_go(ctx, 1) == to_go


def test_a_radar_car_says_which_way_it_points_against_the_view_car() -> None:
    """Headings turn anticlockwise: a car turned to our left has a positive one."""
    view = _car(plid=1, heading_rad=math.radians(170.0))
    same = _car(plid=2, x=3.0, heading_rad=math.radians(170.0))
    left = _car(plid=3, x=6.0, heading_rad=math.radians(-160.0))  # 30 degrees on, across ±180
    right = _car(plid=4, x=9.0, heading_rad=math.radians(125.0))

    cars = {car.plid: car for car in build_radar_cars(view, [view, same, left, right])}

    assert cars[1].is_view and cars[1].relative_heading_rad == 0.0
    assert math.degrees(cars[2].relative_heading_rad) == pytest.approx(0.0, abs=1e-9)
    assert math.degrees(cars[3].relative_heading_rad) == pytest.approx(30.0)
    assert math.degrees(cars[4].relative_heading_rad) == pytest.approx(-45.0)
