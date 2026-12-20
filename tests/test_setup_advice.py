"""What to change in the set-up, from what the laps show (``telemetry.setup_advice``)."""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from lfs_telemetry.telemetry import LapTelemetry
from lfs_telemetry.telemetry import setup_advice as sa
from lfs_telemetry.telemetry.braking import balance_brakes, size_brakes
from lfs_telemetry.telemetry.calibrate import CarSpec
from lfs_telemetry.telemetry.gearing import review_gears
from lfs_telemetry.telemetry.setup_file import parse_setup, with_values
from tests.telemetry.test_braking import load_lap, sized_lap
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


def test_a_locked_wheel_counts_by_the_load_it_carries():
    """The inside rear wheel of a car turning in, locked in the air, is not a balance off.

    Measured in LFS with the XFR at Blackwood: its rear wheels were locked 2.9 s a lap,
    all of it turning and with about 7 % of their load at rest on them, and three moves
    of the brake balance forward to cure it only made the car slower.
    """
    brake = _progressive((100, 300))  # 20 s on the brakes
    locked = _on((120, 280))  # ...16 of them with the right rear wheel locked
    in_the_air = _lap(
        brake=brake,
        wheel_RR_lockup=locked,
        wheel_RL_vertical_load_n=np.full(N, 3000.0),
        wheel_RR_vertical_load_n=np.full(N, 150.0),
    )
    assert sa.symptoms([in_the_air]) == []

    # The same wheel carrying half the load of its axle is half the axle locked.
    loaded = _lap(
        brake=brake,
        wheel_RR_lockup=locked,
        wheel_RL_vertical_load_n=np.full(N, 1500.0),
        wheel_RR_vertical_load_n=np.full(N, 1500.0),
    )
    figures = sa.lap_symptoms(loaded)[sa.REAR_LOCKS_FIRST]
    assert figures["rear_lock_s"] == pytest.approx(8.0)
    assert figures["rear_lock_pct"] == pytest.approx(40.0, abs=0.5)

    # Both wheels locked are the whole axle, however little it carries.
    both = _lap(
        brake=brake,
        wheel_RL_lockup=locked,
        wheel_RR_lockup=locked,
        wheel_RL_vertical_load_n=np.full(N, 200.0),
        wheel_RR_vertical_load_n=np.full(N, 100.0),
    )
    assert sa.lap_symptoms(both)[sa.REAR_LOCKS_FIRST]["rear_lock_s"] == pytest.approx(16.0)

    # Without the loads of the wheels, the time with either wheel locked.
    blind = _lap(brake=brake, wheel_RR_lockup=locked)
    assert sa.lap_symptoms(blind)[sa.REAR_LOCKS_FIRST]["rear_lock_s"] == pytest.approx(16.0)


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
# The brakes sized against the tyres
# ---------------------------------------------------------------------------


def _sized(front_gain: float, rear_gain: float, **more) -> list[LapTelemetry]:
    """A stint of the car of the tests of the braking: its brakes make these shares of
    its weight at full pedal (see ``sized_lap``)."""
    laps = [sized_lap(front_gain, rear_gain) for _ in range(3)]
    for lap in laps:
        if more:
            lap._enriched_cache = lap._enriched_cache.assign(**more)
    return laps


def test_brakes_whose_wheels_do_not_lock_are_still_sized_against_the_tyres():
    # 78 % of the braking to the front, and a pedal whose end locks all four wheels.
    stint = _sized(1.05, 0.30)
    sizing = size_brakes(stint)
    found = {symptom.key: symptom for symptom in sa.symptoms(stint)}
    assert set(found) == {sa.BRAKES_PAST_GRIP}
    past = found[sa.BRAKES_PAST_GRIP]
    assert (past.laps, past.of) == (3, 3) and not past.driver
    assert past.figures["best_g"] == pytest.approx(sizing.best_g)

    setup = parse_setup(build_setup())  # 64 % to the front, 600 Nm
    (advice,) = sa.advise(stint, setup)
    less = advice.change
    assert (less.parameter, less.direction) == (sa.BRAKE_STRENGTH, -1)
    assert less.target == pytest.approx(round(600.0 * sizing.strength_factor / 5.0) * 5.0)
    assert advice.step == sa.BASE


# ---------------------------------------------------------------------------
# The brake balance: the split that evens the axles
# ---------------------------------------------------------------------------

_WHEELS = ("FL", "FR", "RL", "RR")


