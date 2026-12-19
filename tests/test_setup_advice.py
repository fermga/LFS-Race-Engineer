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
from lfs_telemetry.telemetry.gearing import review_gearing
from lfs_telemetry.telemetry.setup_file import parse_setup, with_values
from tests.telemetry.test_gearing import engine_lap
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
    assert sa.advise([clean]) == []
    assert sa.advise([clean], parse_setup(build_setup())) == []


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
    (advice,) = sa.advise([lap], setup)
    assert advice.change.parameter == sa.BRAKE_STRENGTH and advice.change.direction == -1
    assert (advice.change.current, advice.change.target) == (600.0, 510.0)
    # Without the set-up file: which way and by how much.
    (blind,) = sa.advise([lap], None)
    assert blind.change.target is None and blind.change.step == pytest.approx(0.15)


def test_an_axle_that_locks_first_under_a_progressive_pedal_moves_the_brake_balance():
    front = _lap(brake=_progressive((100, 200)), wheel_FR_lockup=_on((150, 180)))
    rear = _lap(brake=_progressive((100, 200)), wheel_RR_lockup=_on((150, 180)))
    setup = parse_setup(build_setup())  # 64 % to the front

    (to_rear,) = sa.advise([front], setup)
    assert to_rear.symptom.key == sa.FRONT_LOCKS_FIRST and not to_rear.symptom.driver
    assert (to_rear.change.parameter, to_rear.change.target) == (sa.BRAKE_BALANCE, 62.0)

    (to_front,) = sa.advise([rear], setup)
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
    # All of the 20 s in the corners at the lock, and the front sliding for 15 of them.
    assert found.figures["at_lock_pct"] == pytest.approx(100.0)
    assert found.figures["front_slide_pct"] == pytest.approx(75.0)

    (advice,) = sa.advise([lap], parse_setup(build_setup()))  # 20 degrees of lock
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

    (softer_front,) = sa.advise([under], setup)
    assert softer_front.symptom.key == sa.UNDERSTEER
    assert softer_front.change.parameter == sa.FRONT_ANTI_ROLL
    assert softer_front.change.target == pytest.approx(22.5)

    (softer_rear,) = sa.advise([over], setup)
    assert softer_rear.symptom.key == sa.OVERSTEER
    assert softer_rear.change.parameter == sa.REAR_ANTI_ROLL
    assert softer_rear.change.target == pytest.approx(7.2)


def test_a_wheel_that_spins_alone_asks_for_more_differential_lock():
    lap = _lap(
        throttle=_progressive((100, 400), peak=1.0),
        wheel_FR_wheelspin=_on((120, 160)),  # the inside wheel, 4 s
        wheel_FL_wheelspin=_on((120, 125)),
    )
    (advice,) = sa.advise([lap], None)
    assert advice.symptom.key == sa.ONE_WHEEL_SPIN and not advice.symptom.driver
    assert (advice.change.parameter, advice.change.direction) == (sa.DIFF_POWER_LOCK, 1)

    # Both wheels, under a throttle used as a switch: nothing in the set-up will do it.
    both = _lap(
        throttle=_switch((100, 400)),
        wheel_FR_wheelspin=_on((100, 160)),
        wheel_FL_wheelspin=_on((100, 150)),
    )
    (told,) = sa.advise([both], None)
    assert told.symptom.key == sa.HARSH_THROTTLE and told.symptom.driver and told.change is None


def test_gears_that_waste_the_engine_move_the_final_drive_by_what_the_power_curve_asks():
    setup = parse_setup(build_setup())  # final drive 3.889
    review = review_gearing([engine_lap(0.85)])
    (shorter,) = sa.advise([engine_lap(0.85)], setup)
    assert shorter.symptom.key == sa.GEARS_TOO_LONG and not shorter.symptom.driver
    assert shorter.symptom.figures["final_scale"] == pytest.approx(review.best_scale)
    assert shorter.symptom.figures["power_best_pct"] > shorter.symptom.figures["power_pct"]
    change = shorter.change
    assert (change.parameter, change.direction) == (sa.FINAL_DRIVE, 1)
    assert change.target == pytest.approx(3.889 * review.best_scale, abs=0.006)
    assert sa.apply_change(setup, change).final_drive == pytest.approx(change.target, abs=1e-3)

    # A top gear that sits at the limit of the engine: a longer one.
    (longer,) = sa.advise([engine_lap(1.12, top_ms=30.0, held_at_limit_s=10.0)], setup)
    assert longer.symptom.key == sa.GEARS_TOO_SHORT
    assert longer.change.direction == -1 and longer.change.target < 3.889

    # Gears that already keep the engine on tap are left alone.
    best = engine_lap(0.85 * review.best_scale)
    assert sa.advise([best], setup) == []
    # Without the set-up: the way and the size.
    (blind,) = sa.advise([engine_lap(0.85)])
    assert blind.change.target is None
    assert blind.change.step == pytest.approx(review.best_scale - 1.0)


