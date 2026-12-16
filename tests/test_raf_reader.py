"""Reader of LFS Replay Analyser Files (RAF version 2).

The files are built byte by byte from the published format
(``tests/raf_builders.py``). The tests check that

* the header and the data blocks are read at the official offsets, and a
  header whose sizes do not fit is refused with ``ValueError``;
* the wheels end up under the name of the corner they are on, the three
  force fields in the right columns, and the loads add up to the weight;
* the time base comes from the data, not from the header's update
  interval, and the lap lasts what the header's splits say;
* the table follows the conventions of a native OutSim capture
  (world-frame vectors, heading, pitch and roll senses, slip fraction,
  track code), so the enrichment gives the right car-frame channels;
* one RAF is one lap: the ruler wrapping inside the file does not cut it.

A real lap, when available, gets the same sanity checks (ERR-18).
"""

from __future__ import annotations

import logging
import math
import struct

import numpy as np
import pandas as pd
import pytest

from lfs_telemetry.telemetry.constants import GRAVITY
from lfs_telemetry.telemetry.derived import enrich_dataframe
from lfs_telemetry.telemetry.frames import car_to_world
from lfs_telemetry.telemetry.raf import (
    LAYOUT_OUTSIM,
    LAYOUT_PRINTED,
    parse_raf,
    parse_raf_header,
    raf_table,
    raf_to_lap_csvs,
    read_raf,
    split_into_laps,
)
from lfs_telemetry.telemetry.replay import SCHEMA_COLUMNS
from tests.raf_builders import (
    BLOCK_SIZE,
    HEADER_SIZE,
    LFS08_WHEEL_ORDER,
    WHEEL_POSITIONS,
    build_block,
    build_header,
    build_wheel,
    heading_vectors,
    real_raf,
    synthetic_lap,
)

# ---------------------------------------------------------------------------
# Header
# ---------------------------------------------------------------------------


def test_header_fields_are_read_at_the_official_offsets():
    head = parse_raf_header(
        build_header(
            num_blocks=3,
            short_track="BL1",
            track="Blackwood",
            config="GP TRACK",
            car="FBM",
            player="Tester",
            weather="Clear Day",
            lfs_version="0.8C",
            track_ruler_length_m=3296.5,
            num_splits=3,
            splits_ms=(28577, 63218, 87802, 0),
            mass_kg=600.0,
        )
    )
    assert head.raf_version == 2
    assert head.update_interval_ms == 10
    assert head.header_size == HEADER_SIZE
    assert head.block_size == BLOCK_SIZE
    assert head.wheel_block_size == 32
    assert head.wheel_block_offset == 64
    assert head.num_blocks == 3
    assert head.short_track_name == "BL1"
    assert head.track == "Blackwood"
    assert head.config == "GP TRACK"
    assert head.car == "FBM"
    assert head.player == "Tester"
    assert head.weather == "Clear Day"
    assert head.lfs_version == "0.8C"
    assert head.num_wheels == 4
    assert head.num_splits == 3
    assert head.splits_ms == (28577, 63218, 87802, 0)
    assert head.mass_kg == pytest.approx(600.0)
    assert head.sprung_mass_kg == pytest.approx(540.0)
    assert head.rear_antiroll_n_per_m == pytest.approx(20000.0)
    assert head.front_antiroll_n_per_m == pytest.approx(30000.0)
    assert head.final_drive == pytest.approx(3.5)
    assert head.num_gears == 5
    assert head.gear_ratios == pytest.approx((3.2, 2.1, 1.5, 1.2, 1.0))
    assert head.track_ruler_length_m == pytest.approx(3296.5)


def test_lap_time_is_the_last_split_the_header_counts():
    """ "number of splits: including lap time"."""
    three = parse_raf_header(
        build_header(num_blocks=1, num_splits=3, splits_ms=(28577, 63218, 87802, 0))
    )
    assert three.lap_time_ms == 87802
    one = parse_raf_header(build_header(num_blocks=1, num_splits=1, splits_ms=(61230, 0, 0, 0)))
    assert one.lap_time_ms == 61230
    none = parse_raf_header(build_header(num_blocks=1, num_splits=0, splits_ms=(0, 0, 0, 0)))
    assert none.lap_time_ms is None