def _braking(front_share: float, *, force: float = 1.0, rear_slip: float | None = None) -> list:
    """A stint of the car of ``load_lap``: on the brakes its tyres hold both axles as near
    their limit with 74.3 % of the force in front. ``front_share`` is what its brakes give
    them, ``force`` how hard it is braked (1: at 76 % of what the tyres hold) and
    ``rear_slip`` the slip ratio of its rear tyres there."""
    laps = [load_lap(front_share=front_share) for _ in range(3)]
    for lap in laps:
        frame = lap._enriched_cache
        more = {
            f"wheel_{wheel}_tyre_long_force_n": force * frame[f"wheel_{wheel}_tyre_long_force_n"]
            for wheel in _WHEELS
        }
        if rear_slip is not None:
            sliding = np.where(frame["brake"] > 0.0, rear_slip, 0.0)
            more.update(wheel_RL_slip_ratio=sliding, wheel_RR_slip_ratio=sliding)
        lap._enriched_cache = frame.assign(**more)
    return laps


def test_the_brake_balance_is_moved_to_the_split_that_evens_the_axles():
    setup = parse_setup(build_setup())  # 64 % to the front
    forward = _braking(0.80)
    even = balance_brakes(forward)
    assert even.even_front_pct == pytest.approx(74.3, abs=0.2)
    (advice,) = sa.advise(forward, setup)
    off = advice.symptom
    assert off.key == sa.BRAKE_BALANCE_OFF and (off.laps, off.of) == (3, 3) and not off.driver
    assert off.figures["off_pts"] == pytest.approx(even.even_front_pct - 80.0)
    assert off.figures["front_now_pct"] == pytest.approx(80.0, abs=0.1)
    assert off.figures["balance_s"] == pytest.approx(20.0, abs=0.2)
    assert "balance_from_setup" not in off.figures
    assert advice.step == sa.BASE
    change = advice.change
    assert (change.parameter, change.direction, change.target) == (sa.BRAKE_BALANCE, -1, 58.0)

    # Too far to the rear: forward by as much.
    (back,) = sa.advise(_braking(0.70), setup)
    assert back.symptom.figures["off_pts"] == pytest.approx(4.3, abs=0.2)
    assert (back.change.direction, back.change.target) == (1, 68.0)
    # Without the set-up file: which way and how far.
    (blind,) = sa.advise(_braking(0.70), None)
    assert (blind.change.direction, blind.change.target, blind.change.step) == (1, None, 4.0)
    # Within what the reading is good for, the balance stays.
    assert sa.advise(_braking(0.75), setup) == []
    assert abs(74.3 - 75.0) < sa.BRAKE_BALANCE_MIN_PTS


def test_the_balance_goes_to_the_rear_only_for_a_driver_who_brakes_near_the_limit():
    """The harder a car slows, the more of its weight is in front: the even split of gentle
    braking is further back than the one of the limit."""
    setup = parse_setup(build_setup())
    gentle = _braking(0.80, force=0.5)
    reading = balance_brakes(gentle)
    assert reading.used_pct == pytest.approx(38.0, abs=0.5)
    assert reading.used_pct < sa.BALANCE_MIN_USED_PCT
    assert reading.even_front_pct < reading.front_now_pct - 5.0, "it does read too far forward"
    assert sa.advise(gentle, setup) == []
    # To the front it is moved however gently the car is braked: that way no axle locks first.
    (forward,) = sa.advise(_braking(0.70, force=0.5), setup)
    assert (forward.symptom.key, forward.change.direction) == (sa.BRAKE_BALANCE_OFF, 1)
    # Braked hard enough, the same balance is moved back.
    hard = _braking(0.80)
    assert balance_brakes(hard).used_pct > sa.BALANCE_MIN_USED_PCT
    assert [item.change.direction for item in sa.advise(hard, setup)] == [-1]


def test_an_axle_past_its_grip_does_not_say_what_its_brake_asks():
    """A tyre past its grip gives what it holds: the share of the force its axle makes is
    then no measure of the brake balance, and the one of the set-up is taken for it."""
    setup = parse_setup(build_setup())  # 64 % to the front
    sliding = _braking(0.70, rear_slip=0.5)
    reading = balance_brakes(sliding)
    assert reading.rear_past_pct == pytest.approx(100.0)
    assert reading.rear_past_pct > sa.BALANCE_PAST_GRIP_PCT
    assert reading.front_past_pct == 0.0
    (advice,) = sa.advise(sliding, setup)
    figures = advice.symptom.figures
    assert figures["balance_from_setup"] == 1.0 and figures["front_now_pct"] == 64.0
    assert figures["off_pts"] == pytest.approx(reading.even_front_pct - 64.0)
    assert (advice.change.direction, advice.change.target) == (1, 74.0)
    # Without the set-up there is only the force to go by.
    (blind,) = sa.advise(sliding, None)
    assert blind.symptom.figures["front_now_pct"] == pytest.approx(70.0, abs=0.1)
    assert "balance_from_setup" not in blind.symptom.figures
    # Tyres that slip under their grip are read as they are.
    (under,) = sa.advise(_braking(0.70, rear_slip=0.06), setup)
    assert under.symptom.figures["front_now_pct"] == pytest.approx(70.0, abs=0.1)


