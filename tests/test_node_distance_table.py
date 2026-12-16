"""Raw PTH node -> distance from the finish line, and the live gaps built on it.

The racing-line file starts at the finish node, InSim reports raw node
ids. These tests use a 100-node ring whose finish line is at raw node 40,
so "row of the file" and "raw node" differ by 40 everywhere, and they go
through the real chain: PTH bytes -> profile -> table -> CSV -> loader ->
standings / traffic.
"""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from lfs_telemetry.studio.widgets.racing_line_loader import load_racing_line
from lfs_telemetry.telemetry.live_publisher import build_snapshot
from lfs_telemetry.telemetry.protocol.insim import RaceContext
from lfs_telemetry.telemetry.protocol.packets import CompCar, InSimMCI
from lfs_telemetry.telemetry.track.loader import (
    NODE_TABLE_COLUMNS,
    RACING_TABLE_COLUMNS,
    REQUIRED_COLUMNS,
    build_racing_table,
    load_node_distances,
    load_track_geometry,
    node_distance_m,
)
from lfs_telemetry.telemetry.track.pth import (
    DEFAULT_SMX_DIR,
    TrackProfile,
    compute_profile,
    parse_pth,
    parse_pth_bytes,
)
from lfs_telemetry.telemetry.track.racing_line import compute_geometric_line, compute_target_speed
from lfs_telemetry.telemetry.track.segments import segment_track
from lfs_telemetry.telemetry.traffic import _gap_on_track_m
from tests.track_builders import build_pth, circle_xyz, straight_xyz

N = 100
RADIUS = 100.0
FINISH = 40
SPACING = 2.0 * RADIUS * math.sin(math.pi / N)  # chord between neighbouring nodes
LAP = N * SPACING


def near(value: float):
    """Distances agree to the millimetre (PTH positions are 1/65536 m fixed point)."""
    return pytest.approx(value, abs=2e-3)


def _write_table(profile: TrackProfile, path: Path) -> None:
    segments = segment_track(profile)
    line = compute_geometric_line(profile, segments)
    table = build_racing_table(profile, segments, line, compute_target_speed(profile))
    table.to_csv(path, index=False)


@pytest.fixture
def ring(tmp_path: Path) -> tuple[TrackProfile, Path]:
    data = build_pth(circle_xyz(RADIUS, N), finish_node=FINISH)
    profile = compute_profile(parse_pth_bytes(data, name="XX1"))
    csv_path = tmp_path / "XX1_racing.csv"
    _write_table(profile, csv_path)
    return profile, csv_path


def _car(profile: TrackProfile, *, plid: int, node: int, lap: int, position: int) -> CompCar:
    """A car sitting on raw node ``node``."""
    row = int(profile.rows_of_nodes([node])[0])
    return CompCar(
        node=node,
        lap=lap,
        player_id=plid,
        position=position,
        info=0,
        x_m=float(profile.pos[row, 0]),
        y_m=float(profile.pos[row, 1]),
        z_m=0.0,
        speed_ms=40.0,
        direction_rad=0.0,
        heading_rad=0.0,
        ang_vel_rads=0.0,
    )


def _race_snapshot(csv_path: Path, cars: list[CompCar], *, view_plid: int = 2) -> dict:
    table = load_node_distances("XX1", path=csv_path)
    assert table is not None
    ctx = RaceContext()
    ctx.track = "XX1"
    ctx.race_in_progress = 1
    ctx.view_player_id = view_plid
    ctx.last_mci = InSimMCI(cars=cars)
    return build_snapshot(
        ctx,
        armed=True,
        samples_count=0,
        node_to_s_m=list(table.s_m),
        track_length_m=table.lap_length_m,
    )


def _standing(snapshot: dict, position: int) -> dict:
    """The row of the car in ``position`` (the rows carry no PLID)."""
    return next(e for e in snapshot["standings"] if e["pos"] == position)


# ---------------------------------------------------------------------------
# The table
# ---------------------------------------------------------------------------


def test_generated_file_has_every_required_column_in_order(ring):
    profile, csv_path = ring
    df = pd.read_csv(csv_path)
    assert tuple(df.columns) == RACING_TABLE_COLUMNS
    assert set(REQUIRED_COLUMNS) <= set(df.columns)
    assert len(df) == N
    # Rows follow the lap from the finish line; pth_node says which node each is.
    assert df["pth_node"].tolist() == [(FINISH + i) % N for i in range(N)]
    assert df["pth_node"].dtype.kind == "i"
    assert df["s_m"].iloc[0] == 0.0
    assert (df["lap_length_m"] == df["lap_length_m"].iloc[0]).all()
    assert df["lap_length_m"].iloc[0] == near(LAP)
    assert df["lap_length_m"].iloc[0] == profile.lap_length_m
    # The geometry reader accepts the same file.
    assert load_track_geometry("XX1", path=csv_path) is not None