def test_static_wheel_info_is_read_per_wheel():
    head = parse_raf_header(build_header(num_blocks=1))
    assert len(head.static_wheels) == 4
    for wheel, name in zip(head.static_wheels, LFS08_WHEEL_ORDER, strict=True):
        x, y, z = WHEEL_POSITIONS[name]
        assert (wheel.x_m, wheel.y_m, wheel.z_m) == pytest.approx((x, y, z))
        assert wheel.radius_m == pytest.approx(0.28)
        assert wheel.width_m == pytest.approx(0.20)
        assert wheel.max_deflect_m == pytest.approx(0.08)
        assert wheel.tyre_type == 5
        assert wheel.spring_n_per_m == pytest.approx(30000.0)
        assert wheel.damping_bump_ns_per_m == pytest.approx(2600.0)
        assert wheel.damping_rebound_ns_per_m == pytest.approx(3800.0)
        assert wheel.max_brake_torque_nm == pytest.approx(600.0)


def test_rejects_non_raf():
    with pytest.raises(ValueError, match="LFSRAF"):
        parse_raf_header(b"\x00" * HEADER_SIZE)


def test_rejects_truncated_header():
    with pytest.raises(ValueError, match="truncated"):
        parse_raf_header(build_header(num_blocks=1)[:500])


def test_rejects_future_version():
    with pytest.raises(ValueError, match="version"):
        parse_raf_header(build_header(num_blocks=1, raf_version=3))


@pytest.mark.parametrize(
    ("overrides", "message"),
    [
        ({"block_size": BLOCK_SIZE - 8}, "block_size"),
        ({"header_size": 512}, "header size"),
        ({"wheel_block_offset": 40}, "wheel block offset"),
        ({"wheel_block_size": 16}, "wheel block size"),
        ({"wheel_block_size": 0}, "wheel block size"),
        ({"num_wheels": 5}, "wheels"),
    ],
)
def test_sizes_that_do_not_fit_are_a_value_error(tmp_path, overrides, message):
    """A corrupt header must never surface as struct.error or IndexError."""
    blob = build_header(num_blocks=2, **overrides) + build_block() * 2
    with pytest.raises(ValueError, match=message):
        parse_raf_header(blob)
    path = tmp_path / "bad.raf"
    path.write_bytes(blob)
    with pytest.raises(ValueError, match=message):
        read_raf(path)
    with pytest.raises(ValueError, match=message):
        raf_to_lap_csvs(path, out_dir=tmp_path / "out")


def test_larger_sizes_than_version_2_are_followed(tmp_path):
    """ "The above numbers may be increased with no change to the RAF version"."""
    header = build_header(
        num_blocks=2,
        header_size=1100,
        block_size=260,
        wheel_block_size=40,
        wheel_block_offset=80,
    )
    blocks = b"".join(
        build_block(
            speed_ms=30.0 + i,
            block_size=260,
            wheel_block_offset=80,
            wheels=tuple(build_wheel(vertical_load=1000.0 + 100 * s, size=40) for s in range(4)),
        )
        for i in range(2)
    )
    path = tmp_path / "grown.raf"
    path.write_bytes(header + blocks)

    raf = read_raf(path)
    table = raf_table(raf)

    assert raf.num_blocks == 2
    assert table["speed_ms"].tolist() == pytest.approx([30.0, 31.0])
    # File order is FL, FR, RL, RR: slots 0..3 carry 1000, 1100, 1200, 1300 N.
    assert table["wheel_FL_vertical_load_n"].iloc[0] == pytest.approx(1000.0)
    assert table["wheel_RR_vertical_load_n"].iloc[0] == pytest.approx(1300.0)


def test_a_file_cut_short_is_read_as_far_as_it_goes(tmp_path, caplog):
    path = tmp_path / "cut.raf"
    blocks = build_block() * 5
    path.write_bytes(build_header(num_blocks=9) + blocks[: 4 * BLOCK_SIZE + 50])

    with caplog.at_level(logging.WARNING):
        raf = read_raf(path)

    assert raf.num_blocks == 4
    assert any("cut short" in message for message in raf.warnings)
    assert "cut short" in caplog.text


# ---------------------------------------------------------------------------
# Data blocks
# ---------------------------------------------------------------------------


