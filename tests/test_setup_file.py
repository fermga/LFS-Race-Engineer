"""Reading the set-up LFS saves from the garage (``telemetry.setup_file``)."""

from __future__ import annotations

import struct
from pathlib import Path

import pytest

from lfs_telemetry.telemetry.setup_file import (
    SETUP_SIZE,
    SetupError,
    parse_setup,
    read_setup,
    setup_file_name,
    with_values,
    write_setup,
)


def _ratio_word(ratio: float) -> int:
    """The 16-bit value LFS stores for a gear ratio (0.5..7.5 over 0..65534)."""
    return round((ratio - 0.5) * 65534.0 / 7.0)


def _axle(
    data: bytearray,
    base: int,
    toe: int,
    *,
    ride: float,
    spring: float,
    bump: float,
    rebound: float,
    bar: float,
    toe_byte: int,
    caster_byte: int,
    tyre: int,
    camber: tuple[int, int],
    diff: tuple[int, int, int, int, int],
    pressures: tuple[int, int],
) -> None:
    struct.pack_into("<5f", data, base, ride, spring, bump, rebound, bar)
    data[toe], data[toe + 1], data[toe + 2] = toe_byte, caster_byte, tyre
    data[toe + 4], data[toe + 5] = camber
    preload, kind, viscous, power, coast = diff
    data[toe + 7 : toe + 12] = bytes((preload, kind, viscous, power, coast))
    struct.pack_into("<2H", data, toe + 12, *pressures)


def build_setup(*, version: int = 2, flags: int = 0x81) -> bytes:
    """A set-up file with a known value in every field the reader names."""
    data = bytearray(SETUP_SIZE)
    data[0:6] = b"SRSETT"
    data[7], data[8], data[12], data[15] = 251, version, flags, 3
    struct.pack_into("<f", data, 16, 600.0)  # brake strength
    data[20], data[21], data[22], data[23] = 5, 6, 10, 15  # wings, mass, restriction
    data[24], data[25], data[26], data[27] = 20, 85, 64, 3  # lock, parallel, balance, engine brake
    data[28], data[29], data[31] = 1, 7, 40  # centre diff
    ratios = (3.19, 2.115, 1.615, 1.415, 1.195, 1.1)
    for offset, ratio in zip((36, 38, 40, 42, 44, 46), ratios, strict=True):
        struct.pack_into("<H", data, offset, _ratio_word(ratio))
    struct.pack_into("<H", data, 34, _ratio_word(3.889))  # final drive; gear 7 stays 0
    data[48], data[50], data[51] = 1, 20, 5  # passengers, TC slip x10, TC speed
    struct.pack_into("<f", data, 72, 250.0)  # handbrake
    _axle(
        data,
        52,
        76,
        ride=0.22,
        spring=60000.0,
        bump=4500.0,
        rebound=4600.0,
        bar=8000.0,
        toe_byte=13,
        caster_byte=20,
        tyre=0,
        camber=(43, 44),
        diff=(10, 3, 2, 30, 20),
        pressures=(155, 156),
    )
    _axle(
        data,
        92,
        116,
        ride=0.23,
        spring=45000.0,
        bump=3500.0,
        rebound=5000.0,
        bar=25000.0,
        toe_byte=8,
        caster_byte=60,
        tyre=5,
        camber=(55, 56),
        diff=(6, 0, 1, 25, 26),
        pressures=(160, 161),
    )
    return bytes(data)