def test_an_axle_that_locks_first_is_moved_to_where_the_tyres_ask():
    # The rear wheels are seen locked in every lap: the symptom is theirs, the figure the split's.
    stint = _braking(0.70)
    for lap in stint:
        frame = lap._enriched_cache
        rows = np.arange(len(frame))
        locked = ((rows >= 150) & (rows < 200)).astype(float)
        pedal = np.where(frame["brake"] > 0.0, np.clip((rows - 100) / 50.0, 0.0, 0.9), 0.0)
        lap._enriched_cache = frame.assign(
            wheel_RR_lockup=locked, wheel_RL_lockup=locked, brake=pedal
        )
    reading = balance_brakes(stint)
    found = {symptom.key: symptom for symptom in sa.symptoms(stint)}
    assert sa.REAR_LOCKS_FIRST in found and sa.BRAKE_BALANCE_OFF not in found
    rear = found[sa.REAR_LOCKS_FIRST]
    assert rear.figures["even_front_pct"] == pytest.approx(reading.even_front_pct)
    change = sa.change_for(rear, parse_setup(build_setup()))
    off = reading.even_front_pct - reading.front_now_pct
    assert change.direction == 1 and change.step == round(off) > sa.BRAKE_BALANCE_STEP


def test_brakes_that_run_out_before_the_tyres_ask_for_more_strength():
    figures = {"strength_factor": 1.24, "gain_pct": 30.0, "full_pedal_g": 0.9, "best_g": 1.18}
    short = sa.Symptom(sa.BRAKES_SHORT_OF_GRIP, 5, 5, 1.0, figures)
    change = sa.change_for(short, parse_setup(build_setup()))
    assert (change.parameter, change.direction, change.target) == (sa.BRAKE_STRENGTH, 1, 745.0)
    assert change.step == pytest.approx(0.24)
    # Without the set-up file: which way and how far.
    assert sa.change_for(short, None).target is None
    # A sizing is followed only so far in one go.
    far = sa.Symptom(sa.BRAKES_SHORT_OF_GRIP, 5, 5, 1.0, {"strength_factor": 2.4})
    assert sa.change_for(far, parse_setup(build_setup())).target == 900.0


def test_a_split_that_points_the_other_way_from_the_locked_wheels_is_not_followed():
    setup = parse_setup(build_setup())
    # The rear locks first, yet the split would move the balance to the rear: a step forward.
    rear = sa.Symptom(sa.REAR_LOCKS_FIRST, 3, 3, 1.0, {"off_pts": -4.0})
    assert sa.change_for(rear, setup).target == 64.0 + sa.BRAKE_BALANCE_STEP
    front = sa.Symptom(sa.FRONT_LOCKS_FIRST, 3, 3, 1.0, {"off_pts": -4.0})
    assert sa.change_for(front, setup).target == 60.0
    # Never past what the garage holds.
    far = sa.Symptom(sa.BRAKE_BALANCE_OFF, 3, 3, 1.0, {"off_pts": 40.0})
    assert sa.change_for(far, setup).target == 64.0 + sa.BRAKE_BALANCE_MAX_STEP


def test_a_pedal_used_as_a_switch_gets_the_strength_the_tyres_ask_for():
    setup = parse_setup(build_setup())
    harsh = sa.Symptom(sa.HARSH_BRAKING, 3, 3, 1.0, {"strength_factor": 0.72}, True)
    assert sa.change_for(harsh, setup).target == pytest.approx(430.0)
    # Laps that do not size the brakes: the step of always.
    plain = sa.Symptom(sa.HARSH_BRAKING, 3, 3, 1.0, {}, True)
    assert sa.change_for(plain, setup).target == 510.0


def test_a_driver_who_holds_the_pedal_at_its_end_is_told_from_one_who_feeds_it_in():
    stamped = _lap(brake=_switch((100, 300)))
    fed = _lap(brake=_progressive((100, 300)))
    assert sa.pedal_held([stamped, stamped, fed])
    assert not sa.pedal_held([fed, fed, stamped])
    assert not sa.pedal_held([]) and not sa.pedal_held([_lap()])


# ---------------------------------------------------------------------------
# How the loaded tyres stand on the road
# ---------------------------------------------------------------------------