def test_block_fields_are_read_at_the_official_offsets(tmp_path):
    right, forward = heading_vectors(0.5)
    wheels = tuple(
        build_wheel(
            susp_deflect=0.01 * (slot + 1),
            steer=0.1 * (slot + 1),
            x_force=100.0 * (slot + 1),
            y_force=-10.0 * (slot + 1),
            vertical_load=2000.0 + slot,
            ang_vel=90.0 + slot,
            lean=0.02 * (slot + 1),
            air_temp=20 + slot,
            slip_fraction=51 * (slot + 1),
        )
        for slot in range(4)
    )
    block = build_block(
        throttle=0.75,
        brake=0.25,
        input_steer=-0.125,
        clutch=0.5,
        handbrake=1.0,
        gear=4,
        speed_ms=42.5,
        car_distance_m=123.5,
        pos_m=(12.5, -3.25, 7.75),
        engine_rads=2.0 * math.pi * 100.0,
        index_distance_m=130.5,
        right=right,
        forward=forward,
        wheels=wheels,
    )
    path = tmp_path / "one.raf"
    path.write_bytes(build_header(num_blocks=2, car="FBM", mass_kg=816.0) + block * 2)

    header, table = parse_raf(path)

    assert header.car == "FBM"
    assert list(table.columns) == list(SCHEMA_COLUMNS)
    row = table.iloc[0]
    assert row["throttle"] == pytest.approx(0.75)
    assert row["input_throttle"] == pytest.approx(0.75)
    assert row["brake"] == pytest.approx(0.25)
    assert row["input_brake"] == pytest.approx(0.25)
    assert row["input_steer"] == pytest.approx(-0.125)
    assert row["clutch"] == pytest.approx(0.5)
    assert row["input_clutch"] == pytest.approx(0.5)
    assert row["input_handbrake"] == pytest.approx(1.0)
    assert row["gear"] == 4
    assert row["speed_ms"] == pytest.approx(42.5)
    assert row["rpm"] == pytest.approx(6000.0)
    assert row["engine_ang_vel_rads"] == pytest.approx(2.0 * math.pi * 100.0)
    assert (row["pos_x"], row["pos_y"], row["pos_z"]) == pytest.approx((12.5, -3.25, 7.75))
    assert row["indexed_distance_m"] == pytest.approx(130.5)
    assert row["current_lap_dist_m"] == pytest.approx(0.0), "the lap starts with the file"
    assert row["heading"] == pytest.approx(0.5, abs=1e-4)
    assert row["car"] == "FBM"
    assert row["ctx_view_car"] == "FBM"
    assert row["ctx_lfs_version"] == "0.8C"
    # Per wheel, in file order FL, FR, RL, RR (slots 0..3).
    for slot, corner in enumerate(LFS08_WHEEL_ORDER):
        prefix = f"wheel_{corner}_"
        assert row[prefix + "susp_deflect_m"] == pytest.approx(0.01 * (slot + 1))
        assert row[prefix + "steer_rad"] == pytest.approx(0.1 * (slot + 1))
        assert row[prefix + "x_force_n"] == pytest.approx(100.0 * (slot + 1))
        assert row[prefix + "y_force_n"] == pytest.approx(-10.0 * (slot + 1))
        assert row[prefix + "vertical_load_n"] == pytest.approx(2000.0 + slot)
        assert row[prefix + "ang_vel_rads"] == pytest.approx(90.0 + slot)
        assert row[prefix + "lean_rel_road_rad"] == pytest.approx(0.02 * (slot + 1))
        assert row[prefix + "air_temp_c"] == 20 + slot
        assert row[prefix + "slip_fraction"] == pytest.approx(0.2 * (slot + 1))
    # What a RAF does not have stays empty instead of being invented.
    for column in ("fuel", "steer_torque_nm", "wheel_FL_slip_ratio", "wheel_FL_touching"):
        assert math.isnan(row[column])


def test_force_fields_follow_the_order_of_the_rows_not_the_printed_offsets(tmp_path):
    """X force at +8, Y force at +12, vertical load at +16 (struct OutSimWheel).

    The format page prints 12, 16 and 8 next to those rows; the reader used
    to follow the numbers and took the lateral force for the load.
    """
    wheel = bytearray(32)
    struct.pack_into("<f", wheel, 8, 111.0)  # X force: force right
    struct.pack_into("<f", wheel, 12, 222.0)  # Y force: force forward
    struct.pack_into("<f", wheel, 16, 2452.0)  # vertical load
    path = tmp_path / "forces.raf"
    path.write_bytes(
        build_header(num_blocks=2, mass_kg=1000.0) + build_block(wheels=(bytes(wheel),) * 4) * 2
    )

    raf = read_raf(path)
    table = raf_table(raf)

    assert raf.wheel_layout == LAYOUT_OUTSIM
    for corner in ("RL", "RR", "FL", "FR"):
        assert table[f"wheel_{corner}_x_force_n"].iloc[0] == pytest.approx(111.0)
        assert table[f"wheel_{corner}_y_force_n"].iloc[0] == pytest.approx(222.0)
        assert table[f"wheel_{corner}_vertical_load_n"].iloc[0] == pytest.approx(2452.0)


