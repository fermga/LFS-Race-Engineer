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
from lfs_telemetry.telemetry.gearing import review_gears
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


def test_gears_that_waste_the_engine_are_moved_by_what_the_power_curve_asks():
    setup = parse_setup(build_setup())  # gears 3.19, 2.115, 1.615, 1.415, 1.195, 1.1
    lap = engine_lap(0.9)
    review = review_gears([lap])
    (advice,) = sa.advise([lap], setup)
    assert advice.symptom.key == sa.GEARING and not advice.symptom.driver
    assert advice.symptom.figures["power_best_pct"] > advice.symptom.figures["power_pct"]
    change = advice.change
    assert change.parameter == sa.GEAR_RATIOS and change.has_value
    assert [gear.gear for gear in change.gears] == [1, 2, 3, 4]
    for gear in change.gears:
        assert gear.factor == pytest.approx(review.factors[gear.gear])
        assert gear.current == pytest.approx(setup.gear_ratios[gear.gear - 1])
        assert gear.target == pytest.approx(gear.current * gear.factor, abs=6e-4)
    changed = sa.apply_change(setup, change)
    assert changed.gears()[:4] == pytest.approx([gear.target for gear in change.gears], abs=1e-3)
    assert changed.final_drive == setup.final_drive
    assert changed.gears()[4:] == setup.gears()[4:], "the gears the lap did not use stay"

    # Gears that already keep the engine on tap are left alone.
    assert sa.advise([engine_lap(0.9, factors=review.factors)], setup) == []
    # Without the set-up: how much shorter or longer each gear, and nothing to make.
    (blind,) = sa.advise([lap])
    assert not blind.change.has_value
    assert [gear.target for gear in blind.change.gears] == [None] * 4
    assert blind.change.step == pytest.approx(max(abs(f - 1) for f in review.factors.values()))
    with pytest.raises(ValueError):
        sa.apply_change(setup, blind.change)


def test_a_gear_ratio_past_what_the_file_holds_is_not_made():
    setup = with_values(parse_setup(build_setup()), gear_ratios={3: 7.4})
    (advice,) = sa.advise([engine_lap(0.85)], setup)  # third gear wanted about 15 % shorter
    third = next(gear for gear in advice.change.gears if gear.gear == 3)
    assert third.current == pytest.approx(7.4, abs=1e-3) and third.target is None
    assert not advice.change.has_value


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
        sa.GEARING,
    ]
    assert [a.change.parameter for a in advice] == [
        sa.BRAKE_BALANCE,
        sa.FRONT_ANTI_ROLL,
        sa.GEAR_RATIOS,
    ]
    assert advice[0].symptom.severity == advice[1].symptom.severity == 1.0
    # Less far past its threshold comes later, whatever it is: a top gear that
    # runs out weighs more than a rear wheel that locks for an eighth of the braking.
    short = engine_lap(1.12, top_ms=30.0, held_at_limit_s=10.0)
    size = len(short.enriched)
    brake, locked = np.zeros(size), np.zeros(size)
    brake[260:300] = 0.7
    locked[262:267] = 1.0
    short._enriched_cache = short._enriched_cache.assign(brake=brake, wheel_RR_lockup=locked)
    assert [a.symptom.key for a in sa.advise([short])] == [sa.GEARING, sa.REAR_LOCKS_FIRST]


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
    ],
    ids=["balance", "lock", "front bar", "rear bar", "rear diff", "front diff"],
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


# ---------------------------------------------------------------------------
# The order of the work
# ---------------------------------------------------------------------------


def _understeering() -> LapTelemetry:
    steer = np.zeros(N)
    steer[100:300] = math.radians(6.0)
    return _lap(
        input_steer=steer,
        accel_lat_mps2=_on((100, 300)) * 0.9 * G,
        slip_angle_balance_rad=np.full(N, math.radians(3.0)),
        wheel_FL_sliding=_on((100, 160)),
    )


def test_a_calibration_changes_what_belongs_to_its_step_and_leaves_the_rest_for_later():
    # The front locks first (the base) and the car understeers (the balance).
    both = _understeering()
    both._enriched_cache = both._enriched_cache.assign(
        brake=_progressive((400, 500)), wheel_FR_lockup=_on((450, 480))
    )
    setup = parse_setup(build_setup())

    first = sa.calibrate([both], setup)
    assert first.step == sa.BASE and first.passed == () and not first.finished
    assert [item.symptom.key for item in first.advice] == [sa.FRONT_LOCKS_FIRST]
    assert [item.symptom.key for item in first.later] == [sa.UNDERSTEER]
    assert first.later[0].step == sa.BALANCE

    # The stint driven with the set-up of the first step is read for the second:
    # what the base still asks for comes with it, the base first.
    second = sa.calibrate([both], setup, done=1)
    assert second.step == sa.BALANCE and second.later == ()
    assert [item.symptom.key for item in second.advice] == [sa.FRONT_LOCKS_FIRST, sa.UNDERSTEER]