def test_node_table_is_indexed_by_raw_node(ring):
    _, csv_path = ring
    table = load_node_distances("xx1", path=csv_path)
    assert table is not None
    assert table.track == "XX1"
    assert table.num_nodes == N
    assert table.closed
    assert table.lap_length_m == near(LAP)
    assert table.distance_m(FINISH) == 0.0  # the finish node, not node 0
    assert table.distance_m(FINISH + 1) == near(SPACING)
    assert table.distance_m(FINISH - 1) == near(LAP - SPACING)
    assert table.distance_m(0) == near(60 * SPACING)
    assert table.distance_m(N - 1) == near(59 * SPACING)
    assert table.distance_m(N) is None


def test_node_distance_rejects_what_it_does_not_know():
    table = [0.0, 10.0, float("nan"), 30.0]
    assert node_distance_m(table, 1) == 10.0
    assert node_distance_m(table, 2) is None  # a hole in the table
    assert node_distance_m(table, 4) is None  # no wrap-around guess
    assert node_distance_m(table, -1) is None
    assert node_distance_m(None, 1) is None
    assert node_distance_m([], 1) is None
    assert node_distance_m(table, "x") is None  # type: ignore[arg-type]


def test_file_without_node_ids_gives_no_table(tmp_path: Path, ring):
    _, csv_path = ring
    old = pd.read_csv(csv_path).drop(columns=list(NODE_TABLE_COLUMNS))
    old_path = tmp_path / "OLD_racing.csv"
    old.to_csv(old_path, index=False)
    # Its rows start at an unknown node: no table is better than a wrong one.
    assert load_node_distances("OLD", path=old_path) is None
    assert load_node_distances("NOPE", path=tmp_path / "missing.csv") is None


def test_open_path_table_has_no_closing_segment(tmp_path: Path):
    xyz = straight_xyz((0.0, 0.0, 0.0), (490.0, 0.0, 0.0), 50)
    profile = compute_profile(parse_pth_bytes(build_pth(xyz, loop=False), name="XX2"))
    csv_path = tmp_path / "XX2_racing.csv"
    _write_table(profile, csv_path)
    table = load_node_distances("XX2", path=csv_path)
    assert table is not None
    assert not table.closed
    assert table.lap_length_m == near(490.0)
    assert table.distance_m(49) == near(490.0)


# ---------------------------------------------------------------------------
# Standings and traffic gaps
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("leader_node", "leader_lap", "follower_node", "follower_lap"),
    [
        (FINISH + 1, 3, FINISH - 1, 2),  # either side of the finish line
        (1, 3, N - 1, 3),  # either side of raw node 0
        (FINISH + 2, 3, FINISH, 3),  # both just past the line
        (FINISH - 1, 2, FINISH - 3, 2),  # both just before it
    ],
)
def test_two_cars_two_nodes_apart_are_on_the_same_lap(
    ring, leader_node, leader_lap, follower_node, follower_lap
):
    """Zero laps down and a gap of two node spacings, wherever they are.

    With the table indexed by file row, the pair either side of the
    finish line came out one lap and 12.6 m apart, and the pair either
    side of node 0 with no gap at all.
    """
    profile, csv_path = ring
    leader = _car(profile, plid=1, node=leader_node, lap=leader_lap, position=1)
    follower = _car(profile, plid=2, node=follower_node, lap=follower_lap, position=2)
    snap = _race_snapshot(csv_path, [leader, follower])
    entry = _standing(snap, 2)
    assert entry["laps_down"] == 0
    # The gaps are published as seconds at the speed of the car in front.
    assert entry["gap_to_leader_s"] == pytest.approx(2 * SPACING / 40.0, abs=0.01)
    assert entry["interval_s"] == pytest.approx(2 * SPACING / 40.0, abs=0.01)
    # The traffic gauge of the follower sees the leader two nodes ahead.
    assert snap["traffic"]["ahead_plid"] == 1
    assert snap["traffic"]["ahead_gap_m"] == near(2 * SPACING)


def test_lapped_car_is_one_lap_down(ring):
    profile, csv_path = ring
    leader = _car(profile, plid=1, node=FINISH + 1, lap=4, position=1)
    follower = _car(profile, plid=2, node=FINISH - 1, lap=2, position=2)
    entry = _standing(_race_snapshot(csv_path, [leader, follower]), 2)
    assert entry["laps_down"] == 1
    assert entry["gap_to_leader_s"] is None  # a lap and more is not told in seconds