def test_a_final_drive_past_what_the_file_holds_is_a_direction_only():
    setup = with_values(parse_setup(build_setup()), final_drive=7.4)
    (advice,) = sa.advise([engine_lap(0.85)], setup)
    assert advice.symptom.key == sa.GEARS_TOO_LONG
    assert advice.change.current == pytest.approx(7.4, abs=1e-3) and advice.change.target is None


def test_a_symptom_counts_only_if_most_laps_show_it():
    locking = _lap("a.csv", brake=_progressive((100, 200)), wheel_FR_lockup=_on((150, 180)))
    clean = _lap("b.csv", brake=_progressive((100, 200)))

    assert sa.symptoms([locking, clean, clean]) == [], "one lap in three is that lap, not the car"
    (found,) = sa.symptoms([locking, locking, clean])
    assert (found.laps, found.of) == (2, 3)


def test_everything_the_laps_show_is_advised_what_unsettles_the_car_most_first():
    # One reading of the whole lap for one set-up: no aim leaves a symptom out.
    base = engine_lap(0.85)
    n = len(base.enriched)
    steer = np.zeros(n)
    steer[300:500] = math.radians(6.0)

    def lap_with(**channels) -> LapTelemetry:
        lap = engine_lap(0.85)
        lap._enriched_cache = lap._enriched_cache.assign(**channels)
        return lap

    def on(first: int, stop: int) -> np.ndarray:
        flag = np.zeros(n)
        flag[first:stop] = 1.0
        return flag

    brake = np.zeros(n)
    brake[260:300] = 0.7  # the braking at the end of the first run
    busy = lap_with(
        brake=brake,
        wheel_RR_lockup=on(260, 300),  # the rear locks for all the braking
        input_steer=steer,
        accel_lat_mps2=on(300, 500) * 0.9 * G,
        slip_angle_balance_rad=np.full(n, math.radians(9.0)),  # far past neutral
    )
    advice = sa.advise([busy])
    assert [a.symptom.key for a in advice] == [
        sa.REAR_LOCKS_FIRST,
        sa.UNDERSTEER,
        sa.GEARS_TOO_LONG,
    ]
    assert [a.change.parameter for a in advice] == [
        sa.BRAKE_BALANCE,
        sa.FRONT_ANTI_ROLL,
        sa.FINAL_DRIVE,
    ]
    assert advice[0].symptom.severity == advice[1].symptom.severity == 1.0
    # Less far past its threshold comes later, whatever it is.
    mild = lap_with(brake=brake, wheel_RR_lockup=on(262, 267))  # an eighth of the braking
    assert [a.symptom.key for a in sa.advise([mild])] == [sa.GEARS_TOO_LONG, sa.REAR_LOCKS_FIRST]


# ---------------------------------------------------------------------------
# Any lap, any car
# ---------------------------------------------------------------------------


def _times(count: int, **channels) -> LapTelemetry:
    """The lap of ``channels`` driven ``count`` times over: a lap ``count`` times as long."""
    n = N * count
    raw = pd.DataFrame(
        {
            "time_ms": np.arange(n) * 100.0,
            "current_lap_dist_m": np.linspace(0.0, 3000.0 * count, n),
            "speed_ms": np.full(n, 30.0),
        }
    )
    lap = LapTelemetry(raw=raw, car=CarSpec(), source_path=Path(f"x{count}.csv"))
    lap._enriched_cache = raw.assign(**{name: np.tile(v, count) for name, v in channels.items()})
    return lap


def test_the_length_of_the_lap_does_not_change_what_is_read():
    driving = {
        "brake": _progressive((100, 200), (500, 600)),
        "wheel_FL_lockup": _on((150, 180)),  # 3 s of the 20 s on the brakes
        "throttle": _progressive((200, 500), peak=1.0),
        "wheel_FR_wheelspin": _on((220, 260)),  # 4 s of the 30 s on the throttle
        "wheel_FL_wheelspin": _on((220, 225)),
    }
    short, long = sa.lap_symptoms(_times(1, **driving)), sa.lap_symptoms(_times(4, **driving))
    assert set(short) == set(long) == {sa.FRONT_LOCKS_FIRST, sa.ONE_WHEEL_SPIN}
    for key in short:
        for figure in ("front_lock_pct", "spin_pct"):
            if figure in short[key]:
                assert long[key][figure] == pytest.approx(short[key][figure], rel=1e-3)
    assert long[sa.FRONT_LOCKS_FIRST]["front_lock_s"] == pytest.approx(12.0, rel=1e-3)
    assert short[sa.FRONT_LOCKS_FIRST]["front_lock_pct"] == pytest.approx(15.0, abs=0.5)