def test_a_step_with_nothing_to_change_needs_no_stint_of_its_own():
    setup = parse_setup(build_setup())
    balance = sa.calibrate([_understeering()], setup)
    assert balance.step == sa.BALANCE and balance.passed == (sa.BASE,)
    assert [item.change.parameter for item in balance.advice] == [sa.FRONT_ANTI_ROLL]

    spinning = _lap(
        throttle=_progressive((100, 400), peak=1.0),
        wheel_FR_wheelspin=_on((120, 160)),  # the inside wheel, alone
        wheel_FL_wheelspin=_on((120, 125)),
    )
    trim = sa.calibrate([spinning], setup)
    assert trim.step == sa.FINAL and trim.passed == (sa.BASE, sa.BALANCE)
    assert [item.symptom.key for item in trim.advice] == [sa.ONE_WHEEL_SPIN]


def test_a_set_up_the_laps_ask_nothing_of_is_the_base():
    clean = _lap(brake=_progressive((100, 150)), throttle=_progressive((200, 400), peak=1.0))
    done = sa.calibrate([clean], parse_setup(build_setup()))
    assert done.finished and done.step == sa.FINAL and done.passed == (sa.BASE, sa.BALANCE)
    assert done.advice == () and done.later == ()
    # The last step is read as often as it is asked for, and no further.
    assert sa.calibrate([clean], None, done=3).step == sa.FINAL
    assert sa.calibrate([clean], None, done=9).step == sa.FINAL
    assert sa.calibrate([_understeering()], None, done=3).step == sa.FINAL


def test_every_symptom_has_its_step():
    assert set(sa._STEP) == set(sa._ORDER)
    assert set(sa._STEP.values()) == set(sa.CALIBRATIONS)


# ---------------------------------------------------------------------------
# The brake balance from the loads
# ---------------------------------------------------------------------------


def _braking(locked: str, force: float, load: float, **more) -> LapTelemetry:
    """A lap braking hard in a straight line: one wheel locks, the front makes ``force``
    of the braking and carries ``load`` of the weight."""
    slowing = np.zeros(N)
    slowing[100:200] = -1.0 * G
    channels = {
        "brake": _progressive((100, 200)),
        f"wheel_{locked}_lockup": _on((150, 180)),
        "accel_long_mps2": slowing,
        "accel_lat_mps2": np.zeros(N),
        "brake_bias_front_real": np.full(N, force),
        "load_front_frac": np.full(N, load),
    }
    return _lap(**{**channels, **more})


def test_the_brake_balance_moves_until_each_axle_brakes_by_the_weight_it_carries():
    setup = parse_setup(build_setup())  # 64 % to the front
    # The rear locks first; the front carries 79 % of the weight and makes 74.4 % of the force.
    (advice,) = sa.advise([_braking("RR", 0.744, 0.79)], setup)
    assert advice.symptom.key == sa.REAR_LOCKS_FIRST
    assert advice.symptom.figures["front_load_pct"] == pytest.approx(79.0)
    assert advice.symptom.figures["front_force_pct"] == pytest.approx(74.4)
    assert (advice.change.step, advice.change.target) == (5.0, 69.0)

    # The front locks first and makes more than its share: the same, towards the rear.
    (back,) = sa.advise([_braking("FR", 0.82, 0.79)], setup)
    assert back.symptom.key == sa.FRONT_LOCKS_FIRST
    assert (back.change.direction, back.change.step, back.change.target) == (-1, 3.0, 61.0)

    # Never further in one calibration than the laps driven with it can vouch for.
    (far,) = sa.advise([_braking("RR", 0.60, 0.79)], setup)
    assert (far.change.step, far.change.target) == (sa.BRAKE_BALANCE_MAX_STEP, 70.0)
    # Without the set-up file: which way and how many points.
    (blind,) = sa.advise([_braking("RR", 0.744, 0.79)], None)
    assert blind.change.target is None and blind.change.step == 5.0