def test_a_file_with_the_printed_offsets_is_recognised_by_the_weight(tmp_path, caplog):
    """Vertical load at +8: only that reading adds up to the car's weight."""
    lap = synthetic_lap(layout="load_x_y", lap_time_s=4.0)
    path = lap.write(tmp_path / "printed.raf")

    with caplog.at_level(logging.WARNING):
        raf = read_raf(path)
    table = raf_table(raf)

    assert raf.wheel_layout == LAYOUT_PRINTED
    assert "order printed" in caplog.text
    total = sum(table[f"wheel_{c}_vertical_load_n"] for c in ("RL", "RR", "FL", "FR"))
    assert total.median() == pytest.approx(lap.mass_kg * GRAVITY, rel=1e-3)
    assert table["wheel_FL_vertical_load_n"].to_numpy() == pytest.approx(
        lap.truth["load_FL"], rel=1e-5
    )


def test_loads_that_fit_neither_layout_are_reported(tmp_path):
    wheels = tuple(build_wheel(vertical_load=100.0, x_force=5.0, y_force=5.0) for _ in range(4))
    path = tmp_path / "odd.raf"
    path.write_bytes(build_header(num_blocks=3, mass_kg=1000.0) + build_block(wheels=wheels) * 3)

    raf = read_raf(path)

    assert raf.wheel_layout == LAYOUT_OUTSIM, "the layout LFS 0.8 writes is kept"
    assert any("times the weight" in message for message in raf.warnings)


# ---------------------------------------------------------------------------
# Wheels: named after where they are
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "file_order",
    [("FL", "FR", "RL", "RR"), ("RL", "RR", "FL", "FR"), ("RR", "FL", "RL", "FR")],
)
def test_wheels_are_named_after_their_static_position(tmp_path, file_order):
    lap = synthetic_lap(wheel_order=file_order, lap_time_s=4.0)
    path = lap.write(tmp_path / "wheels.raf")

    raf = read_raf(path)
    table = raf_table(raf)

    assert raf.wheel_slots == {name: file_order.index(name) for name in file_order}
    for corner in ("RL", "RR", "FL", "FR"):
        assert table[f"wheel_{corner}_vertical_load_n"].to_numpy() == pytest.approx(
            lap.truth[f"load_{corner}"], rel=1e-5
        )
    # The steered wheels are at the front, the right-hander loads the left.
    assert table["wheel_FL_steer_rad"].abs().min() > 0.01
    assert table["wheel_FR_steer_rad"].abs().min() > 0.01
    assert (table["wheel_RL_steer_rad"] == 0).all()
    assert (table["wheel_RR_steer_rad"] == 0).all()
    assert table["wheel_FL_vertical_load_n"].mean() > table["wheel_FR_vertical_load_n"].mean()
    assert table["wheel_FL_slip_fraction"].iloc[0] == pytest.approx(1.0)  # byte 255
    assert table["wheel_FR_slip_fraction"].iloc[0] == pytest.approx(0.2)  # byte 51


def test_vertical_loads_add_up_to_the_weight_of_the_car(tmp_path):
    lap = synthetic_lap(lap_time_s=6.0)
    raf = read_raf(lap.write(tmp_path / "lap.raf"))
    table = raf_table(raf)

    total = sum(table[f"wheel_{c}_vertical_load_n"] for c in ("RL", "RR", "FL", "FR"))
    ratio = float(total.median()) / (lap.mass_kg * GRAVITY)

    assert 0.6 <= ratio <= 1.6
    assert ratio == pytest.approx(1.0, abs=1e-3)
    assert not raf.warnings


