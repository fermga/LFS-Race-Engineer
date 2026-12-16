"""The synthetic laps: the generator and the two files in ``assets/`` (ERR-38).

A lap written by ``tools/synth_stint_v2.py`` has to look like what LFS
sends: world-frame position, velocity and acceleration that agree with
each other, the heading anticlockwise from +Y, the wheels in the order
RL, RR, FL, FR with their forces in car axes, and the track ruler and
the travelled distance as two different things. The generator used to
write the velocity in car axes and the heading as ``atan2(dy, dx)``, so
the tests fed with its files could not see a frame mistake.

The checks read the channels the way a capture defines them and spell
the conventions out; they do not reuse the generator's arithmetic.
"""

from __future__ import annotations

import importlib.util
import sys
from functools import cache
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from lfs_telemetry.telemetry import car_spec_for, enrich_dataframe
from lfs_telemetry.telemetry.csv_meta import KIND_LAP, read_preamble
from lfs_telemetry.telemetry.lap_position import lap_axis_from_frame
from lfs_telemetry.telemetry.replay import SCHEMA_COLUMNS, SCHEMA_VERSION, read_csv_dataframe
from lfs_telemetry.telemetry.track.loader import build_racing_table, load_track_geometry
from lfs_telemetry.telemetry.track.pth import compute_profile, parse_pth_bytes
from lfs_telemetry.telemetry.track.racing_line import compute_geometric_line, compute_target_speed
from lfs_telemetry.telemetry.track.segments import segment_track
from tests.track_builders import build_pth, circle_xyz, stadium_xyz

REPO = Path(__file__).resolve().parents[1]
TOOL = REPO / "tools" / "synth_stint_v2.py"
BUNDLED = (
    REPO / "assets" / "synthetic_BL1_FBM_lap01.csv",
    REPO / "assets" / "synthetic_BL1_FBM_lap02.csv",
)
#: What ``check-added-large-files`` lets into the repository.
LARGE_FILE_BYTES = 2048 * 1024

# Largest gap allowed between a channel and the centred difference of the
# one it is the derivative of. The generated laps show 0.02 m/s, 0.09 m/s²
# and 0.002 rad/s at 20 Hz; velocity written in car axes shows tens of m/s.
VELOCITY_TOL = 0.05
ACCELERATION_TOL = 0.25
YAW_RATE_TOL = 0.01
#: The nose never points more than this away from where the car is going.
MAX_SIDESLIP_RAD = np.radians(6.0)


@pytest.fixture(scope="module")
def tool():
    spec = importlib.util.spec_from_file_location("synth_stint_v2_under_test", TOOL)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module  # dataclasses look their module up by name
    try:
        spec.loader.exec_module(module)
        yield module
    finally:
        sys.modules.pop(spec.name, None)