def test_loads_that_do_not_point_the_way_the_locked_wheels_do_are_not_followed():
    setup = parse_setup(build_setup())
    # The rear locks first, but in a straight line the front already makes more than its
    # share: the lock is not a matter of how the force is split. A step, as without loads.
    (advice,) = sa.advise([_braking("RR", 0.82, 0.79)], setup)
    assert (advice.change.step, advice.change.target) == (sa.BRAKE_BALANCE_STEP, 66.0)
    # Braking that is all in a corner says nothing of the split.
    cornering = _braking("RR", 0.744, 0.79, accel_lat_mps2=np.full(N, 0.6 * G))
    (turning,) = sa.advise([cornering], setup)
    assert "front_load_pct" not in turning.symptom.figures and turning.change.step == 2.0
    # And so does a lap with too little hard braking to read.
    brief = _braking("RR", 0.744, 0.79)
    slowing = np.zeros(N)
    slowing[100:105] = -1.0 * G
    brief._enriched_cache = brief._enriched_cache.assign(accel_long_mps2=slowing)
    (short,) = sa.advise([brief], setup)
    assert "front_load_pct" not in short.symptom.figures


# ---------------------------------------------------------------------------
# Brakes that run out before the tyres do
# ---------------------------------------------------------------------------


def _full_pedal(front: float, rear: float, **more) -> LapTelemetry:
    """A lap with 10 s of pedal at its end in a straight line: each axle brakes with
    ``front`` / ``rear`` of its load, and in a corner the tyres show a grip of 1.1."""
    brake = np.zeros(N)
    brake[100:200] = 1.0
    cornering = _on((400, 600))
    channels: dict[str, np.ndarray] = {
        "brake": brake,
        "accel_lat_mps2": cornering * 1.1 * G,
        "accel_long_mps2": -_on((100, 200)) * G,
    }
    for wheel, share in (("FL", front), ("FR", front), ("RL", rear), ("RR", rear)):
        channels[f"wheel_{wheel}_vertical_load_n"] = np.full(N, 3000.0)
        channels[f"wheel_{wheel}_tyre_long_force_n"] = -_on((100, 200)) * 3000.0 * share
        channels[f"wheel_{wheel}_tyre_lat_force_n"] = cornering * 3000.0 * 1.1
        channels[f"wheel_{wheel}_lockup"] = np.zeros(N)
    return _lap(**{**channels, **more})


def test_a_pedal_at_its_end_with_tyres_short_of_their_grip_asks_for_more_brake_force():
    setup = parse_setup(build_setup())  # 600 Nm
    (advice,) = sa.advise([_full_pedal(0.88, 0.80)], setup)
    assert advice.symptom.key == sa.BRAKES_SHORT_OF_GRIP and not advice.symptom.driver
    figures = advice.symptom.figures
    assert figures["full_pedal_s"] == pytest.approx(10.0)
    assert figures["full_pedal_pct"] == pytest.approx(100.0)
    assert figures["front_used_pct"] == pytest.approx(80.0, abs=0.5)  # 0.88 of 1.1
    assert figures["rear_used_pct"] == pytest.approx(72.7, abs=0.5)
    assert advice.step == sa.BASE
    change = advice.change
    assert (change.parameter, change.direction) == (sa.BRAKE_STRENGTH, 1)
    # Up to 95 % of the grip would be 19 % more: the most in one calibration is 15 %.
    assert change.step == pytest.approx(sa.BRAKE_STRENGTH_MAX_RISE)
    assert change.target == pytest.approx(690.0)
    # Nearer the grip, by what is left of it.
    (near,) = sa.advise([_full_pedal(0.97, 0.80)], setup)  # 88 % used
    assert near.change.target == pytest.approx(round(600.0 * 0.95 / (0.97 / 1.1) / 5.0) * 5.0)
    (blind,) = sa.advise([_full_pedal(0.88, 0.80)], None)
    assert blind.change.target is None and blind.change.direction == 1


def test_brakes_are_not_short_when_an_axle_is_at_its_grip_or_the_pedal_never_at_its_end():
    # Tyres at their grip already.
    assert sa.advise([_full_pedal(1.02, 0.80)]) == []
    # An axle that locks with the pedal at its end is the balance, not the strength.
    locking = _full_pedal(0.88, 0.80, wheel_RR_lockup=_on((120, 190)))
    # (Here the pedal is a switch, so the lock is read as the driver's.)
    assert [a.symptom.key for a in sa.advise([locking])] == [sa.HARSH_BRAKING]
    # A pedal that never reaches its end says nothing of the strength.
    part = _full_pedal(0.88, 0.80)
    pedal = np.zeros(N)
    pedal[100:200] = 0.8
    part._enriched_cache = part._enriched_cache.assign(brake=pedal)
    assert sa.advise([part]) == []
    # Nor does one that is at its end only in the corners.
    turning = _full_pedal(0.88, 0.80, accel_lat_mps2=np.full(N, 0.6 * G))
    assert sa.advise([turning]) == []
    # Without the forces of the wheels there is nothing to read it from.
    bare = _lap(brake=_on((100, 200)), accel_lat_mps2=np.zeros(N))
    assert sa.advise([bare]) == []