def _leaning(front_deg: float, rear_deg: float = 0.0) -> LapTelemetry:
    """A lap with a hard right-hander (rows 400 to 600): the left wheels carry it, and lean
    this many degrees outwards on the road."""
    corner = _on((400, 600))
    channels = {"accel_lat_mps2": corner * 1.1 * G}
    for wheel, lean in (("FL", front_deg), ("FR", 0.0), ("RL", rear_deg), ("RR", 0.0)):
        left = wheel.endswith("L")
        channels[f"wheel_{wheel}_vertical_load_n"] = 3000.0 * (
            1.0 + (0.6 if left else -0.6) * corner
        )
        # On the straight the camber of the set-up; LFS gives a left wheel that leans out positive.
        channels[f"wheel_{wheel}_lean_rel_road_rad"] = np.radians(
            np.where(corner > 0, lean, -3.0 if left else 3.0)
        )
    return _lap(**channels)


def test_a_loaded_tyre_that_leans_outwards_asks_for_more_negative_camber():
    lap = _leaning(2.3)
    (found,) = sa.symptoms([lap])
    assert found.key == sa.FRONT_TYRES_LEAN_OUT and not found.driver
    assert found.figures["lean_deg"] == pytest.approx(2.3)
    setup = parse_setup(build_setup())  # front camber +1.0 and +1.1
    (advice,) = sa.advise([lap], setup)
    assert advice.step == sa.BASE
    change = advice.change
    assert (change.parameter, change.direction, change.step) == (sa.FRONT_CAMBER, -1, 2.3)
    assert (change.current, change.target) == (pytest.approx(1.05), pytest.approx(-1.25))
    # Both wheels move by the same amount: a set-up that differs side to side stays so.
    moved = sa.apply_change(setup, change)
    assert (moved.front.camber_left_deg, moved.front.camber_right_deg) == (-1.3, -1.2)
    assert moved.rear.camber_left_deg == setup.rear.camber_left_deg
    # Without the set-up: which way and how far.
    (blind,) = sa.advise([lap], None)
    assert blind.change.target is None and blind.change.step == 2.3


def test_each_axle_is_read_by_its_own_tyres_and_small_leans_are_left_alone():
    both = {a.symptom.key: a for a in sa.advise([_leaning(1.2, 0.9)], parse_setup(build_setup()))}
    assert set(both) == {sa.FRONT_TYRES_LEAN_OUT, sa.REAR_TYRES_LEAN_OUT}
    assert both[sa.REAR_TYRES_LEAN_OUT].change.parameter == sa.REAR_CAMBER
    assert both[sa.REAR_TYRES_LEAN_OUT].change.target == pytest.approx(-0.15 - 0.9)
    assert sa.symptoms([_leaning(0.3, 0.2)]) == [], "within what is not worth a change"
    assert sa.symptoms([_leaning(-1.5)]) == [], "leaning inwards: nothing measured says what to do"
    # A lap that hardly corners says nothing of how its tyres stand.
    gentle = _leaning(2.3)
    gentle._enriched_cache = gentle._enriched_cache.assign(accel_lat_mps2=_on((400, 600)) * 0.3 * G)
    assert sa.symptoms([gentle]) == []


def test_camber_at_the_end_of_its_range_is_not_proposed():
    from lfs_telemetry.telemetry.setup_file import CAMBER_RANGE_DEG

    setup = with_values(parse_setup(build_setup()), front_camber_deg=-4.0)
    (advice,) = sa.advise([_leaning(2.3)], setup)
    assert advice.change.target == pytest.approx(CAMBER_RANGE_DEG[0]), "as far as the garage goes"
    at_the_end = with_values(setup, front_camber_deg=CAMBER_RANGE_DEG[0])
    assert sa.advise([_leaning(2.3)], at_the_end) == [], "nothing the garage can do"


def test_the_camber_goes_to_the_axle_that_works_harder_in_the_corners():
    def keys(balance_deg: float) -> set[str]:
        lap = _leaning(1.2, 0.9)
        lap._enriched_cache = lap._enriched_cache.assign(
            slip_angle_balance_rad=np.full(N, math.radians(balance_deg))
        )
        return {s.key for s in sa.symptoms([lap])} & {
            sa.FRONT_TYRES_LEAN_OUT,
            sa.REAR_TYRES_LEAN_OUT,
        }

    # The front tyres slip a little more than the rear ones: grip at the rear would not
    # make the car faster (measured: it made it slower).
    assert keys(0.4) == {sa.FRONT_TYRES_LEAN_OUT}
    assert keys(-0.4) == {sa.REAR_TYRES_LEAN_OUT}
    # Neither axle works harder: both are worth bringing upright.
    assert keys(0.1) == {sa.FRONT_TYRES_LEAN_OUT, sa.REAR_TYRES_LEAN_OUT}
