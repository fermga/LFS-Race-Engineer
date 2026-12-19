"""What to change in the set-up, from what the laps show (``telemetry.setup_advice``)."""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from lfs_telemetry.telemetry import LapTelemetry
from lfs_telemetry.telemetry import setup_advice as sa
from lfs_telemetry.telemetry.calibrate import CarSpec
from lfs_telemetry.telemetry.setup_file import parse_setup
from tests.test_setup_file import build_setup

G = 9.80665
N = 1000  # 100 s at 10 Hz: a sample is a tenth of a second


def _lap(name: str = "a.csv", **channels) -> LapTelemetry:
    raw = pd.DataFrame(
        {
            "time_ms": np.arange(N) * 100.0,
            "current_lap_dist_m": np.linspace(0.0, 3000.0, N),
            "speed_ms": np.full(N, 30.0),
        }
    )
    lap = LapTelemetry(raw=raw, car=CarSpec(), source_path=Path(name))
    lap._enriched_cache = raw.assign(**channels)
    return lap


def _on(*spans: tuple[int, int]) -> np.ndarray:
    flag = np.zeros(N)
    for first, stop in spans:
        flag[first:stop] = 1.0
    return flag


def _switch(*spans: tuple[int, int]) -> np.ndarray:
    """A pedal used as a switch: from nothing to everything in one sample, and held."""
    return _on(*spans)


def _progressive(*spans: tuple[int, int], peak: float = 0.7) -> np.ndarray:
    """A pedal pressed over a second and never to its end."""
    pedal = np.zeros(N)
    for first, stop in spans:
        ramp = np.minimum(np.arange(stop - first) / 10.0, 1.0) * peak
        pedal[first:stop] = ramp
    return pedal


def test_a_lap_without_symptoms_gets_no_advice():
    clean = _lap(
        brake=_progressive((100, 150)),
        throttle=_progressive((200, 400), peak=1.0),
        wheel_FL_lockup=_on(),
        wheel_FR_lockup=_on(),
    )
    assert sa.lap_symptoms(clean) == {}
    assert sa.symptoms([clean]) == []
    for objective in sa.OBJECTIVES:
        assert sa.advise([clean], None, objective) == []
    with pytest.raises(ValueError):
        sa.advise([clean], None, "glory")


def test_a_brake_used_as_a_switch_is_the_drivers_and_asks_for_less_brake_force():
    lap = _lap(
        brake=_switch((100, 150), (400, 450)),
        wheel_FL_lockup=_on((100, 130), (400, 430)),  # 6 s of the front locked
        wheel_RL_lockup=_on((100, 110)),
    )
    (found,) = sa.symptoms([lap])
    assert found.key == sa.HARSH_BRAKING and found.driver
    assert found.figures["front_lock_s"] == pytest.approx(6.0)
    assert found.figures["rear_lock_s"] == pytest.approx(1.0)

    setup = parse_setup(build_setup())  # 600 Nm
    (advice,) = sa.advise([lap], setup, sa.BRAKING)
    assert advice.change.parameter == sa.BRAKE_STRENGTH and advice.change.direction == -1
    assert (advice.change.current, advice.change.target) == (600.0, 510.0)
    # Without the set-up file: which way and by how much.
    (blind,) = sa.advise([lap], None, sa.BRAKING)
    assert blind.change.target is None and blind.change.step == pytest.approx(0.15)


def test_an_axle_that_locks_first_under_a_progressive_pedal_moves_the_brake_balance():
    front = _lap(brake=_progressive((100, 200)), wheel_FR_lockup=_on((150, 180)))
    rear = _lap(brake=_progressive((100, 200)), wheel_RR_lockup=_on((150, 180)))
    setup = parse_setup(build_setup())  # 64 % to the front

    (to_rear,) = sa.advise([front], setup, sa.BRAKING)
    assert to_rear.symptom.key == sa.FRONT_LOCKS_FIRST and not to_rear.symptom.driver
    assert (to_rear.change.parameter, to_rear.change.target) == (sa.BRAKE_BALANCE, 62.0)

    (to_front,) = sa.advise([rear], setup, sa.BRAKING)
    assert to_front.symptom.key == sa.REAR_LOCKS_FIRST
    assert to_front.change.target == 66.0

    # Half a second of lock-up is not a symptom.
    brief = _lap(brake=_progressive((100, 200)), wheel_FR_lockup=_on((150, 155)))
    assert sa.symptoms([brief]) == []


