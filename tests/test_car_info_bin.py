"""Parser of the ``CAR_info.bin`` LFS exports from its garage (ERR-28).

The files are built from the published layout (``tests/car_data_builders``).
"""

from __future__ import annotations

import pytest

from lfs_telemetry.telemetry.car_info_bin import FILE_VERSION, parse_car_info_bin
from tests.car_data_builders import CAR_INFO_SIZE, build_car_info_bin


def _parse(tmp_path, **fields):
    path = tmp_path / "XFG_CAR_info.bin"
    path.write_bytes(build_car_info_bin(**fields))
    return parse_car_info_bin(path)


def test_fields_are_read_at_the_official_offsets(tmp_path):
    info = _parse(
        tmp_path,
        short_name="FBM",
        passengers=0b00011,
        mass_kg=547.5,
        wheelbase_m=2.59,
        drive=1,
        fuel_l=42.0,
        track_front_m=1.42,
        track_rear_m=1.36,
    )

    assert info.file_version == 1
    assert info.short_name == "FBM"
    assert info.passengers == 3, "bit flags: driver and front passenger"
    assert info.mass_kg == pytest.approx(547.5)
    assert info.wheelbase_m == pytest.approx(2.59)
    assert info.fuel_capacity_l == pytest.approx(42.0)
    assert info.drive == "RWD"
    assert info.forward_gears == 5
    assert info.gear_ratios == pytest.approx((3.3, 3.2, 2.0, 1.4, 1.1, 0.9))
    assert info.final_drive == pytest.approx(4.1)
    assert info.max_torque_nm == pytest.approx(150.0)
    assert info.max_power_kw == pytest.approx(86.0)
    assert info.brake_balance_front == pytest.approx(0.72)
    # Wheels: rear then front, left then right.
    assert [w.name for w in info.wheels] == ["RL", "RR", "FL", "FR"]
    assert info.wheels[0].contact_x_m == pytest.approx(-0.68)
    assert info.wheels[1].contact_x_m == pytest.approx(0.68)
    assert info.wheels[2].contact_y_m == pytest.approx(1.30)
    assert info.wheels[0].contact_y_m == pytest.approx(-1.12)
    assert info.wheels[3].spring_const == pytest.approx(40000.0)
    assert info.wheels[3].tyre_pressure_kpa == pytest.approx(190.0)
    assert info.track_front_m == pytest.approx(1.42)
    assert info.track_rear_m == pytest.approx(1.36)


def test_cg_height_is_measured_from_the_wheels_not_from_sea_level(tmp_path):
    """The world position of the CoG is where the car stood, not its height.

    The same car exported at two places must give the same height; it used
    to give the altitude of the place (7.76 m on Blackwood's start line).
    """
    at_blackwood = _parse(tmp_path, cg_world=(-41.5, 310.25, 7.76))
    on_a_hill = _parse(tmp_path, cg_world=(900.0, -120.0, 100.0))

    assert at_blackwood.cg_z_m == pytest.approx(7.76, abs=1e-4)
    assert on_a_hill.cg_z_m == pytest.approx(100.0, abs=1e-4)
    for info in (at_blackwood, on_a_hill):
        # 0.32 m above the reference point, which is 0.15 m above the ground.
        assert info.cg_height_m == pytest.approx(0.47, abs=1e-6)
        assert info.to_car_spec_kwargs()["cg_height_m"] == pytest.approx(0.47, abs=1e-6)


def test_cg_height_follows_the_contact_patches(tmp_path):
    low = _parse(tmp_path, cg_local=(0.0, 0.3, 0.20), contact_z=-0.08)
    assert low.cg_height_m == pytest.approx(0.28, abs=1e-6)


@pytest.mark.parametrize("stored", [0.59, 0.41])
def test_weight_distribution_is_the_front_share_whichever_share_is_stored(tmp_path, stored):
    """The format says "approx weight distribution" and not of which axle."""
    info = _parse(tmp_path, weight_dist=stored)  # CoG at 59 % of the wheelbase from the rear

    assert info.weight_dist_front == pytest.approx(stored), "the number as stored"
    assert info.front_weight_fraction == pytest.approx(0.59)
    assert info.to_car_spec_kwargs()["weight_dist_front"] == pytest.approx(0.59)


def test_weight_distribution_of_a_rear_heavy_car(tmp_path):
    rear_heavy = _parse(tmp_path, cg_local=(0.0, -0.2, 0.3), weight_dist=0.62)  # 38 % front
    assert rear_heavy.front_weight_fraction == pytest.approx(0.38)


def test_spec_fields(tmp_path):
    fields = _parse(tmp_path, drive=3).to_car_spec_kwargs()
    assert fields == {
        "mass_kg": pytest.approx(1050.0),
        "wheelbase_m": pytest.approx(2.42),
        "track_front_m": pytest.approx(1.44),
        "track_rear_m": pytest.approx(1.42),
        "cg_height_m": pytest.approx(0.47),
        "weight_dist_front": pytest.approx(0.59),
        "driven": "AWD",
    }


def test_unknown_drive_does_not_claim_a_drivetrain(tmp_path):
    info = _parse(tmp_path, drive=0)
    assert info.drive == "Unknown"
    assert "driven" not in info.to_car_spec_kwargs()


def test_newer_version_is_not_read(tmp_path):
    """ "version : currently 1 - do not read file if increased"."""
    assert FILE_VERSION == 1
    with pytest.raises(ValueError, match="version 2"):
        _parse(tmp_path, version=2)


def test_not_a_car_info_file(tmp_path):
    path = tmp_path / "x.bin"
    path.write_bytes(b"\x00" * CAR_INFO_SIZE)
    with pytest.raises(ValueError, match="LFS_CI"):
        parse_car_info_bin(path)


def test_truncated_file(tmp_path):
    path = tmp_path / "x.bin"
    path.write_bytes(build_car_info_bin()[:500])
    with pytest.raises(ValueError, match="too small"):
        parse_car_info_bin(path)