def test_wheels_that_cannot_be_told_apart_are_not_imported(tmp_path, caplog):
    """No static positions: better no wheel channels than mislabelled ones."""
    zeros = dict.fromkeys(("FL", "FR", "RL", "RR"), (0.0, 0.0, 0.0))
    lap = synthetic_lap(lap_time_s=4.0, wheel_positions=zeros)
    path = lap.write(tmp_path / "nowheels.raf")

    with caplog.at_level(logging.WARNING):
        raf = read_raf(path)
    table = raf_table(raf)

    assert raf.wheel_slots is None
    assert "wheel channels are not imported" in caplog.text
    assert table["wheel_FL_vertical_load_n"].isna().all()
    assert table["speed_ms"].notna().all(), "the rest of the lap is still imported"


def test_a_vehicle_without_four_wheels_keeps_its_other_channels(tmp_path, caplog):
    """A trike has no RL / RR / FL / FR: nothing is forced into those names."""
    wheels = tuple(build_wheel(vertical_load=2500.0 + 100 * slot) for slot in range(3))
    path = tmp_path / "trike.raf"
    path.write_bytes(
        build_header(num_blocks=4, num_wheels=3, wheel_order=("FL", "RL", "RR"), mass_kg=800.0)
        + build_block(speed_ms=21.0, wheels=wheels) * 4
    )

    with caplog.at_level(logging.WARNING):
        raf = read_raf(path)
    table = raf_table(raf)

    assert raf.header.num_wheels == 3
    assert raf.wheel_slots is None
    assert "3 wheels" in caplog.text
    assert raf.blocks["wheels"]["vertical_load"].shape == (4, 3), "still decoded, not named"
    assert table["wheel_FL_vertical_load_n"].isna().all()
    assert table["speed_ms"].tolist() == pytest.approx([21.0] * 4)


# ---------------------------------------------------------------------------
# Time base
# ---------------------------------------------------------------------------


def test_time_base_comes_from_the_data_when_the_header_says_10_ms(tmp_path):
    """LFS 0.8 writes one block per millisecond and still says 10 in the header."""
    lap = synthetic_lap(block_ms=1.0, header_interval_ms=10, lap_time_s=8.0)
    raf = read_raf(lap.write(tmp_path / "lfs08.raf"))
    table = raf_table(raf)

    assert raf.header.update_interval_ms == 10
    assert raf.block_interval_ms == pytest.approx(1.0)
    assert raf.time_base == "lap_time"
    assert raf.duration_ms == pytest.approx(lap.lap_time_ms), "the header's lap time"
    assert raf.complete
    assert table["time_ms"].iloc[0] == 0
    assert table["time_ms"].diff().dropna().eq(1).all()
    assert table["time_ms"].iloc[-1] == lap.lap_time_ms - 1


def test_time_base_of_a_100_hz_file_is_the_header_interval(tmp_path):
    lap = synthetic_lap(block_ms=10.0, header_interval_ms=10, lap_time_s=8.0)
    raf = read_raf(lap.write(tmp_path / "old.raf"))

    assert raf.block_interval_ms == pytest.approx(10.0)
    assert raf.time_base == "header"
    assert raf.num_blocks == 800
    assert raf.duration_ms == pytest.approx(lap.lap_time_ms)
    assert raf.complete


def test_time_base_of_a_cut_file_is_measured(tmp_path):
    """Neither the header interval nor lap time / blocks fits: measure it."""
    lap = synthetic_lap(block_ms=1.0, header_interval_ms=10, lap_time_s=8.0, blocks_written=3000)
    raf = read_raf(lap.write(tmp_path / "cut.raf"))

    assert raf.num_blocks == 3000
    assert raf.block_interval_ms == pytest.approx(1.0)
    assert raf.time_base == "kinematics"
    assert raf.duration_ms == pytest.approx(3000.0)
    assert not raf.complete


def test_time_base_without_lap_time_or_motion_falls_back_to_the_header(tmp_path):
    path = tmp_path / "still.raf"
    path.write_bytes(
        build_header(num_blocks=3, update_interval_ms=100, num_splits=0, splits_ms=(0, 0, 0, 0))
        + build_block(speed_ms=0.0) * 3
    )

    raf = read_raf(path)

    assert raf.block_interval_ms == pytest.approx(100.0)
    assert raf.time_base == "header"
    assert raf_table(raf)["time_ms"].tolist() == [0, 100, 200]


# ---------------------------------------------------------------------------
# Conventions of the table
# ---------------------------------------------------------------------------