def test_steering_held_at_its_lock_with_the_front_sliding_is_not_understeer_of_the_car():
    steer = np.zeros(N)
    steer[100:300] = math.radians(30.0)  # 20 s at full lock
    lap = _lap(
        input_steer=steer,
        wheel_FL_sliding=_on((100, 250)),
        accel_lat_mps2=_on((100, 300)) * 0.9 * G,
        slip_angle_balance_rad=np.full(N, math.radians(25.0)),
    )
    (found,) = sa.symptoms([lap])
    assert found.key == sa.STEERING_PAST_GRIP and found.driver
    assert found.figures["at_lock_pct"] == pytest.approx(20.0)

    (advice,) = sa.advise([lap], parse_setup(build_setup()), sa.CORNERING)  # 20 degrees of lock
    assert (advice.change.parameter, advice.change.target) == (sa.STEERING_LOCK, 16.0)


def test_a_front_that_slips_more_in_the_corners_softens_the_front_bar():
    steer = np.zeros(N)
    steer[100:300] = math.radians(6.0)  # nowhere near a lock
    under = _lap(
        input_steer=steer,
        accel_lat_mps2=_on((100, 300)) * 0.9 * G,
        slip_angle_balance_rad=np.full(N, math.radians(3.0)),
    )
    over = _lap(
        input_steer=steer,
        accel_lat_mps2=_on((100, 300)) * 0.9 * G,
        slip_angle_balance_rad=np.full(N, math.radians(-3.0)),
        wheel_RL_sliding=_on((150, 200)),
    )
    setup = parse_setup(build_setup())  # bars: front 25, rear 8 kN/m

    (softer_front,) = sa.advise([under], setup, sa.CORNERING)
    assert softer_front.symptom.key == sa.UNDERSTEER
    assert softer_front.change.parameter == sa.FRONT_ANTI_ROLL
    assert softer_front.change.target == pytest.approx(22.5)

    (softer_rear,) = sa.advise([over], setup, sa.CORNERING)
    assert softer_rear.symptom.key == sa.OVERSTEER
    assert softer_rear.change.parameter == sa.REAR_ANTI_ROLL
    assert softer_rear.change.target == pytest.approx(7.2)


def test_a_wheel_that_spins_alone_asks_for_more_differential_lock():
    lap = _lap(
        throttle=_progressive((100, 400), peak=1.0),
        wheel_FR_wheelspin=_on((120, 160)),  # the inside wheel, 4 s
        wheel_FL_wheelspin=_on((120, 125)),
    )
    (advice,) = sa.advise([lap], None, sa.TRACTION)
    assert advice.symptom.key == sa.ONE_WHEEL_SPIN and not advice.symptom.driver
    assert (advice.change.parameter, advice.change.direction) == (sa.DIFF_POWER_LOCK, 1)

    # Both wheels, under a throttle used as a switch: nothing in the set-up will do it.
    both = _lap(
        throttle=_switch((100, 400)),
        wheel_FR_wheelspin=_on((100, 160)),
        wheel_FL_wheelspin=_on((100, 150)),
    )
    (told,) = sa.advise([both], None, sa.TRACTION)
    assert told.symptom.key == sa.HARSH_THROTTLE and told.symptom.driver and told.change is None


def test_an_engine_on_its_limiter_in_top_gear_asks_for_a_longer_final_drive():
    gear = np.where(np.arange(N) < 500, 3.0, 5.0)
    rpm = np.where(np.arange(N) < 500, 6000.0, 7000.0)
    rpm[800:850] = 7950.0  # five seconds flat against the limiter in fifth
    setup = parse_setup(build_setup())  # final drive 3.889

    (longer,) = sa.advise([_lap(rpm=rpm, gear_lfs=gear)], setup, sa.TOP_SPEED)
    assert longer.symptom.key == sa.ON_THE_LIMITER
    assert longer.change.parameter == sa.FINAL_DRIVE and longer.change.direction == -1
    assert longer.change.target == pytest.approx(3.889 * 0.97, abs=1e-3)

    # Top gear that never comes near the revs of the others: too long.
    rpm = np.where(np.arange(N) < 500, 7900.0, 6200.0)
    (shorter,) = sa.advise([_lap(rpm=rpm, gear_lfs=gear)], setup, sa.TOP_SPEED)
    assert shorter.symptom.key == sa.SHORT_OF_REVS and shorter.change.direction == 1