def test_every_named_field_is_read_in_physical_units():
    setup = parse_setup(build_setup(), car="FBM", name="RACE_blackwood")

    assert (setup.car, setup.name, setup.format_version) == ("FBM", "RACE_blackwood", 2)
    assert setup.asymmetric and not setup.abs_on and not setup.traction_control_on
    assert setup.tyre_brand == "Michelin"
    assert setup.brake_strength_nm == pytest.approx(600.0)
    assert setup.brake_balance_front_pct == 64
    assert setup.handbrake_strength_nm == pytest.approx(250.0)
    assert (setup.front_wing_deg, setup.rear_wing_deg) == (6, 5)
    assert (setup.steering_lock_deg, setup.parallel_steer_pct) == (20, 85)
    assert setup.engine_brake_reduction == 3
    assert (setup.voluntary_mass_kg, setup.voluntary_intake_restriction_pct) == (10, 15)
    assert setup.centre_diff_type == "viscous"
    assert (setup.centre_diff_viscous_torque, setup.centre_diff_front_pct) == (7, 40)
    assert setup.traction_control_slip == pytest.approx(2.0)
    assert setup.traction_control_engage_speed == 5 and setup.passengers == 1

    assert setup.final_drive == pytest.approx(3.889, abs=1e-3)
    assert setup.gears() == pytest.approx((3.19, 2.115, 1.615, 1.415, 1.195, 1.1), abs=1e-3)
    assert setup.gear_ratios[6] is None, "a seventh gear the car does not have"

    rear, front = setup.rear, setup.front
    assert rear.ride_height_m == pytest.approx(0.22)
    assert (rear.spring_n_per_m, rear.anti_roll_n_per_m) == (60000.0, 8000.0)
    assert (rear.bump_damping_ns_per_m, rear.rebound_damping_ns_per_m) == (4500.0, 4600.0)
    assert rear.toe_deg == pytest.approx(0.4)
    assert rear.caster_deg == 0.0, "the rear axle has no caster, whatever its byte holds"
    assert (rear.camber_left_deg, rear.camber_right_deg) == pytest.approx((-0.2, -0.1))
    assert (rear.pressure_left_kpa, rear.pressure_right_kpa) == (155, 156)
    assert rear.tyre_type == "R1"
    assert rear.diff_type == "clutch pack" and rear.diff_preload_nm == 100
    assert (rear.diff_viscous_torque, rear.diff_power_lock_pct, rear.diff_coast_lock_pct) == (
        2,
        30,
        20,
    )

    assert front.ride_height_m == pytest.approx(0.23)
    assert (front.spring_n_per_m, front.anti_roll_n_per_m) == (45000.0, 25000.0)
    assert (front.bump_damping_ns_per_m, front.rebound_damping_ns_per_m) == (3500.0, 5000.0)
    assert front.toe_deg == pytest.approx(-0.1) and front.caster_deg == pytest.approx(6.0)
    assert (front.camber_left_deg, front.camber_right_deg) == pytest.approx((1.0, 1.1))
    assert (front.pressure_left_kpa, front.pressure_right_kpa) == (160, 161)
    assert front.tyre_type == "Road normal" and front.diff_type == "open"
    assert setup.raw == build_setup(), "the bytes are kept for whoever writes a changed set-up"


def test_the_flags_of_the_driver_aids():
    setup = parse_setup(build_setup(flags=0x86))
    assert setup.abs_on and setup.traction_control_on and not setup.asymmetric


def test_what_is_not_a_set_up_is_refused():
    good = build_setup()
    with pytest.raises(SetupError):
        parse_setup(good[:-1])
    with pytest.raises(SetupError):
        parse_setup(b"LFSPTH" + good[6:])
    with pytest.raises(SetupError, match="version 9"):
        parse_setup(build_setup(version=9))
    assert parse_setup(build_setup(version=3)).format_version == 3


def test_the_car_and_the_name_come_from_the_file_name(tmp_path):
    assert setup_file_name("C:/LFS/data/setups/XFG_my race_2.set") == ("XFG", "my race_2")
    assert setup_file_name("loose.set") == ("", "loose")
    path = tmp_path / "XFG_test.set"
    path.write_bytes(build_setup())
    setup = read_setup(path)
    assert (setup.car, setup.name) == ("XFG", "test")
    assert setup.rear.spring_n_per_m == 60000.0


def test_a_set_up_saved_by_lfs_reads_as_the_garage_shows_it():
    """The file LFS 0.8D installs, when this machine has it (never in CI)."""
    path = Path("C:/LFS/data/setups/FBM_RACE_blackwood.set")
    if not path.is_file():
        pytest.skip("no LFS installation here")
    setup = read_setup(path)

    assert (setup.car, setup.name) == ("FBM", "RACE_blackwood")
    assert setup.brake_strength_nm == pytest.approx(600.0)
    assert setup.brake_balance_front_pct == 64
    assert setup.final_drive == pytest.approx(3.889, abs=1e-3)
    assert len(setup.gears()) == 6 and list(setup.gears()) == sorted(setup.gears(), reverse=True)
    assert setup.rear.spring_n_per_m == 60000.0 and setup.front.spring_n_per_m == 45000.0
    assert (setup.rear.pressure_left_kpa, setup.front.pressure_left_kpa) == (155, 160)
    assert setup.front.caster_deg == pytest.approx(6.0)
    assert setup.rear.diff_type == "clutch pack"


# ---------------------------------------------------------------------------
# Writing a changed set-up
# ---------------------------------------------------------------------------