@pytest.fixture(scope="module")
def lap_and_table(tmp_path_factory):
    lap = synthetic_lap(lap_time_s=10.0)
    path = lap.write(tmp_path_factory.mktemp("raf") / "lap.raf")
    return lap, raf_table(read_raf(path))


def test_acceleration_and_velocity_are_world_frame_vectors(lap_and_table):
    """As OutSim gives them: the enrichment rotates them back by the heading."""
    lap, table = lap_and_table
    truth = lap.truth
    quantum = GRAVITY / 20.0  # the G bytes are in steps of 0.05 g

    accel_x, accel_y = car_to_world(truth["a_long"], truth["a_lat"], truth["heading"])
    vel_x, vel_y = car_to_world(truth["speed"], 0.0, truth["heading"])
    assert table["accel_x"].to_numpy() == pytest.approx(accel_x, abs=0.75 * quantum)
    assert table["accel_y"].to_numpy() == pytest.approx(accel_y, abs=0.75 * quantum)
    assert table["vel_x"].to_numpy()[1:-1] == pytest.approx(vel_x[1:-1], abs=0.05)
    assert table["vel_y"].to_numpy()[1:-1] == pytest.approx(vel_y[1:-1], abs=0.05)
    assert table["vel_z"].abs().max() < 1e-6

    rich = enrich_dataframe(table)
    assert rich["accel_long_mps2"].to_numpy() == pytest.approx(truth["a_long"], abs=0.55 * quantum)
    assert rich["accel_lat_mps2"].to_numpy() == pytest.approx(truth["a_lat"], abs=0.55 * quantum)
    assert rich["vel_long_mps"].to_numpy()[1:-1] == pytest.approx(truth["speed"][1:-1], abs=0.05)
    assert np.abs(rich["vel_lat_mps"].to_numpy()[1:-1]).max() < 0.05
    assert rich["ground_speed_ms"].to_numpy()[1:-1] == pytest.approx(truth["speed"][1:-1], abs=0.05)
    # A right-hander: lateral acceleration to the right is positive.
    assert rich["accel_lat_mps2"].min() > 0


def test_level_car_acceleration_is_frames_car_to_world(tmp_path):
    """On a level road the conversion is exactly ``frames.car_to_world``."""
    heading = 0.8
    right, forward = heading_vectors(heading)
    path = tmp_path / "level.raf"
    path.write_bytes(
        build_header(num_blocks=2)
        + build_block(lat_g20=12, fwd_g20=-30, up_g20=20, right=right, forward=forward) * 2
    )

    table = raf_table(read_raf(path))

    x, y = car_to_world(-30 / 20 * GRAVITY, 12 / 20 * GRAVITY, heading)
    assert table["accel_x"].iloc[0] == pytest.approx(float(x), abs=2e-3)
    assert table["accel_y"].iloc[0] == pytest.approx(float(y), abs=2e-3)
    assert table["accel_z"].iloc[0] == pytest.approx(0.0, abs=2e-3), "1 g upwards is the weight"


def test_gravity_on_a_slope_is_not_reported_as_acceleration(tmp_path):
    """Constant speed up a 10 % slope: the G bytes show the slope, OutSim would not."""
    sin_t = 0.1
    cos_t = math.sqrt(1.0 - sin_t**2)
    blocks = b"".join(
        build_block(
            lat_g20=0,
            fwd_g20=2,  # 0.1 g "forwards": gravity along the slope
            up_g20=20,
            speed_ms=30.0,
            pos_m=(0.0, 30.0 * cos_t * 0.01 * i, 30.0 * sin_t * 0.01 * i),
            right=(1.0, 0.0, 0.0),
            forward=(0.0, cos_t, sin_t),
        )
        for i in range(20)
    )
    path = tmp_path / "slope.raf"
    path.write_bytes(build_header(num_blocks=20, num_splits=0, splits_ms=(0, 0, 0, 0)) + blocks)

    table = raf_table(read_raf(path))

    assert table["pitch"].iloc[0] == pytest.approx(math.asin(sin_t), abs=1e-4)
    assert table["accel_y"].abs().max() < 0.06, "not the 0.98 m/s2 of the slope"
    assert table["accel_z"].abs().max() < 0.06
    assert table["vel_z"].iloc[5] == pytest.approx(3.0, abs=0.01)