def test_a_symptom_counts_only_if_most_laps_show_it_and_the_objective_decides_the_order():
    locking = _lap("a.csv", brake=_progressive((100, 200)), wheel_FR_lockup=_on((150, 180)))
    clean = _lap("b.csv", brake=_progressive((100, 200)))

    assert sa.symptoms([locking, clean, clean]) == [], "one lap in three is that lap, not the car"
    (found,) = sa.symptoms([locking, locking, clean])
    assert (found.laps, found.of) == (2, 3)

    # Two symptoms: each objective puts its own first and leaves out what is not its business.
    gear = np.full(N, 5.0)
    rpm = np.full(N, 7000.0)
    rpm[800:850] = 7950.0
    busy = _lap(
        brake=_progressive((100, 200)),
        wheel_FR_lockup=_on((150, 180)),
        rpm=rpm,
        gear_lfs=gear,
    )
    assert [a.symptom.key for a in sa.advise([busy], None, sa.BRAKING)] == [sa.FRONT_LOCKS_FIRST]
    assert [a.symptom.key for a in sa.advise([busy], None, sa.TOP_SPEED)] == [sa.ON_THE_LIMITER]
    assert [a.symptom.key for a in sa.advise([busy], None, sa.STABILITY)] == [sa.FRONT_LOCKS_FIRST]


# ---------------------------------------------------------------------------
# Making the change
# ---------------------------------------------------------------------------


def test_a_change_is_made_on_the_set_up_it_was_worked_out_for():
    setup = parse_setup(build_setup())
    harsh = _lap(brake=_switch((100, 300)), wheel_FL_lockup=_on((100, 300)))
    (advice,) = sa.advise([harsh], setup, sa.BRAKING)
    assert advice.change.target == pytest.approx(510.0)  # 15 % less than 600, to the nearest 5
    changed = sa.apply_change(setup, advice.change)
    assert changed.brake_strength_nm == pytest.approx(510.0)
    assert changed.brake_balance_front_pct == setup.brake_balance_front_pct
    assert setup.brake_strength_nm == pytest.approx(600.0), "the set-up given is not touched"


@pytest.mark.parametrize(
    ("change", "read"),
    [
        (
            sa.Change(sa.BRAKE_BALANCE, -1, 64.0, 62.0, "%", 2.0),
            lambda s: s.brake_balance_front_pct,
        ),
        (sa.Change(sa.STEERING_LOCK, -1, 20.0, 16.0, "°", 0.2), lambda s: s.steering_lock_deg),
        (
            sa.Change(sa.FRONT_ANTI_ROLL, -1, 25.0, 22.5, "kN/m", 0.1),
            lambda s: s.front.anti_roll_n_per_m / 1000.0,
        ),
        (
            sa.Change(sa.REAR_ANTI_ROLL, -1, 8.0, 7.2, "kN/m", 0.1),
            lambda s: s.rear.anti_roll_n_per_m / 1000.0,
        ),
        (
            sa.Change(sa.DIFF_POWER_LOCK, 1, 30.0, 40.0, "%", 10.0, "rear"),
            lambda s: s.rear.diff_power_lock_pct,
        ),
        (
            sa.Change(sa.DIFF_POWER_LOCK, 1, 25.0, 35.0, "%", 10.0, "front"),
            lambda s: s.front.diff_power_lock_pct,
        ),
        (sa.Change(sa.FINAL_DRIVE, -1, 3.889, 3.772, "", 0.03), lambda s: s.final_drive),
    ],
    ids=["balance", "lock", "front bar", "rear bar", "rear diff", "front diff", "final drive"],
)
def test_every_change_sets_its_own_value(change, read):
    changed = sa.apply_change(parse_setup(build_setup()), change)
    assert read(changed) == pytest.approx(change.target, abs=1e-3)


def test_a_change_without_a_value_cannot_be_made():
    setup = parse_setup(build_setup())
    with pytest.raises(ValueError):
        sa.apply_change(setup, sa.Change(sa.BRAKE_STRENGTH, -1, None, None, "Nm", 0.15))
    with pytest.raises(ValueError):
        sa.apply_change(setup, sa.Change("ride_height", -1, 0.2, 0.1, "m", 0.1))


def test_differential_locking_is_only_proposed_as_a_value_for_a_clutch_pack():
    setup = parse_setup(build_setup())  # rear: clutch pack at 30 %; front: open
    rear = _lap(
        throttle=_progressive((100, 400), peak=1.0),
        wheel_RR_wheelspin=_on((120, 160)),
        wheel_RL_wheelspin=_on((120, 125)),
    )
    (advice,) = sa.advise([rear], setup, sa.TRACTION)
    change = advice.change
    assert (change.axle, change.current, change.target) == ("rear", 30.0, 40.0)
    assert sa.apply_change(setup, change).rear.diff_power_lock_pct == 40

    front = _lap(
        throttle=_progressive((100, 400), peak=1.0),
        wheel_FR_wheelspin=_on((120, 160)),
        wheel_FL_wheelspin=_on((120, 125)),
    )
    (advice,) = sa.advise([front], setup, sa.TRACTION)
    assert (advice.change.axle, advice.change.current, advice.change.target) == (
        "front",
        None,
        None,
    )