#: Value to set -> the bytes of the file it may touch.
_WRITABLE = {
    "brake_strength_nm": (515.0, range(16, 20)),
    "brake_balance_front_pct": (62, [26]),
    "steering_lock_deg": (16, [24]),
    "front_anti_roll_n_per_m": (22500.0, range(108, 112)),
    "rear_anti_roll_n_per_m": (7200.0, range(68, 72)),
    "front_diff_power_lock_pct": (35, [126]),
    "rear_diff_power_lock_pct": (40, [86]),
    "final_drive": (3.77, [34, 35]),
    "front_wing_deg": (7, [21]),
    "rear_wing_deg": (13, [20]),
    "front_ride_height_m": (0.085, range(92, 96)),
    "rear_ride_height_m": (0.105, range(52, 56)),
    "front_spring_n_per_m": (51000.0, range(96, 100)),
    "rear_spring_n_per_m": (48000.0, range(56, 60)),
    "front_bump_damping_ns_per_m": (4100.0, range(100, 104)),
    "rear_bump_damping_ns_per_m": (3900.0, range(60, 64)),
    "front_rebound_damping_ns_per_m": (7100.0, range(104, 108)),
    "rear_rebound_damping_ns_per_m": (6900.0, range(64, 68)),
    "front_toe_deg": (-0.3, [116]),
    "rear_toe_deg": (-0.5, [76]),
    "front_diff_coast_lock_pct": (25, [127]),
    "rear_diff_coast_lock_pct": (55, [87]),
    "front_diff_preload_nm": (120, [123]),
    "rear_diff_preload_nm": (80, [83]),
    "front_pressure_kpa": (171, [128, 129, 130, 131]),
    "rear_pressure_kpa": (149, [88, 89, 90, 91]),
    "front_tyre_type": (3, [118]),
    "rear_tyre_type": (2, [78]),
}


@pytest.mark.parametrize("name", sorted(_WRITABLE))
def test_a_changed_value_touches_its_own_bytes_and_no_others(name):
    setup = parse_setup(build_setup(), car="XFG", name="race")
    value, where = _WRITABLE[name]
    changed = with_values(setup, **{name: value})
    differing = [i for i in range(SETUP_SIZE) if changed.raw[i] != setup.raw[i]]
    assert differing, "the value was written"
    assert set(differing) <= set(where)
    assert (changed.car, changed.name, len(changed.raw)) == ("XFG", "race", SETUP_SIZE)


def test_changed_values_read_back_as_they_were_set():
    setup = parse_setup(build_setup())
    changed = with_values(setup, **{name: value for name, (value, _where) in _WRITABLE.items()})
    assert changed.brake_strength_nm == pytest.approx(515.0)
    assert (changed.brake_balance_front_pct, changed.steering_lock_deg) == (62, 16)
    assert changed.front.anti_roll_n_per_m == pytest.approx(22500.0)
    assert changed.rear.anti_roll_n_per_m == pytest.approx(7200.0)
    assert changed.front.diff_power_lock_pct == 35 and changed.rear.diff_power_lock_pct == 40
    assert changed.final_drive == pytest.approx(3.77, abs=1e-3)
    assert (changed.front_wing_deg, changed.rear_wing_deg) == (7, 13)
    front, rear = changed.front, changed.rear
    assert (front.ride_height_m, rear.ride_height_m) == pytest.approx((0.085, 0.105))
    assert (front.spring_n_per_m, rear.spring_n_per_m) == pytest.approx((51000.0, 48000.0))
    assert (front.bump_damping_ns_per_m, rear.bump_damping_ns_per_m) == pytest.approx(
        (4100.0, 3900.0)
    )
    assert (front.rebound_damping_ns_per_m, rear.rebound_damping_ns_per_m) == pytest.approx(
        (7100.0, 6900.0)
    )
    assert (front.toe_deg, rear.toe_deg) == pytest.approx((-0.3, -0.5))
    assert (front.diff_coast_lock_pct, rear.diff_coast_lock_pct) == (25, 55)
    assert (front.diff_preload_nm, rear.diff_preload_nm) == (120, 80)
    assert (front.pressure_left_kpa, front.pressure_right_kpa) == (171, 171)
    assert (rear.pressure_left_kpa, rear.pressure_right_kpa) == (149, 149)
    assert (front.tyre_type, rear.tyre_type) == ("R4", "R3")
    # What was not asked for is as it was.
    assert changed.gears() == setup.gears()
    assert changed.front.caster_deg == setup.front.caster_deg
    assert (front.camber_left_deg, rear.camber_right_deg) == (
        setup.front.camber_left_deg,
        setup.rear.camber_right_deg,
    )


def test_gear_ratios_are_written_gear_by_gear():
    setup = parse_setup(build_setup())  # 3.19, 2.115, 1.615, 1.415, 1.195, 1.1
    changed = with_values(setup, gear_ratios={2: 2.25, 5: 1.25})
    assert changed.gears() == pytest.approx((3.19, 2.25, 1.615, 1.415, 1.25, 1.1), abs=1e-3)
    differing = [i for i in range(SETUP_SIZE) if changed.raw[i] != setup.raw[i]]
    assert set(differing) <= {38, 39, 44, 45}, "the two gears asked for and no other byte"
    assert changed.final_drive == setup.final_drive
    seventh = with_values(setup, gear_ratios={7: 0.9})
    assert seventh.gear_ratios[6] == pytest.approx(0.9, abs=1e-3)
    for bad in ({0: 1.0}, {8: 1.0}, {2: 0.4}, {2: 7.6}, {2: float("nan")}):
        with pytest.raises(ValueError):
            with_values(setup, gear_ratios=bad)