def test_heading_yaw_rate_and_distances_follow_outsim(lap_and_table):
    lap, table = lap_and_table
    truth = lap.truth

    # Heading: anticlockwise from +Y, as atan2(-FX, FY).
    assert np.cos(table["heading"]).to_numpy() == pytest.approx(np.cos(truth["heading"]), abs=1e-4)
    assert np.sin(table["heading"]).to_numpy() == pytest.approx(np.sin(truth["heading"]), abs=1e-4)
    # World-frame angular velocity: a right-hander turns clockwise (negative).
    assert table["ang_vel_z"].to_numpy()[1:-1] == pytest.approx(truth["yaw_rate"][1:-1], abs=0.02)
    assert table["ang_vel_x"].abs().max() < 1e-6
    assert table["ang_vel_y"].abs().max() < 1e-6
    assert table["pitch"].abs().max() < 1e-6
    assert table["roll"].abs().max() < 1e-6
    # Ruler position and distance travelled.
    assert table["indexed_distance_m"].to_numpy() == pytest.approx(truth["ruler"], abs=1e-3)
    assert table["current_lap_dist_m"].to_numpy() == pytest.approx(truth["travelled"], abs=1e-3)
    assert table["current_lap_dist_m"].iloc[0] == 0.0
    assert (table["ctx_track"] == "BL1").all(), "the track code, not 'Blackwood'"


def test_pitch_and_roll_have_the_outsim_senses(tmp_path):
    """Pitch + = nose up; roll + = right side down (OutSim, see ``frames``)."""
    nose_up = build_block(forward=(0.0, math.cos(0.1), math.sin(0.1)))
    right_down = build_block(right=(math.cos(0.2), 0.0, -math.sin(0.2)))
    path = tmp_path / "attitude.raf"
    path.write_bytes(build_header(num_blocks=2) + nose_up + right_down)

    table = raf_table(read_raf(path))

    assert table["pitch"].iloc[0] == pytest.approx(0.1, abs=1e-4)
    assert table["roll"].iloc[0] == pytest.approx(0.0, abs=1e-4)
    assert table["roll"].iloc[1] == pytest.approx(0.2, abs=1e-4)
    assert table["pitch"].iloc[1] == pytest.approx(0.0, abs=1e-4)


def test_slip_fraction_is_between_0_and_1(lap_and_table):
    _lap, table = lap_and_table
    for corner in ("RL", "RR", "FL", "FR"):
        values = table[f"wheel_{corner}_slip_fraction"]
        assert values.between(0.0, 1.0).all()
    assert table["wheel_FL_slip_fraction"].max() == pytest.approx(1.0)


# ---------------------------------------------------------------------------
# One RAF is one lap
# ---------------------------------------------------------------------------


def test_the_ruler_wrapping_inside_the_file_does_not_cut_the_lap(tmp_path):
    """The ruler starts a few metres before the finish line, where the file starts."""
    lap = synthetic_lap(lap_time_s=8.0, finish_ruler_m=7.0)
    path = lap.write(tmp_path / "lap.raf")

    raf = read_raf(path)
    header, table = parse_raf(path)
    laps = split_into_laps(header, table)

    ruler = table["indexed_distance_m"].to_numpy()
    assert ruler[0] == pytest.approx(7.0, abs=1e-3)
    wraps = np.diff(ruler) < -0.5 * lap.ruler_m
    assert wraps.sum() == 1, "the ruler wraps once, 7 m before the end of the lap"
    assert len(laps) == 1
    assert len(laps[0]) == lap.num_blocks == 8000
    assert raf.complete
    assert raf.covered_m == pytest.approx(lap.ruler_m, abs=0.1)


def test_raf_to_lap_csvs_writes_one_loadable_lap(tmp_path):
    from lfs_telemetry.telemetry import LapTelemetry

    lap = synthetic_lap(lap_time_s=5.0, player="[TEAM] Ana B", car="LX4")
    path = lap.write(tmp_path / "ana.raf")

    written = raf_to_lap_csvs(path)

    assert [p.name for p in written] == ["raf_TEAM__Ana_B_BL1_LX4_lap01.csv"]
    assert written[0].parent == tmp_path / "ana_raf_laps"
    lines = written[0].read_text(encoding="utf-8").splitlines()
    assert lines[0].startswith("# lfs-telemetry telemetry schema=")
    header_row = next(i for i, line in enumerate(lines) if not line.startswith("#"))
    assert lines[header_row].split(",") == list(SCHEMA_COLUMNS)
    assert len(lines) - header_row - 1 == lap.num_blocks // 10, "100 samples per second"

    loaded = LapTelemetry.from_csv(written[0])
    assert len(loaded.raw) == lap.num_blocks // 10
    assert loaded.summary["car"] == "LX4"
    assert loaded.summary["track"] == "BL1"
    rich = loaded.enriched
    assert len(rich) == len(loaded.raw)
    assert rich["accel_lat_mps2"].mean() == pytest.approx(lap.truth["a_lat"].mean(), abs=0.2)
    assert rich["load_total_n"].median() == pytest.approx(lap.mass_kg * GRAVITY, rel=1e-3)