@cache
def _bundled(path: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    """A bundled lap as (raw, enriched), read once for the whole module."""
    raw = read_csv_dataframe(path)
    return raw, enrich_dataframe(raw, car_spec_for("FBM"))


def _seconds(df: pd.DataFrame) -> np.ndarray:
    return df["time_ms"].to_numpy(dtype=float) / 1000.0


def _rate_of(values: np.ndarray, t: np.ndarray) -> np.ndarray:
    """Centred difference of ``values`` at the inner samples."""
    return (values[2:] - values[:-2]) / (t[2:] - t[:-2])


def _car_frame(df: pd.DataFrame, x: str, y: str) -> tuple[np.ndarray, np.ndarray]:
    """World vector ``(x, y)`` along the nose and to the right of the car.

    Written out from the LFS convention: at heading ``h`` the nose points
    along (-sin h, cos h) and the right side along (cos h, sin h).
    """
    h = df["heading"].to_numpy(dtype=float)
    vx, vy = df[x].to_numpy(dtype=float), df[y].to_numpy(dtype=float)
    return -vx * np.sin(h) + vy * np.cos(h), vx * np.cos(h) + vy * np.sin(h)


def _assert_motion_is_consistent(df: pd.DataFrame, *, rate_hz: int = 20) -> None:
    """Position, velocity, acceleration and heading describe one motion."""
    t = _seconds(df)
    # Truncation of a centred difference grows with the square of the step.
    scale = (20.0 / rate_hz) ** 2 if rate_hz < 20 else 1.0
    for axis in "xyz":
        pos, vel, acc = (
            df[f"{kind}_{axis}"].to_numpy(dtype=float) for kind in ("pos", "vel", "accel")
        )
        assert np.abs(_rate_of(pos, t) - vel[1:-1]).max() < VELOCITY_TOL * scale, axis
        assert np.abs(_rate_of(vel, t) - acc[1:-1]).max() < ACCELERATION_TOL * scale, axis
    heading = np.unwrap(df["heading"].to_numpy(dtype=float))
    yaw_rate = df["ang_vel_z"].to_numpy(dtype=float)
    assert np.abs(_rate_of(heading, t) - yaw_rate[1:-1]).max() < YAW_RATE_TOL * scale
    # The nose points where the car goes, give or take the attitude angle.
    v_long, v_lat = _car_frame(df, "vel_x", "vel_y")
    speed = np.hypot(df["vel_x"], df["vel_y"]).to_numpy()
    assert (v_long > np.cos(MAX_SIDESLIP_RAD) * speed).all()
    assert (np.abs(v_lat) < np.sin(MAX_SIDESLIP_RAD) * speed).all()
    # Turning right (heading falling) means accelerating to the right.
    _, a_lat = _car_frame(df, "accel_x", "accel_y")
    assert (a_lat[yaw_rate < -0.2] > 0.0).all() and (a_lat[yaw_rate > 0.2] < 0.0).all()


# ---------------------------------------------------------------------------
# The two laps in assets/
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("path", BUNDLED, ids=lambda p: p.stem[-5:])
def test_bundled_lap_is_a_small_capture_file_in_the_current_format(path):
    assert path.stat().st_size < LARGE_FILE_BYTES
    assert b"\r" not in path.read_bytes()
    raw, _ = _bundled(path)
    assert list(raw.columns) == list(SCHEMA_COLUMNS)
    preamble = read_preamble(path)
    assert preamble.schema_version == SCHEMA_VERSION
    meta = preamble.meta
    assert meta["kind"] == KIND_LAP and meta["complete"] is True
    assert (meta["car"], meta["track"]) == ("FBM", "BL1")
    assert meta["samples"] == len(raw)
    assert meta["lap_index"] == int(path.stem[-2:])
    assert 60_000 < meta["lap_time_ms"] < 100_000
    # One sample every 50 ms, and what the header says about them is true.
    steps = np.diff(raw["time_ms"].to_numpy())
    assert set(steps) == {50}
    assert meta["duration_s"] == pytest.approx(steps.sum() / 1000.0)
    assert (raw["car"] == "FBM").all() and (raw["ctx_track"] == "BL1").all()
    # LFS does not simulate these and sends zero; the fuel is a fraction.
    assert (raw[["eng_temp_c", "oil_temp_c", "oil_pressure_bar"]] == 0.0).all().all()
    assert raw["fuel"].between(0.0, 1.0).all() and raw["fuel"].is_monotonic_decreasing


@pytest.mark.parametrize("path", BUNDLED, ids=lambda p: p.stem[-5:])
def test_bundled_lap_position_velocity_acceleration_and_heading_agree(path):
    raw, _ = _bundled(path)
    _assert_motion_is_consistent(raw)
    # World axes: round a circuit each component points both ways, which
    # a velocity written in car axes (always "forwards") never does.
    for column in ("vel_x", "vel_y"):
        assert raw[column].min() < -20.0 and raw[column].max() > 20.0, column
    # Blackwood is driven clockwise: one full turn to the right per lap.
    heading = np.unwrap(raw["heading"].to_numpy(dtype=float))
    assert heading[-1] - heading[0] == pytest.approx(-2.0 * np.pi, abs=0.05)
    assert raw["heading"].between(-np.pi, np.pi).all()


@pytest.mark.parametrize("path", BUNDLED, ids=lambda p: p.stem[-5:])
def test_bundled_lap_wheels_are_in_outsim_order_and_car_axes(path):
    raw, rich = _bundled(path)
    spec = car_spec_for("FBM")
    a_long, a_lat = _car_frame(raw, "accel_x", "accel_y")
    loads = {w: raw[f"wheel_{w}_vertical_load_n"].to_numpy() for w in ("RL", "RR", "FL", "FR")}

    # X force = to the right of the car: the four add up to mass x lateral acceleration.
    side = sum(raw[f"wheel_{w}_x_force_n"].to_numpy() for w in loads)
    assert np.abs(side - spec.mass_kg * a_lat).max() < 5.0
    # Y force = forwards: it brakes the car when the brake is on.
    forward = sum(raw[f"wheel_{w}_y_force_n"].to_numpy() for w in loads)
    braking = raw["brake"].to_numpy() > 0.3
    assert braking.sum() > 50 and (forward[braking] < 0.0).all() and (a_long[braking] < -5.0).all()

    # The outside wheels carry the load: the left ones in a right-hander.
    left_minus_right = (loads["FL"] + loads["RL"]) - (loads["FR"] + loads["RR"])
    assert (left_minus_right[a_lat > 6.0] > 0.0).all()
    assert (left_minus_right[a_lat < -6.0] < 0.0).all()
    # ...and the front ones under braking.
    front_share = (loads["FL"] + loads["FR"]) / sum(loads.values())
    assert (front_share[braking] > spec.weight_dist_front).all()

    # The third and fourth wheels are the front ones: they steer.
    steer = raw["input_steer"].to_numpy()
    for wheel in ("FL", "FR"):
        assert np.corrcoef(raw[f"wheel_{wheel}_steer_rad"], steer)[0, 1] > 0.99
    for wheel in ("RL", "RR"):
        assert raw[f"wheel_{wheel}_steer_rad"].std() < 1e-9
    # The first and second are the rear ones: on this car they drive.
    flat_out = raw["throttle"].to_numpy() > 0.95
    assert flat_out.sum() > 200
    for wheel in ("RL", "RR"):
        assert (rich[f"wheel_{wheel}_tyre_long_force_n"][flat_out] > 0.0).all()
    for wheel in ("FL", "FR"):
        assert (rich[f"wheel_{wheel}_tyre_long_force_n"][flat_out] < 0.0).all()

    # The enrichment sees a car at its grip limit, not beyond it.
    assert rich["beta_deg"].abs().max() < 6.0
    for wheel in loads:
        assert 0.8 < rich[f"friction_use_{wheel}"].quantile(0.95) < 1.15


@pytest.mark.parametrize("path", BUNDLED, ids=lambda p: p.stem[-5:])
def test_bundled_lap_has_the_track_ruler_and_the_travelled_distance(path):
    raw, rich = _bundled(path)
    geometry = load_track_geometry(
        "BL1", path=REPO / "src" / "lfs_telemetry" / "data" / "racing_lines" / "BL1_racing.csv"
    )
    assert geometry is not None
    length = geometry.lap_length_m
    ruler = raw["indexed_distance_m"].to_numpy()
    driven = raw["current_lap_dist_m"].to_numpy()

    # The ruler is where the car is along the centre line of the track...
    assert ruler.min() >= 0.0 and ruler.max() < length
    off = (rich["track_s_m"].to_numpy() - ruler + 0.5 * length) % length - 0.5 * length
    assert np.abs(off).max() < 0.05
    # ...it restarts once, shortly before the lap ends, and its length is the table's.
    wraps = np.flatnonzero(np.diff(ruler) < -0.5 * length)
    assert wraps.size == 1 and wraps[0] > 0.98 * len(raw)
    assert lap_axis_from_frame(raw).track_length_m == pytest.approx(length, abs=0.5)

    # The driven distance grows with the ground speed from the timing line...
    t = _seconds(raw)
    ground = np.sqrt(raw["vel_x"] ** 2 + raw["vel_y"] ** 2 + raw["vel_z"] ** 2).to_numpy()
    covered = np.concatenate(([0.0], np.cumsum(0.5 * (ground[1:] + ground[:-1]) * np.diff(t))))
    assert np.abs((driven - driven[0]) - covered)[:-1].max() < 0.5
    assert 0.0 < driven[0] < 3.5
    # ...and restarts at the next crossing: the file ends one sample after it.
    assert 0.0 < driven[-1] < 3.5 < driven[-2]
    # The timing line of Blackwood lies about 7 m after the start of the ruler.
    assert ruler[0] - driven[0] == pytest.approx(7.2, abs=0.3)
    assert ruler[-1] - driven[-1] == pytest.approx(7.2, abs=0.3)
    # They are not the same measurement: the car does not drive the centre line.
    unwrapped = np.where(np.arange(len(raw)) > wraps[0], ruler + length, ruler)
    assert np.ptp((unwrapped - driven)[:-1]) > 1.0


def test_bundled_laps_follow_each_other():
    (first, _), (second, _) = _bundled(BUNDLED[0]), _bundled(BUNDLED[1])
    lap_ms = [read_preamble(path).meta["lap_time_ms"] for path in BUNDLED]
    assert lap_ms[0] != lap_ms[1]
    assert second["time_ms"].iloc[0] == first["time_ms"].iloc[-1] + 50
    assert second["fuel"].iloc[0] < first["fuel"].iloc[-1] + 1e-9
    # InSim as it stands at each sample: laps done and the last lap time
    # change on the row after the timing line.
    assert first["ctx_view_lap_count"].tolist() == [0] * (len(first) - 1) + [1]
    assert second["ctx_view_lap_count"].tolist() == [1] * (len(second) - 1) + [2]
    assert first["ctx_view_last_lap_ms"].iloc[:-1].isna().all()
    assert first["ctx_view_last_lap_ms"].iloc[-1] == lap_ms[0]
    assert (second["ctx_view_last_lap_ms"].iloc[:-1] == lap_ms[0]).all()
    assert second["ctx_view_last_lap_ms"].iloc[-1] == lap_ms[1]


@pytest.mark.skipif(
    sys.platform != "win32",
    reason=(
        "the bundled laps are generated on Windows; the generator draws its road "
        "noise in blocks whose length follows from a rounded duration, so another "
        "platform's maths library can shift the random stream by one sample"
    ),
)
def test_bundled_laps_are_what_the_generator_writes(tool, tmp_path):
    """The command in the tool's docstring reproduces the files in ``assets/``.

    Checked on one platform only (see the skip reason); the physical
    consistency of the bundled files is checked everywhere by the tests above.
    """
    assert tool.main(["BL1", "FBM", "--laps", "2", "--out", str(tmp_path)]) == 0
    hint = (
        "assets/ and the generator have drifted apart; if the generator or "
        "racing_lines/BL1_racing.csv changed on purpose, run "
        "`python tools/synth_stint_v2.py BL1 FBM --laps 2 --out assets`"
    )
    for path in BUNDLED:
        fresh = read_csv_dataframe(tmp_path / path.name)
        raw, _ = _bundled(path)
        assert read_preamble(tmp_path / path.name) == read_preamble(path), hint
        assert list(fresh.columns) == list(raw.columns) and len(fresh) == len(raw), hint
        for column in raw.columns:
            decimals = tool.decimals_of(column)
            if decimals is None:  # integers and text are written as they are
                assert fresh[column].equals(raw[column]), f"{column}: {hint}"
                continue
            # Another platform may round the last written digit the other way.
            np.testing.assert_allclose(
                fresh[column].to_numpy(dtype=float),
                raw[column].to_numpy(dtype=float),
                rtol=0.0,
                atol=1.5 * 10.0**-decimals,
                err_msg=f"{column}: {hint}",
            )


# ---------------------------------------------------------------------------
# The generator, on circuits made here
# ---------------------------------------------------------------------------


def _stadium(*, clockwise: bool) -> np.ndarray:
    """A 1 km stadium with a hill, as the points of a line to drive."""
    xyz = stadium_xyz(300.0, 60.0, 5.0)
    if clockwise:
        xyz = xyz[::-1].copy()
    xyz[:, 2] = 3.0 * np.sin(2.0 * np.pi * np.arange(len(xyz)) / len(xyz))
    return xyz


def _write_track_table(folder: Path, name: str = "XX1") -> Path:
    """A racing-line table as the project writes them, for a 100 m circle.

    The corridor is wider on the outside of the (anticlockwise) circle,
    so the reference line runs outside the centre line and a lap driven on
    it is longer than the ruler.
    """
    pth = build_pth(circle_xyz(100.0, 120), finish_node=25, drive_left=-2.0, drive_right=9.0)
    profile = compute_profile(parse_pth_bytes(pth, name))
    segments = segment_track(profile)
    line = compute_geometric_line(profile, segments)
    table = build_racing_table(profile, segments, line, compute_target_speed(profile))
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{name}_racing.csv"
    table.to_csv(path, index=False, lineterminator="\n")
    return path


@pytest.mark.parametrize("clockwise", [True, False], ids=["clockwise", "anticlockwise"])
def test_generated_lap_follows_lfs_conventions_either_way_round(tool, clockwise):
    spec = car_spec_for("FBM")
    line = tool.TrackLine(track="", xyz=_stadium(clockwise=clockwise))
    lap = tool.generate_lap(line, spec, car="FBM")
    df = lap.frame
    assert list(df.columns) == list(SCHEMA_COLUMNS)
    _assert_motion_is_consistent(df)
    # The heading is anticlockwise: it grows by a turn on an anticlockwise lap.
    heading = np.unwrap(df["heading"].to_numpy(dtype=float))
    turn = -2.0 * np.pi if clockwise else 2.0 * np.pi
    assert heading[-1] - heading[0] == pytest.approx(turn, abs=0.05)
    report = tool.check_lap(df, spec, line)
    assert report["ok"], report
    assert report["load_transfer_lat_share"] == pytest.approx(1.0, abs=0.05)


def test_line_without_a_track_table_gets_a_plain_ruler(tool):
    line = tool.TrackLine(track="", xyz=_stadium(clockwise=True))
    assert line.ruler_length_m is None
    df = tool.generate_lap(line, car_spec_for("FBM"), car="FBM").frame
    ruler = df["indexed_distance_m"].to_numpy()
    t = _seconds(df)
    # It is the distance along the line: it grows with the speed over the map...
    over_map = np.hypot(df["vel_x"], df["vel_y"]).to_numpy()
    covered = np.concatenate(([0.0], np.cumsum(0.5 * (over_map[1:] + over_map[:-1]) * np.diff(t))))
    assert np.abs((ruler - ruler[0]) - covered)[:-1].max() < 0.3
    assert (np.diff(ruler)[:-1] > 0.0).all()
    # ...and restarts with the lap, on the last row.
    assert ruler[-1] < 3.5 < ruler[-2]
    assert df["current_lap_dist_m"].iloc[-1] < 3.5


def test_track_table_gives_the_ruler_its_lap_length_and_the_timing_line(tool, tmp_path):
    table_path = _write_track_table(tmp_path)
    table = pd.read_csv(table_path)
    lap_length = float(table["lap_length_m"].iloc[0])
    line = tool.load_track_line("xx1", racing_lines_dir=tmp_path, timing_line_m=12.0)
    assert line.track == "XX1"
    assert line.ruler_length_m == pytest.approx(lap_length)
    assert lap_length == pytest.approx(2.0 * np.pi * 100.0, rel=1e-3)

    spec = car_spec_for("FBM")
    df = tool.generate_lap(line, spec, car="FBM").frame
    _assert_motion_is_consistent(df)
    ruler = df["indexed_distance_m"].to_numpy()
    # The ruler is the projection onto the centre line of the table...
    geometry = load_track_geometry("XX1", path=table_path)
    projected = geometry.lookup(df["pos_x"].to_numpy(), df["pos_y"].to_numpy())["track_s_m"]
    off = (projected - ruler + 0.5 * lap_length) % lap_length - 0.5 * lap_length
    assert np.abs(off).max() < 0.02
    # ...so it runs up to the lap length of the table, whatever the car,
    # on a line outside the centre line, has covered by then.
    assert lap_length - 3.5 < ruler.max() < lap_length
    assert df["current_lap_dist_m"].max() > lap_length + 5.0
    # The file is cut at the timing line, 12 m after the ruler restarts.
    past_line = (ruler - 12.0) % lap_length
    assert past_line[0] < 3.5 and past_line[-1] < 3.5
    assert (past_line[1:-1] > past_line[0]).all() and past_line[-2] > lap_length - 3.5
    assert df["current_lap_dist_m"].iloc[-1] < 3.5 < df["current_lap_dist_m"].iloc[-2]


def test_known_timing_line_and_closed_circuits_only(tool, tmp_path):
    bl1 = tool.load_track_line(
        "BL1", racing_lines_dir=REPO / "src" / "lfs_telemetry" / "data" / "racing_lines"
    )
    assert bl1.timing_line_m == pytest.approx(7.2)
    assert bl1.ruler_length_m == pytest.approx(3296.53, abs=0.01)
    assert (
        tool.load_track_line(
            "XX1", racing_lines_dir=_write_track_table(tmp_path).parent
        ).timing_line_m
        == 0.0
    )
    # An open path has no lap to drive.
    table = pd.read_csv(tmp_path / "XX1_racing.csv")
    table["lap_length_m"] = table["s_m"].iloc[-1]
    table.to_csv(tmp_path / "XX2_racing.csv", index=False)
    with pytest.raises(ValueError, match="open path"):
        tool.load_track_line("XX2", racing_lines_dir=tmp_path)


def test_sample_rate_and_seed(tool):
    spec = car_spec_for("FBM")
    line = tool.TrackLine(track="", xyz=_stadium(clockwise=True))
    slow = tool.generate_lap(line, spec, car="FBM", rate_hz=20)
    fast = tool.generate_lap(line, spec, car="FBM", rate_hz=100)
    assert set(np.diff(fast.frame["time_ms"])) == {10}
    _assert_motion_is_consistent(fast.frame, rate_hz=100)
    # The same drive sampled more often: same lap time, five times the rows.
    assert fast.lap_time_ms == slow.lap_time_ms
    assert len(fast.frame) == pytest.approx(5 * len(slow.frame), abs=5)
    assert fast.meta["samples"] == len(fast.frame)
    # Another seed or another lap of the stint is another drive.
    assert tool.generate_lap(line, spec, car="FBM", seed=7).lap_time_ms != slow.lap_time_ms
    assert tool.generate_lap(line, spec, car="FBM", lap_index=2).lap_time_ms != slow.lap_time_ms
    with pytest.raises(ValueError, match="rate_hz"):
        tool.generate_lap(line, spec, car="FBM", rate_hz=33)


def test_cli_writes_the_stint_and_writes_it_again_the_same(tool, tmp_path, capsys):
    tables = _write_track_table(tmp_path / "racing_lines").parent
    common = ["XX1", "fbm", "--laps", "2", "--racing-lines", str(tables)]
    assert tool.main([*common, "--out", str(tmp_path / "a")]) == 0
    assert "SELF-CHECK FAILED" not in capsys.readouterr().err
    assert tool.main([*common, "--out", str(tmp_path / "b"), "--no-validate"]) == 0
    assert tool.main([*common, "--out", str(tmp_path / "c"), "--seed", "7"]) == 0
    names = ["synthetic_XX1_FBM_lap01.csv", "synthetic_XX1_FBM_lap02.csv"]
    assert sorted(p.name for p in (tmp_path / "a").iterdir()) == names
    for name in names:
        first = (tmp_path / "a" / name).read_bytes()
        assert first == (tmp_path / "b" / name).read_bytes()
        assert first != (tmp_path / "c" / name).read_bytes()
        assert first.startswith(b"# lfs-telemetry telemetry schema=") and b"\r" not in first
        meta = read_preamble(tmp_path / "a" / name).meta
        assert meta["track"] == "XX1" and meta["car"] == "FBM" and meta["kind"] == KIND_LAP
    # The second lap goes on where the first one stopped.
    one, two = (read_csv_dataframe(tmp_path / "a" / name) for name in names)
    assert two["time_ms"].iloc[0] == one["time_ms"].iloc[-1] + 50


def test_cli_says_when_there_is_no_table_for_the_track(tool, tmp_path, capsys):
    assert tool.main(["ZZ9", "FBM", "--racing-lines", str(tmp_path), "--out", str(tmp_path)]) == 2
    assert "no racing-line table for ZZ9" in capsys.readouterr().err
    assert not list(tmp_path.glob("*.csv"))