def test_nothing_to_change_is_the_same_set_up():
    setup = parse_setup(build_setup())
    assert with_values(setup).raw == setup.raw
    assert with_values(setup, brake_balance_front_pct=61.6).brake_balance_front_pct == 62


@pytest.mark.parametrize(
    "bad",
    [
        {"brake_strength_nm": 0.0},
        {"brake_strength_nm": float("nan")},
        {"brake_strength_nm": float("inf")},
        {"brake_balance_front_pct": 101},
        {"brake_balance_front_pct": -1},
        {"steering_lock_deg": 0},
        {"steering_lock_deg": 200},
        {"front_anti_roll_n_per_m": -1.0},
        {"rear_diff_power_lock_pct": 120},
        {"front_wing_deg": -1},
        {"rear_toe_deg": 1.0},
        {"front_pressure_kpa": 0},
        {"front_pressure_kpa": (150, 160, 170)},
        {"rear_spring_n_per_m": float("nan")},
        {"rear_diff_preload_nm": 3000},
        {"front_tyre_type": 8},
        {"final_drive": 0.4},
        {"final_drive": 8.0},
    ],
)
def test_a_value_the_file_cannot_hold_is_refused(bad):
    with pytest.raises(ValueError):
        with_values(parse_setup(build_setup()), **bad)


def test_a_setting_the_file_does_not_have_is_not_taken():
    setup = parse_setup(build_setup())
    for unknown in ("front_caster", "middle_spring_n_per_m", "spring_n_per_m", "rear_wings"):
        with pytest.raises(TypeError):
            with_values(setup, **{unknown: 1.0})


def test_the_pressure_of_an_axle_is_written_for_both_wheels_or_for_each():
    base = parse_setup(build_setup())
    each = with_values(base, rear_pressure_kpa=(150, 165))
    assert (each.rear.pressure_left_kpa, each.rear.pressure_right_kpa) == (150, 165)
    assert each.front.pressure_left_kpa == base.front.pressure_left_kpa


def test_a_set_up_is_written_as_a_new_file_and_never_over_one(tmp_path: Path):
    setup = with_values(parse_setup(build_setup()), brake_strength_nm=515.0)
    target = tmp_path / "XFG_RE_brake_515.set"
    assert write_setup(target, setup) == target
    assert target.read_bytes() == setup.raw
    again = read_setup(target)
    assert (again.car, again.name) == ("XFG", "RE_brake_515")
    assert again.brake_strength_nm == pytest.approx(515.0)

    other = with_values(setup, brake_strength_nm=400.0)
    with pytest.raises(FileExistsError):
        write_setup(target, other)
    assert target.read_bytes() == setup.raw, "the file that was there is as it was"


def test_the_camber_of_an_axle_is_written_for_both_wheels_or_for_each():
    base = parse_setup(build_setup())
    assert (base.front.camber_left_deg, base.front.camber_right_deg) == (1.0, 1.1)
    both = with_values(base, front_camber_deg=-3.8)
    assert (both.front.camber_left_deg, both.front.camber_right_deg) == (-3.8, -3.8)
    assert (both.rear.camber_left_deg, both.rear.camber_right_deg) == (-0.2, -0.1), "untouched"
    each = with_values(base, rear_camber_deg=(-4.4, -4.5))
    assert (each.rear.camber_left_deg, each.rear.camber_right_deg) == (-4.4, -4.5)
    # Only those two bytes of the file change.
    changed = [i for i, (a, b) in enumerate(zip(base.raw, both.raw, strict=True)) if a != b]
    assert changed == [120, 121]
    for far in (-4.6, 4.6):
        with pytest.raises(ValueError):
            with_values(base, front_camber_deg=far)


def test_a_ride_height_under_zero_is_kept():
    """LFS saves the ride height of some cars under zero: an XFG lowered in the garage, -0.081 m."""
    setup = parse_setup(build_setup())
    lowered = with_values(setup, front_ride_height_m=-0.071, rear_ride_height_m=-0.083)
    assert (lowered.front.ride_height_m, lowered.rear.ride_height_m) == pytest.approx(
        (-0.071, -0.083)
    )
    assert lowered.front.spring_n_per_m == setup.front.spring_n_per_m, "nothing else moves"
    with pytest.raises(ValueError):
        with_values(setup, front_ride_height_m=-1.5)