def test_a_file_that_stops_early_is_skipped_unless_asked(tmp_path):
    lap = synthetic_lap(lap_time_s=8.0, blocks_written=2000)  # a quarter of the lap
    path = lap.write(tmp_path / "early.raf")

    assert raf_to_lap_csvs(path, out_dir=tmp_path / "a") == []
    assert not (tmp_path / "a").exists(), "nothing to write, no folder left behind"

    kept = raf_to_lap_csvs(path, out_dir=tmp_path / "b", skip_outlap=False)
    assert len(kept) == 1
    assert len(pd.read_csv(kept[0], comment="#")) == 200

    lenient = raf_to_lap_csvs(path, out_dir=tmp_path / "c", min_lap_distance_frac=0.2)
    assert len(lenient) == 1


def test_a_file_with_too_few_samples_is_skipped(tmp_path):
    lap = synthetic_lap(lap_time_s=8.0, blocks_written=500)  # 50 samples at 100 Hz
    path = lap.write(tmp_path / "tiny.raf")

    assert raf_to_lap_csvs(path, out_dir=tmp_path / "a", skip_outlap=False) == []
    assert (
        len(
            raf_to_lap_csvs(path, out_dir=tmp_path / "b", skip_outlap=False, min_samples_per_lap=10)
        )
        == 1
    )


# ---------------------------------------------------------------------------
# A real lap, when there is one
# ---------------------------------------------------------------------------


def test_real_lap_sanity():
    """LX4 at Blackwood, LFS 0.8C8: the checks the import got wrong before."""
    raf = read_raf(real_raf())
    header = raf.header
    table = raf_table(raf)

    # Duration equals the header's splits; the blocks are 1 ms apart.
    assert header.lap_time_ms is not None
    assert raf.duration_ms == pytest.approx(header.lap_time_ms, abs=2.0)
    assert raf.complete
    assert header.update_interval_ms == 10
    assert raf.block_interval_ms == pytest.approx(1.0)
    assert raf.covered_m == pytest.approx(header.track_ruler_length_m, rel=0.01)

    # Wheel loads add up to about the weight; nothing is negative for long.
    weight = header.mass_kg * GRAVITY
    total = sum(table[f"wheel_{c}_vertical_load_n"] for c in ("RL", "RR", "FL", "FR"))
    assert 0.6 <= total.median() / weight <= 1.6
    assert total.median() / weight == pytest.approx(1.0, abs=0.05)

    # The steered wheels are the front ones and follow the steering input.
    assert table["wheel_FL_steer_rad"].std() > 0.01
    assert table["wheel_FR_steer_rad"].std() > 0.01
    assert table["wheel_RL_steer_rad"].std() < 1e-3
    assert table["wheel_RR_steer_rad"].std() < 1e-3
    assert np.corrcoef(table["wheel_FL_steer_rad"], table["input_steer"])[0, 1] > 0.99

    # Conventions: forces and accelerations agree in the car frame.
    rich = enrich_dataframe(table)
    lateral_force = sum(table[f"wheel_{c}_x_force_n"] for c in ("RL", "RR", "FL", "FR"))
    forward_force = sum(table[f"wheel_{c}_y_force_n"] for c in ("RL", "RR", "FL", "FR"))
    assert np.corrcoef(rich["accel_lat_mps2"], lateral_force)[0, 1] > 0.99
    assert np.corrcoef(rich["accel_long_mps2"], forward_force)[0, 1] > 0.95
    assert rich["ground_speed_ms"].to_numpy()[1:-1] == pytest.approx(
        table["speed_ms"].to_numpy()[1:-1], rel=0.01
    )
    assert abs(table["accel_z"].mean()) < 0.2, "gravity removed"
    assert table["wheel_FL_slip_fraction"].max() <= 1.0
    assert (table["ctx_track"] == header.short_track_name).all()
