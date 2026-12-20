"""The braking of a car read from its wheels (``telemetry.braking``)."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from lfs_telemetry.telemetry import LapTelemetry
from lfs_telemetry.telemetry import braking as b
from lfs_telemetry.telemetry.calibrate import CarSpec

G = 9.80665
N = 1000  # 100 s at 10 Hz


def front_tyre(slip: np.ndarray) -> np.ndarray:
    """A tyre whose grip rises to 1.2 at 7.5 % of slip and falls to 1.0."""
    rising = 1.2 * np.minimum(slip / 0.075, 1.0)
    return np.where(slip <= 0.075, rising, np.maximum(1.0, 1.2 - 2.0 * (slip - 0.075)))


def rear_tyre(slip: np.ndarray) -> np.ndarray:
    """A tyre whose grip rises to 1.3 at 3.5 % of slip and falls to 1.04, locked or not."""
    rising = 1.3 * np.minimum(slip / 0.035, 1.0)
    return np.where(slip <= 0.035, rising, np.maximum(1.04, 1.3 - 4.0 * (slip - 0.035)))


def braking_lap(
    *,
    front_to: float = 0.06,
    rear_to: float = 0.30,
    rear_locked: tuple[int, int] | None = None,
    wheels: bool = True,
) -> LapTelemetry:
    """A lap that brakes hard in a straight line (rows 100 to 300), then into a corner.

    In the straight line the slip of the front tyres goes from 1 % to
    ``front_to`` and that of the rear ones from 1 % to ``rear_to``; the
    rear wheels are locked over ``rear_locked``. Rows 300 to 360 brake
    and turn; rows 500 to 700 are a corner on the left wheels.
    """
    brake, lateral, forward = np.zeros(N), np.zeros(N), np.zeros(N)
    brake[100:300], forward[100:300] = 0.9, -1.0 * G
    brake[300:360], forward[300:360], lateral[300:360] = 0.3, -0.3 * G, 0.5 * G
    lateral[500:700] = 1.0 * G
    raw = pd.DataFrame(
        {
            "time_ms": np.arange(N) * 100.0,
            "current_lap_dist_m": np.linspace(0.0, 3000.0, N),
            "speed_ms": np.full(N, 30.0),
        }
    )
    channels: dict[str, np.ndarray] = {
        "brake": brake,
        "accel_lat_mps2": lateral,
        "accel_long_mps2": forward,
    }
    if wheels:
        slips = {"F": np.zeros(N), "R": np.zeros(N)}
        slips["F"][100:300] = np.linspace(0.01, front_to, 200)
        slips["R"][100:300] = np.linspace(0.01, rear_to, 200)
        slips["F"][300:360] = slips["R"][300:360] = 0.005
        if rear_locked is not None:
            slips["R"][rear_locked[0] : rear_locked[1]] = 1.0
        for wheel in ("FL", "FR", "RL", "RR"):
            front = wheel.startswith("F")
            load = np.full(N, 2800.0 if front else 2000.0)
            load[100:300] = 3600.0 if front else 1100.0
            if wheel.endswith("L"):
                load[500:700] *= 1.6  # the corner is carried by the left wheels
            else:
                load[500:700] *= 0.4
            slip = slips["F" if front else "R"]
            grip = front_tyre(slip) if front else rear_tyre(slip)
            across, angle = np.zeros(N), np.zeros(N)
            across[500:700] = 1.05 * load[500:700]
            angle[500:700] = np.tan(np.radians(4.0))
            across[300:360] = 0.4 * load[300:360]
            channels[f"wheel_{wheel}_vertical_load_n"] = load
            channels[f"wheel_{wheel}_tyre_long_force_n"] = -grip * load * (brake > 0)
            channels[f"wheel_{wheel}_tyre_lat_force_n"] = across
            channels[f"wheel_{wheel}_slip_ratio"] = -slip  # LFS: negative under braking
            channels[f"wheel_{wheel}_tan_slip_angle"] = angle
    lap = LapTelemetry(raw=raw, car=CarSpec(), source_path=Path("braking.csv"))
    lap._enriched_cache = raw.assign(**channels)
    return lap


def stint(**how) -> list[LapTelemetry]:
    """Three laps alike: a step of the curve needs its samples."""
    return [braking_lap(**how) for _ in range(3)]


def test_the_curve_of_a_tyre_is_its_grip_by_slip_ratio_as_the_laps_showed_it():
    rear = b.tyre_curve(stint(), ("RL", "RR"))
    assert rear is not None
    assert rear.peak_grip == pytest.approx(1.3, abs=0.06)
    assert rear.peak_slip == pytest.approx(0.035, abs=0.011), "where the tyre peaks"
    assert rear.peak_seen, "the wheels went past it: the curve falls"
    assert rear.grip[-1] == pytest.approx(1.04, abs=0.02), "and what is left far past it"
    assert rear.locked_grip is None, "no wheel was seen locked"
    assert list(rear.slip) == sorted(rear.slip) and all(
        n >= b.CURVE_MIN_SAMPLES for n in rear.samples
    )


def test_a_curve_still_rising_says_the_tyres_were_never_taken_to_their_peak():
    front = b.tyre_curve(stint(front_to=0.06), ("FL", "FR"))
    assert front is not None and not front.peak_seen
    assert front.peak_grip < 1.2, "the most seen, short of what the tyre has"
    assert front.peak_slip == pytest.approx(0.055, abs=0.011)
    # Taken further, the same tyre shows its peak.
    further = b.tyre_curve(stint(front_to=0.20), ("FL", "FR"))
    assert further is not None and further.peak_seen
    assert further.peak_grip == pytest.approx(1.2, abs=0.05)
    assert further.peak_slip == pytest.approx(0.075, abs=0.011)


def test_a_locked_wheel_gives_what_the_curve_says_of_it():
    locked = b.tyre_curve(stint(rear_locked=(200, 300)), ("RL", "RR"))
    assert locked is not None and locked.locked_grip == pytest.approx(1.04, abs=0.01)


def test_the_braking_is_split_into_its_phases():
    phases = b.braking_phases(braking_lap().enriched)
    assert phases is not None
    assert int(phases[b.HARD_STRAIGHT].sum()) == 200
    assert int(phases[b.ENTRY].sum()) == 60, "on the brakes and turning"
    assert int(phases[b.LIGHT_STRAIGHT].sum()) == 0
    assert not (phases[b.HARD_STRAIGHT] & phases[b.ENTRY]).any()


def test_the_review_says_where_each_axle_works_on_its_curve():
    review = b.review_braking(stint(rear_locked=(250, 300)))
    assert review is not None and review.laps == 3
    assert review.peak_decel_g == pytest.approx(1.0, abs=0.01)
    hard = review.hard
    assert hard is not None and hard.seconds == pytest.approx(20.0, abs=0.2)
    assert hard.decel_g == pytest.approx(1.0, abs=0.01)
    assert hard.front_load_pct == pytest.approx(100.0 * 3600.0 / 4700.0, abs=0.1)
    # The front tyres never get past their peak (it was not even reached)...
    assert hard.front.locked_pct == 0.0 and hard.front.past_pct < 5.0
    # ...while the rear ones spend most of the braking past theirs, a quarter of it locked.
    assert hard.rear.locked_pct == pytest.approx(25.0, abs=1.0)
    assert hard.rear.past_pct > 50.0 and hard.rear.under_pct < 15.0
    assert hard.rear_locked_s == pytest.approx(5.0, abs=0.2)
    shares = (hard.rear.under_pct, hard.rear.at_peak_pct, hard.rear.past_pct, hard.rear.locked_pct)
    assert sum(shares) == pytest.approx(100.0)
    entry = review.entry
    assert entry is not None and entry.seconds == pytest.approx(6.0, abs=0.2)
    assert entry.rear.under_pct == pytest.approx(100.0) and entry.rear_locked_s == 0.0
    assert entry.decel_g == pytest.approx(0.3, abs=0.01)


def test_the_loaded_tyre_says_what_it_gives_sideways():
    side = b.side_grip_by_brake_slip([braking_lap()], ("FL", "FR"))
    assert side is not None
    # The left wheel carries the corner, with no brake slip: 1.05 of its load sideways.
    assert side.slip[0] == pytest.approx(0.005) and side.grip[0] == pytest.approx(1.05, abs=0.01)
    assert side.samples[0] == 200, "only the wheel over its usual load is looked at"


def test_laps_that_do_not_carry_the_wheels_have_no_review():
    bare = braking_lap(wheels=False)
    assert b.tyre_curve([bare], ("FL", "FR")) is None
    assert b.side_grip_by_brake_slip([bare], ("FL", "FR")) is None
    assert b.review_braking([bare]) is None
    assert b.review_braking([]) is None
    # A lap that never brakes has no phases.
    coasting = braking_lap()
    coasting._enriched_cache = coasting._enriched_cache.assign(brake=np.zeros(N))
    assert b.braking_phases(coasting.enriched) is None
    assert b.review_braking([coasting]) is None


# ---------------------------------------------------------------------------
# How the brakes are sized against the tyres
# ---------------------------------------------------------------------------

WEIGHT = 9000.0  # N
STATIC, TRANSFER, OTHER = 0.60, 0.20, 0.02  # front share at rest, share a g, g of air


def sized_lap(front_gain: float, rear_gain: float, *, pedal_to: float = 1.0) -> LapTelemetry:
    """A lap of a car whose brakes make ``front_gain`` and ``rear_gain`` of its weight at full pedal.

    Three stops in a straight line with the pedal pressed evenly from
    nothing to ``pedal_to``, on the tyres of :func:`front_tyre` and
    :func:`rear_tyre`: an axle asked for more than its tyres hold locks.
    The load moves forward with the deceleration as in a real car.
    """
    rows = 3 * 300 + 100
    pedal = np.zeros(rows)
    for stop in range(3):
        pedal[stop * 300 : stop * 300 + 280] = np.linspace(0.0, pedal_to, 280)
    decel = np.zeros(rows)
    force = {"F": np.zeros(rows), "R": np.zeros(rows)}
    slip = {"F": np.zeros(rows), "R": np.zeros(rows)}
    share = np.full(rows, STATIC)
    for _ in range(30):  # the load and the deceleration settle each other
        share = STATIC + TRANSFER * decel
        for axle, gain, tyre, peak_slip, peak, locked in (
            ("F", front_gain, front_tyre, 0.075, 1.2, 1.0),
            ("R", rear_gain, rear_tyre, 0.035, 1.3, 1.04),
        ):
            carried = share if axle == "F" else 1.0 - share
            asked = gain * pedal
            holds = asked <= peak * carried
            slip[axle] = np.where(holds, peak_slip * asked / (peak * carried), 1.0)
            force[axle] = np.where(holds, asked, locked * carried)
            del tyre
        decel = np.where(pedal > 0.0, force["F"] + force["R"] + OTHER, 0.0)
    raw = pd.DataFrame(
        {
            "time_ms": np.arange(rows) * 100.0,
            "current_lap_dist_m": np.linspace(0.0, 3000.0, rows),
            "speed_ms": np.full(rows, 40.0),
        }
    )
    channels: dict[str, np.ndarray] = {
        "brake": pedal,
        "accel_lat_mps2": np.zeros(rows),
        "accel_long_mps2": -decel * G,
    }
    for wheel in ("FL", "FR", "RL", "RR"):
        axle = wheel[0]
        carried = share if axle == "F" else 1.0 - share
        channels[f"wheel_{wheel}_vertical_load_n"] = WEIGHT * carried / 2.0
        channels[f"wheel_{wheel}_tyre_long_force_n"] = -WEIGHT * force[axle] / 2.0
        channels[f"wheel_{wheel}_tyre_lat_force_n"] = np.zeros(rows)
        channels[f"wheel_{wheel}_slip_ratio"] = -slip[axle]
        channels[f"wheel_{wheel}_tan_slip_angle"] = np.zeros(rows)
    lap = LapTelemetry(raw=raw, car=CarSpec(), source_path=Path("sized.csv"))
    lap._enriched_cache = raw.assign(**channels)
    return lap


def test_the_brakes_are_sized_from_three_straight_lines_of_the_laps():
    # Brakes that give 1.05 of the weight in front and 0.30 behind at full pedal: 78 % to the front.
    sizing = b.size_brakes([sized_lap(1.05, 0.30)] * 3)
    assert sizing is not None
    assert sizing.front_static_pct == pytest.approx(60.0, abs=0.5)
    assert sizing.transfer_pct_per_g == pytest.approx(20.0, abs=0.5)
    assert sizing.front_gain == pytest.approx(1.05, abs=0.01)
    assert sizing.rear_gain == pytest.approx(0.30, abs=0.01)
    assert sizing.front_now_pct == pytest.approx(100.0 * 1.05 / 1.35, abs=0.5)
    assert sizing.other_g == pytest.approx(0.02, abs=0.005)
    # With the pedal at its end both axles are asked for more than their tyres hold: they
    # lock, and the car slows with what locked tyres give (1.0 in front, 1.04 behind).
    assert sizing.past_grip == "both"
    assert sizing.front_peak == pytest.approx(1.2, abs=0.08)
    assert sizing.rear_peak == pytest.approx(1.3, abs=0.12)
    front_share = 0.60 + 0.20 * sizing.full_pedal_g
    locked = 1.0 * front_share + 1.04 * (1.0 - front_share) + 0.02
    assert sizing.full_pedal_g == pytest.approx(locked, abs=0.01)


def test_the_best_sizing_puts_each_axle_at_its_grip_with_the_load_it_carries_then():
    sizing = b.size_brakes([sized_lap(1.05, 0.30)] * 3)
    assert sizing is not None
    front_share = (sizing.front_static_pct + sizing.transfer_pct_per_g * sizing.best_g) / 100.0
    front = sizing.front_peak * front_share
    rear = b.REAR_AIM * sizing.rear_peak * (1.0 - front_share)
    assert sizing.best_g == pytest.approx(front + rear + sizing.other_g, abs=0.005)
    assert sizing.best_front_pct == pytest.approx(100.0 * front / (front + rear), abs=0.2)
    # More to the front than the brakes give, and less brake: the pedal at its end locks all four.
    assert sizing.best_front_pct > sizing.front_now_pct + 2.0
    assert sizing.strength_factor == pytest.approx((front + rear) / 1.35, abs=0.01)
    assert sizing.strength_factor < 1.0
    assert sizing.best_g > sizing.full_pedal_g and sizing.gain_pct > 5.0


def test_laps_that_do_not_take_the_tyres_to_their_grip_do_not_size_the_brakes():
    # Half the pedal at most: no axle gets to its peak, so nothing says what the tyres hold.
    assert b.size_brakes([sized_lap(0.70, 0.20, pedal_to=0.5)] * 3) is None
    # The rear tyres lock but the front ones stay far from their grip: what they hold is not known.
    assert b.size_brakes([sized_lap(0.70, 0.30)] * 3) is None
    assert b.size_brakes([]) is None
    assert b.size_brakes([braking_lap(wheels=False)]) is None


# ---------------------------------------------------------------------------
# A pedal held at its end
# ---------------------------------------------------------------------------


def stamped_lap(front_gain: float = 0.70) -> LapTelemetry:
    """A lap at 100 Hz of a driver who stamps the pedal to its end and holds it, three times.

    The front tyres stay under their peak; the rear ones go through
    theirs in the first three tenths and are locked for the rest of every
    stop, so the force their brake makes is never seen following the pedal.
    """
    rows, stop = 3 * 600 + 200, 400
    pedal, decel = np.zeros(rows), np.zeros(rows)
    slips = {"F": np.zeros(rows), "R": np.zeros(rows)}
    for index in range(3):
        first = 100 + index * 600
        pedal[first : first + stop] = 1.0
        decel[first : first + stop] = 0.9
        steady_front = 0.075 * (front_gain / 0.80) / 1.2
        slips["F"][first : first + stop] = steady_front
        slips["F"][first : first + 30] = np.concatenate(
            (np.linspace(0.0, 0.09, 20), np.linspace(0.09, steady_front, 10))
        )
        slips["R"][first : first + stop] = 1.0
        slips["R"][first : first + 30] = np.linspace(0.0, 0.05, 30)
    share = np.where(pedal > 0.0, 0.80, 0.60)
    raw = pd.DataFrame(
        {
            "time_ms": np.arange(rows) * 10.0,
            "current_lap_dist_m": np.linspace(0.0, 3000.0, rows),
            "speed_ms": np.full(rows, 40.0),
        }
    )
    channels: dict[str, np.ndarray] = {
        "brake": pedal,
        "accel_lat_mps2": np.zeros(rows),
        "accel_long_mps2": -decel * G,
    }
    for wheel in ("FL", "FR", "RL", "RR"):
        front = wheel.startswith("F")
        slip = slips["F" if front else "R"]
        carried = share if front else 1.0 - share
        grip = front_tyre(slip) if front else rear_tyre(slip)
        channels[f"wheel_{wheel}_vertical_load_n"] = WEIGHT * carried / 2.0
        channels[f"wheel_{wheel}_tyre_long_force_n"] = -grip * WEIGHT * carried / 2.0 * (pedal > 0)
        channels[f"wheel_{wheel}_tyre_lat_force_n"] = np.zeros(rows)
        channels[f"wheel_{wheel}_slip_ratio"] = -slip
        channels[f"wheel_{wheel}_tan_slip_angle"] = np.zeros(rows)
    lap = LapTelemetry(raw=raw, car=CarSpec(), source_path=Path("stamped.csv"))
    lap._enriched_cache = raw.assign(**channels)
    return lap


def test_what_the_tyres_give_past_their_peak_is_read_from_the_curve():
    rear = b.tyre_curve(stint(), ("RL", "RR"))
    assert rear is not None
    # Past twice the slip of its peak the rear tyre of the tests gives 1.04 to 1.16.
    assert 1.04 <= rear.past_grip <= 1.12 and rear.past_grip < rear.peak_grip
    # A curve that was never seen past its peak: a share of the peak stands for it.
    front = b.tyre_curve(stint(front_to=0.06), ("FL", "FR"))
    assert front is not None
    assert front.past_grip == pytest.approx(b.PAST_PEAK_SHARE * front.peak_grip)


def test_a_pedal_held_at_its_end_is_sized_for_what_the_tyres_give_past_their_peak():
    laps = [sized_lap(1.05, 0.30)] * 3
    review = b.review_braking(laps)
    fed, held = b.size_brakes(laps, review), b.size_brakes(laps, review, pedal_held=True)
    assert fed is not None and held is not None
    assert held.pedal_held and not fed.pedal_held
    assert fed.front_aim == fed.front_peak
    assert fed.rear_aim == pytest.approx(b.REAR_AIM * fed.rear_peak)
    assert held.front_aim == pytest.approx(b.HELD_AIM * review.front_curve.past_grip)
    assert held.rear_aim == pytest.approx(b.REAR_AIM * b.HELD_AIM * review.rear_curve.past_grip)
    # Less is asked of the tyres, so the brakes are weaker and the car slows a little less:
    # what a wheel that slips needs to come back instead of locking.
    assert held.front_aim < fed.front_aim and held.rear_aim < fed.rear_aim
    assert held.strength_factor < fed.strength_factor and held.best_g < fed.best_g
    assert held.full_pedal_g == pytest.approx(fed.full_pedal_g), (
        "what the brakes do now is the same"
    )


def test_a_brake_that_is_never_seen_following_the_pedal_is_taken_from_the_balance():
    laps = [stamped_lap() for _ in range(3)]
    # The rear tyres are past their peak whenever the pedal is down: nothing to read their
    # brake from, and without the set-up the laps do not size the brakes.
    assert b.size_brakes(laps) is None
    # With the brake balance of the set-up, the rear brake is the front one by that split.
    sizing = b.size_brakes(laps, balance_front_pct=70.0)
    assert sizing is not None
    assert sizing.front_gain == pytest.approx(0.70, abs=0.02)
    assert sizing.rear_gain == pytest.approx(sizing.front_gain * 30.0 / 70.0)
    assert sizing.front_now_pct == pytest.approx(70.0)
    assert sizing.past_grip == "rear", "it locks with the pedal at its end, as the laps show"


def test_the_speed_is_the_one_over_the_ground_not_the_one_of_the_speedometer():
    # A front-wheel-drive car with its front wheels locked: the speedometer reads nothing.
    lap = braking_lap()
    frame = lap._enriched_cache
    stopped = np.where(frame["brake"] > 0, 0.0, 30.0)
    lap._enriched_cache = frame.assign(speed_ms=stopped)
    assert b.tyre_curve([lap] * 3, ("RL", "RR")) is None, "nothing above walking pace"
    lap._enriched_cache = lap._enriched_cache.assign(ground_speed_ms=np.full(N, 30.0))
    assert b.tyre_curve([lap] * 3, ("RL", "RR")) is not None


# ---------------------------------------------------------------------------
# Grip by load, and the split that evens the axles
# ---------------------------------------------------------------------------


def load_lap(
    *,
    front: tuple[float, float] = (1.80, 0.05),
    rear: tuple[float, float] = (1.90, 0.06),
    front_share: float = 0.70,
    wheels: bool = True,
    braking: bool = True,
) -> LapTelemetry:
    """A lap of tyres that hold ``a - b * load`` (load in kN) for their load.

    Rows 100 to 300 brake hard in a straight line, the front tyres making
    ``front_share`` of the force; from row 300 on the car corners at its
    limit one way and the other, so each wheel is seen at its limit from a
    fifth of its load at rest to nearly twice it.
    """
    brake, lateral, forward = np.zeros(N), np.zeros(N), np.zeros(N)
    if braking:
        brake[100:300], forward[100:300] = 0.9, -1.3 * G
    swing = np.zeros(N)
    swing[300:] = 0.8 * np.sin(np.linspace(0.0, 6.0 * np.pi, N - 300))
    lateral[300:] = swing[300:] * 1.5 * G
    raw = pd.DataFrame(
        {
            "time_ms": np.arange(N) * 100.0,
            "current_lap_dist_m": np.linspace(0.0, 3000.0, N),
            "speed_ms": np.full(N, 30.0),
        }
    )
    channels: dict[str, np.ndarray] = {
        "brake": brake,
        "accel_lat_mps2": lateral,
        "accel_long_mps2": forward,
    }
    if wheels:
        stopping = 12_000.0  # newtons the four tyres make on the brakes
        for wheel in ("FL", "FR", "RL", "RR"):
            is_front = wheel.startswith("F")
            a, per_kn = front if is_front else rear
            side = 1.0 if wheel.endswith("L") else -1.0
            load = np.full(N, 2800.0 if is_front else 2000.0) * (1.0 + side * swing)
            load[100:300] = 3600.0 if is_front else 1100.0
            across = np.zeros(N)
            across[300:] = (a - per_kn * load[300:] / 1000.0) * load[300:]
            along = np.zeros(N)
            if braking:
                share = front_share if is_front else 1.0 - front_share
                along[100:300] = -share * stopping / 2.0
            channels[f"wheel_{wheel}_vertical_load_n"] = load
            channels[f"wheel_{wheel}_tyre_long_force_n"] = along
            channels[f"wheel_{wheel}_tyre_lat_force_n"] = across
            channels[f"wheel_{wheel}_slip_ratio"] = np.where(along < 0.0, 0.03, 0.0)
    lap = LapTelemetry(raw=raw, car=CarSpec(), source_path=Path("load.csv"))
    lap._enriched_cache = raw.assign(**channels)
    return lap


def test_the_grip_of_a_tyre_is_read_as_a_line_of_its_load():
    laps = [load_lap() for _ in range(3)]
    front = b.grip_by_load(laps, ("FL", "FR"))
    rear = b.grip_by_load(laps, ("RL", "RR"))
    assert front is not None and rear is not None
    assert (front.at_no_load, front.per_kn) == pytest.approx((1.80, 0.05), abs=0.02)
    assert (rear.at_no_load, rear.per_kn) == pytest.approx((1.90, 0.06), abs=0.02)
    # A lightly loaded wheel holds more for its load than a heavily loaded one.
    light, heavy = rear.grip(np.array([500.0, 3500.0]))
    assert light == pytest.approx(1.87, abs=0.02) and heavy == pytest.approx(1.69, abs=0.02)
    # No wheel data, nothing to read.
    assert b.grip_by_load([load_lap(wheels=False)], ("FL", "FR")) is None


def test_the_even_split_is_what_each_axle_holds_under_the_load_it_carries():
    laps = [load_lap(front_share=0.70) for _ in range(3)]
    balance = b.balance_brakes(laps)
    assert balance is not None
    # On the brakes each front wheel carries 3600 N and each rear one 1100 N.
    front_holds = (1.80 - 0.05 * 3.6) * 3600.0
    rear_holds = (1.90 - 0.06 * 1.1) * 1100.0
    even = 100.0 * front_holds / (front_holds + rear_holds)
    assert balance.even_front_pct == pytest.approx(even, abs=0.5)
    assert balance.front_now_pct == pytest.approx(70.0, abs=0.1)
    off = balance.even_front_pct - balance.front_now_pct
    assert off > 3.0, "the rear tyres are asked for more than their share"
    assert balance.seconds == pytest.approx(20.0, abs=0.2)
    # With a grip that did not depend on the load the split would be that of the loads:
    # the rear axle, lightly loaded on the brakes, holds more than that.
    by_load_alone = 100.0 * 3600.0 / (3600.0 + 1100.0)
    assert balance.even_front_pct < by_load_alone - 0.5


def test_the_split_follows_the_brakes_and_the_even_one_does_not():
    forward = b.balance_brakes([load_lap(front_share=0.80) for _ in range(3)])
    back = b.balance_brakes([load_lap(front_share=0.70) for _ in range(3)])
    assert forward is not None and back is not None
    assert forward.front_now_pct == pytest.approx(80.0, abs=0.1)
    assert back.front_now_pct == pytest.approx(70.0, abs=0.1)
    assert forward.even_front_pct == pytest.approx(back.even_front_pct, abs=0.5)
    assert forward.front_now_pct > forward.even_front_pct, "too much to the front"
    assert back.front_now_pct < back.even_front_pct, "too much to the rear"


def test_the_split_says_how_hard_the_car_was_braked_and_which_axle_was_past_its_grip():
    laps = [load_lap(front_share=0.70) for _ in range(3)]
    balance = b.balance_brakes(laps)
    assert balance is not None
    # 12 kN of braking on tyres that hold 2 x 5832 N in front and 2 x 2017 N behind.
    assert balance.used_pct == pytest.approx(100.0 * 12_000.0 / (2 * 5832.0 + 2 * 2017.4), abs=0.5)
    assert (balance.front_past_pct, balance.rear_past_pct) == (0.0, 0.0), "3 % of slip"
    # One rear wheel past its grip for half of the braking: a quarter of the axle, by load.
    for lap in laps:
        frame = lap._enriched_cache
        rows = np.arange(len(frame))
        slipping = np.where((rows >= 100) & (rows < 200), 0.4, 0.03)
        lap._enriched_cache = frame.assign(wheel_RL_slip_ratio=slipping)
    past = b.balance_brakes(laps)
    assert past is not None
    assert past.rear_past_pct == pytest.approx(25.0, abs=0.5) and past.front_past_pct == 0.0
    assert b.PAST_GRIP_SLIP == 0.10
    assert past.even_front_pct == pytest.approx(balance.even_front_pct), "the split is the same"


def test_laps_that_do_not_brake_hard_or_have_no_wheels_do_not_say_the_split():
    assert b.balance_brakes([load_lap(braking=False) for _ in range(3)]) is None
    assert b.balance_brakes([load_lap(wheels=False) for _ in range(3)]) is None
    assert b.balance_brakes([]) is None