def test_the_same_seconds_are_a_symptom_in_a_lap_that_brakes_little_and_not_in_one_that_brakes_much():
    locked = _on((120, 135))  # 1.5 s with a front wheel locked
    little = _lap(brake=_progressive((100, 150)), wheel_FL_lockup=locked)  # 5 s on the brakes
    much = _lap(brake=_progressive((100, 700)), wheel_FL_lockup=locked)  # 60 s on the brakes
    assert set(sa.lap_symptoms(little)) == {sa.FRONT_LOCKS_FIRST}
    assert sa.lap_symptoms(much) == {}


def test_a_touch_of_everything_is_a_clean_lap():
    # What the LFS AI leaves in a lap of a minute: tenths of a second here and there.
    lap = _lap(
        brake=_progressive((100, 230)),
        throttle=_progressive((230, 640), peak=1.0),
        accel_lat_mps2=_on((300, 620)) * 1.2 * G,
        slip_angle_balance_rad=np.full(N, math.radians(0.3)),
        wheel_FL_lockup=_on((110, 112)),
        wheel_RL_lockup=_on((110, 111)),
        wheel_RR_wheelspin=_on((240, 241)),
        wheel_FL_sliding=_on((400, 403)),
    )
    assert sa.lap_symptoms(lap) == {}


def test_the_steering_is_at_its_end_against_the_lock_of_the_set_up():
    steer = np.zeros(N)
    steer[100:300] = math.radians(20.0)
    lap = _lap(
        input_steer=steer,
        wheel_FL_sliding=_on((100, 250)),
        accel_lat_mps2=_on((100, 300)) * 0.9 * G,
        slip_angle_balance_rad=np.full(N, math.radians(0.5)),
    )
    # Nothing known of the car: the largest angle of the lap is taken for its lock.
    assert set(sa.lap_symptoms(lap)) == {sa.STEERING_PAST_GRIP}
    # A set-up with 20 degrees of lock says the same, and one with 36 says it is not at its end.
    assert set(sa.lap_symptoms(lap, 20.0)) == {sa.STEERING_PAST_GRIP}
    assert sa.STEERING_PAST_GRIP not in sa.lap_symptoms(lap, 36.0)

    setup = parse_setup(build_setup())  # 20 degrees
    assert [s.key for s in sa.symptoms([lap], setup)] == [sa.STEERING_PAST_GRIP]
    wide = with_values(setup, steering_lock_deg=36)
    assert sa.STEERING_PAST_GRIP not in [s.key for s in sa.symptoms([lap], wide)]


def test_a_front_that_slips_a_little_more_needs_to_slide_to_be_understeer():
    cornering = {"accel_lat_mps2": _on((100, 400)) * 0.9 * G}
    mild = np.full(N, math.radians(2.0))
    assert sa.lap_symptoms(_lap(slip_angle_balance_rad=mild, **cornering)) == {}
    sliding = _lap(slip_angle_balance_rad=mild, wheel_FL_sliding=_on((150, 200)), **cornering)
    assert set(sa.lap_symptoms(sliding)) == {sa.UNDERSTEER}
    clear = _lap(slip_angle_balance_rad=np.full(N, math.radians(3.5)), **cornering)
    assert set(sa.lap_symptoms(clear)) == {sa.UNDERSTEER}


def test_a_lap_says_whether_it_knows_of_its_tyres():
    assert not sa.has_wheel_data(_lap(brake=_progressive((100, 200))))
    assert sa.has_wheel_data(_lap(wheel_RL_sliding=_on()))
    assert not sa.has_wheel_data(_lap(wheel_RL_sliding=np.full(N, np.nan)))


def test_severity_is_how_far_past_its_threshold_whatever_the_lap():
    def worst(count: int, locked: tuple[int, int]) -> float:
        lap = _times(count, brake=_progressive((100, 200)), wheel_FL_lockup=_on(locked))
        (found,) = sa.symptoms([lap])
        return found.severity

    assert worst(1, (150, 160)) == pytest.approx(worst(5, (150, 160)), abs=0.01)
    assert worst(1, (150, 160)) < worst(1, (150, 190))
    assert worst(1, (110, 190)) == 1.0


# ---------------------------------------------------------------------------
# Making the change
# ---------------------------------------------------------------------------


def test_a_change_is_made_on_the_set_up_it_was_worked_out_for():
    setup = parse_setup(build_setup())
    harsh = _lap(brake=_switch((100, 300)), wheel_FL_lockup=_on((100, 300)))
    (advice,) = sa.advise([harsh], setup)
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
    (advice,) = sa.advise([rear], setup)
    change = advice.change
    assert (change.axle, change.current, change.target) == ("rear", 30.0, 40.0)
    assert sa.apply_change(setup, change).rear.diff_power_lock_pct == 40

    front = _lap(
        throttle=_progressive((100, 400), peak=1.0),
        wheel_FR_wheelspin=_on((120, 160)),
        wheel_FL_wheelspin=_on((120, 125)),
    )
    (advice,) = sa.advise([front], setup)
    assert (advice.change.axle, advice.change.current, advice.change.target) == (
        "front",
        None,
        None,
    )