def test_car_on_an_unknown_node_gets_no_gap(ring):
    profile, csv_path = ring
    leader = _car(profile, plid=1, node=FINISH + 1, lap=3, position=1)
    follower = _car(profile, plid=2, node=FINISH - 1, lap=2, position=2)
    follower.node = 250  # not a node of this path
    snap = _race_snapshot(csv_path, [leader, follower])
    entry = _standing(snap, 2)
    assert entry["gap_to_leader_s"] is None and entry["interval_s"] is None
    assert entry["laps_down"] == 0
    # The traffic gauge falls back to the straight-line distance.
    chord = math.hypot(leader.x_m - follower.x_m, leader.y_m - follower.y_m)
    assert snap["traffic"]["ahead_gap_m"] == pytest.approx(chord)


def test_gap_on_track_wraps_at_the_finish_line_not_at_node_zero(ring):
    profile, csv_path = ring
    table = load_node_distances("XX1", path=csv_path)
    assert table is not None
    view = _car(profile, plid=1, node=N - 3, lap=0, position=0)
    other = _car(profile, plid=2, node=7, lap=0, position=0)  # 10 nodes further on
    kwargs = {"node_to_s_m": list(table.s_m), "track_length_m": table.lap_length_m}
    assert _gap_on_track_m(view, other, forward=True, **kwargs) == near(10 * SPACING)
    assert _gap_on_track_m(other, view, forward=False, **kwargs) == near(10 * SPACING)
    # The long way round is the lap minus that.
    assert _gap_on_track_m(view, other, forward=False, **kwargs) == near(LAP - 10 * SPACING)


def test_capture_uses_the_shared_loader():
    from lfs_telemetry.capture import live_feed

    assert live_feed.load_node_distances is load_node_distances


# ---------------------------------------------------------------------------
# Studio reader
# ---------------------------------------------------------------------------


def test_studio_reader_draws_every_row_of_the_file(ring, tmp_path: Path):
    _, csv_path = ring
    line = load_racing_line(csv_path, x_col="x_line_m", y_col="y_line_m", value_col="v_target_kmh")
    table = pd.read_csv(csv_path)
    assert len(line.points) == len(line.values) == N
    assert line.points[FINISH] == (near(table["x_line_m"][FINISH]), near(table["y_line_m"][FINISH]))
    assert line.values == [near(v) for v in table["v_target_kmh"]]


def test_every_reader_opens_the_file_through_the_loader(ring, monkeypatch):
    """One function opens a racing-line file: the geometry, the node table
    and the line Studio draws all read through it."""
    from lfs_telemetry.studio.widgets import racing_line_loader
    from lfs_telemetry.telemetry.track import loader

    _, csv_path = ring
    opened: list[Path] = []
    real = loader.read_racing_table

    def spy(path, **kwargs):
        opened.append(Path(path))
        return real(path, **kwargs)

    monkeypatch.setattr(loader, "read_racing_table", spy)
    monkeypatch.setattr(racing_line_loader, "read_racing_table", spy)

    assert loader.load_track_geometry("RING", path=csv_path) is not None
    assert loader.load_node_distances("RING", path=csv_path) is not None
    assert not racing_line_loader.load_racing_line(csv_path).is_empty
    assert opened == [csv_path] * 3


# ---------------------------------------------------------------------------
# Real data (skipped without an LFS install)
# ---------------------------------------------------------------------------


@pytest.mark.skipif(not (DEFAULT_SMX_DIR / "BL1.pth").exists(), reason="LFS install not available")
def test_bl1_gap_between_nodes_42_and_105(tmp_path: Path):
    """The pair of a real capture: 512.8 m apart in a straight line.

    The live file published 360.4 m for them, the distance between rows
    42 and 105 of a file that starts at raw node 364; along the track
    they are 526.9 m apart.
    """
    profile = compute_profile(parse_pth(DEFAULT_SMX_DIR / "BL1.pth"))
    csv_path = tmp_path / "BL1_racing.csv"
    _write_table(profile, csv_path)
    table = load_node_distances("BL1", path=csv_path)
    assert table is not None
    assert table.num_nodes == 402
    assert table.distance_m(364) == 0.0
    s42, s105 = table.distance_m(42), table.distance_m(105)
    assert s42 is not None and s105 is not None
    assert s105 - s42 == pytest.approx(526.9, abs=0.5)
    rows = profile.rows_of_nodes([42, 105])
    straight = float(np.linalg.norm(profile.pos[rows[1], :2] - profile.pos[rows[0], :2]))
    assert s105 - s42 > straight
