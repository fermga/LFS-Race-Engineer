"""A lap in a dozen numbers (``telemetry.lap_kpis``)."""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from lfs_telemetry.telemetry import CarSpec, LapTelemetry, StintTelemetry
from lfs_telemetry.telemetry import lap_kpis as kpis
from tests.lap_builders import LENGTH, as_lap, drive, row_at

G = 9.80665
N = 1000  # samples: 100 s at 10 Hz, so one sample is 0.1 s and 0.1 % of the lap


def _lap(raw_too: dict[str, object] | None = None, /, **channels) -> LapTelemetry:
    """A lap with ``channels`` in its enriched table; ``raw_too`` is in the capture as well."""
    raw = pd.DataFrame(
        {
            "time_ms": np.arange(N) * 100.0,
            "current_lap_dist_m": np.linspace(0.0, 3000.0, N),
            "speed_ms": np.full(N, 30.0),
        }
    ).assign(**raw_too or {})
    lap = LapTelemetry(raw=raw, car=CarSpec(), source_path=Path("a.csv"))
    lap._enriched_cache = raw.assign(**channels)
    return lap


def _on(*spans: tuple[int, int]) -> np.ndarray:
    """A flag that is on over the given ``(first, last + 1)`` spans of samples."""
    flag = np.zeros(N)
    for first, stop in spans:
        flag[first:stop] = 1.0
    return flag


def test_a_figure_is_written_with_its_unit_or_a_dash():
    assert kpis.Kpi(181.4, "km/h", 0).text() == "181 km/h"
    assert kpis.Kpi(0.934, "g", 2).text() == "0.93 g"
    assert kpis.Kpi(12.0).text() == "12"
    assert kpis.Kpi(None, "km/h").text() == "—"
    assert kpis.Kpi(math.nan, "km/h").text("n/a") == "n/a"


def test_top_speed_is_the_speed_over_the_ground_in_km_h():
    ground = np.full(N, 40.0)
    ground[500] = 50.0
    lap = _lap({"vel_x": 0.0, "vel_y": ground})
    assert kpis.top_speed(lap).text() == "180 km/h"
    # A capture without OutSim has the speedometer only.
    assert kpis.top_speed(_lap()).text() == "108 km/h"


def test_the_pedals_as_shares_of_the_time_of_the_lap():
    throttle = np.zeros(N)
    throttle[:600] = 1.0  # floored for 60 s
    throttle[600:700] = 0.5  # part throttle for 10 s
    brake = np.zeros(N)
    brake[700:900] = 0.8  # 20 s on the brakes; the last 10 s on neither pedal
    lap = _lap(throttle=throttle, brake=brake)

    assert kpis.full_throttle_share(lap).value == pytest.approx(60.0)
    assert kpis.braking_share(lap).value == pytest.approx(20.0)
    assert kpis.coasting_share(lap).value == pytest.approx(10.0)
    assert kpis.brake_applications(lap).value == 1.0
    assert kpis.full_throttle_share(_lap()).value is None, "no pedal channel, no figure"


def test_a_share_is_of_time_not_of_samples():
    # The second half of the file is recorded three times slower: each
    # of its samples stands for three of the first half.
    clock = np.concatenate([np.arange(500) * 100.0, 50_000.0 + np.arange(500) * 300.0])
    throttle = np.zeros(N)
    throttle[500:] = 1.0
    lap = _lap(throttle=throttle)
    lap._enriched_cache["time_ms"] = clock

    share = kpis.full_throttle_share(lap).value
    assert share == pytest.approx(75.0, abs=0.5), "150 s of 200 s, not half the samples"


def test_a_hole_in_the_recording_is_not_driving_time():
    clock = np.arange(N) * 100.0
    clock[500:] += 60_000.0  # the recorder stopped for a minute
    throttle = np.zeros(N)
    throttle[500:] = 1.0
    lap = _lap(throttle=throttle)
    lap._enriched_cache["time_ms"] = clock

    assert kpis.full_throttle_share(lap).value == pytest.approx(50.0, abs=0.2)


def test_a_peak_is_what_the_lap_reaches_for_a_while_not_one_sample():
    lateral = np.zeros(N)
    lateral[100:200] = 1.2 * G  # ten seconds at 1.2 g
    lateral[500] = 4.0 * G  # one sample of noise
    longitudinal = np.zeros(N)
    longitudinal[300:350] = -1.0 * G
    longitudinal[600:650] = 0.4 * G
    # Nose to the north: the world axes are those of the car.
    world = {"accel_x": lateral, "accel_y": longitudinal, "heading": 0.0}
    lap = _lap(world, accel_lat_mps2=lateral, accel_long_mps2=longitudinal)

    assert kpis.peak_lateral_g(lap).value == pytest.approx(1.2, abs=0.01)
    assert kpis.peak_braking_g(lap).value == pytest.approx(1.0, abs=0.01)
    assert kpis.peak_traction_g(lap).value == pytest.approx(0.4, abs=0.01)
    assert kpis.cornering_share(lap).value == pytest.approx(10.0, abs=0.2)


def test_the_stint_gives_a_lap_the_peaks_and_the_top_speed_of_its_analysis():
    """The Stint tab took the largest sample of the file: a kerb, or the run to the line."""
    frame = drive(start_m=-60.0, end_m=LENGTH + 5.0, speed=lambda at: 30.0 if at > 0 else 55.0)
    position = np.arange(len(frame))
    line = row_at(frame, 0.0)
    lateral = np.where(position % 20 < 10, 1.3 * G, 0.0)  # at 1.3 g half of the lap
    lateral[line + 700] = 6.0 * G  # a kerb
    longitudinal = np.where(position % 20 >= 15, -1.1 * G, 0.3 * G)
    longitudinal[: line - 5] = 2.0 * G  # before the lap
    lap = as_lap(frame.assign(accel_x=lateral, accel_y=longitudinal, heading=0.0))
    row = StintTelemetry.from_laps([lap]).per_lap.iloc[0]

    assert row["peak_lat_g"] == kpis.peak_lateral_g(lap).value == pytest.approx(1.3)
    assert row["peak_long_g"] == kpis.peak_braking_g(lap).value == pytest.approx(1.1)
    assert kpis.peak_traction_g(lap).value == pytest.approx(0.3)
    assert row["top_speed_kmh"] == kpis.top_speed(lap).value == pytest.approx(108.0)


def test_seconds_with_a_wheel_locked_by_axle():
    lap = _lap(
        wheel_FL_lockup=_on((100, 130)),
        wheel_FR_lockup=_on((120, 150)),  # overlaps the left one for a second
        wheel_RL_lockup=_on((400, 410)),
        wheel_RR_lockup=_on(),
    )

    assert kpis.flag_seconds(lap, "wheel_*_lockup").value == pytest.approx(6.0)
    assert kpis.flag_seconds(lap, "wheel_*_lockup", kpis.FRONT).value == pytest.approx(5.0)
    assert kpis.flag_seconds(lap, "wheel_*_lockup", kpis.REAR).value == pytest.approx(1.0)
    assert kpis.flag_seconds(lap, "wheel_*_wheelspin").value is None, "no such channels"


def test_the_share_of_the_lap_with_a_tyre_at_its_limit():
    quiet = np.full(N, 0.3)
    busy = quiet.copy()
    busy[200:450] = 1.0
    lap = _lap(
        wheel_FL_slip_fraction=busy,
        wheel_FR_slip_fraction=quiet,
        wheel_RL_slip_fraction=quiet,
        wheel_RR_slip_fraction=quiet,
    )
    assert kpis.at_the_limit_share(lap).value == pytest.approx(25.0)


def test_the_hottest_tyre_at_the_end_of_the_lap():
    lap = _lap(
        wheel_FL_air_temp_c=np.linspace(30.0, 50.0, N),
        wheel_FR_air_temp_c=np.linspace(30.0, 62.0, N),
        wheel_RL_air_temp_c=np.full(N, 35.0),
        wheel_RR_air_temp_c=np.full(N, 36.0),
    )
    wheel, temperature = kpis.hottest_tyre(lap)
    assert wheel == "FR" and temperature.value == pytest.approx(62.0, abs=0.5)
    assert kpis.tyre_temperature_end(lap, "RL").text() == "35 °C"
    assert kpis.hottest_tyre(_lap()) == ("", kpis.Kpi(None))


def test_the_balance_is_read_in_the_corners_only():
    lateral = np.zeros(N)
    lateral[100:300] = 1.0 * G
    balance = np.full(N, math.radians(-9.0))  # on the straights: not counted
    balance[100:300] = math.radians(2.0)  # in the corner the front slides 2° more
    lap = _lap(accel_lat_mps2=lateral, slip_angle_balance_rad=balance)

    assert kpis.cornering_balance(lap).value == pytest.approx(2.0)
    straight = _lap(accel_lat_mps2=np.zeros(N), slip_angle_balance_rad=balance)
    assert kpis.cornering_balance(straight).value is None, "a lap without a corner"


def test_gear_changes_do_not_count_neutral_twice():
    gear = np.full(N, 2.0)
    gear[300:305] = 0.0  # through neutral...
    gear[305:600] = 3.0  # ...into third
    gear[600:] = 2.0
    assert kpis.gear_changes(_lap(gear_lfs=gear)).value == 2.0
    # The byte of OutGauge counts from reverse: neutral is 1 there.
    raw = np.full(N, 3.0)
    raw[300:305] = 1.0
    raw[305:] = 4.0
    assert kpis.gear_changes(_lap(gear=raw)).value == 1.0


def test_fuel_the_brake_bias_and_the_suspension():
    brake = np.zeros(N)
    brake[100:200] = 1.0
    bias = np.full(N, 0.5)
    bias[100:200] = 0.72
    lateral = np.zeros(N)
    lateral[400:600] = 1.0 * G
    lap = _lap(
        fuel=np.linspace(0.500, 0.487, N),
        brake=brake,
        brake_bias_front_real=bias,
        accel_lat_mps2=lateral,
        chassis_roll_per_lat_g_rad_per_g=np.full(N, math.radians(-2.5)),
        wheel_FL_susp_deflect_m=np.linspace(0.020, 0.080, N),
        wheel_FR_susp_deflect_m=np.linspace(0.020, 0.100, N),
        wheel_RL_susp_deflect_m=np.full(N, 0.050),
    )

    assert kpis.fuel_used(lap).text() == "1.30 %"
    assert kpis.brake_bias_front(lap).text() == "72 %"
    assert kpis.roll_per_g(lap).value == pytest.approx(2.5)
    assert kpis.suspension_travel(lap, kpis.FRONT).value == pytest.approx(79.2, abs=0.5)
    assert kpis.suspension_travel(lap, kpis.REAR).value == pytest.approx(0.0, abs=0.1)
    assert kpis.suspension_travel(_lap(), kpis.FRONT).value is None


def test_the_lap_time_is_written_as_a_lap_time():
    lap = _lap()
    figure = kpis.lap_time(lap)
    assert figure.value == pytest.approx(lap.facts.lap_time_s)
    assert figure.text() == "1:40.000", "minutes, seconds and thousandths"
    assert kpis.Kpi(59.5, "s", 3, "59.500").text() == "59.500"


def test_a_lap_with_a_refuel_has_no_fuel_figure():
    """The level goes up in the pits: what was burnt cannot be told from its two ends."""
    before = np.linspace(0.300, 0.290, N // 2)
    after = np.linspace(0.640, 0.630, N - N // 2)
    lap = _lap(fuel=np.concatenate([before, after]))

    assert kpis.fuel_used(lap).value is None
    assert kpis.fuel_used(lap).text() == "—"


def test_a_level_that_does_not_fall_is_no_fuel_burnt():
    assert kpis.fuel_used(_lap(fuel=np.full(N, 0.4))).text() == "0.00 %"


def test_a_lap_time_a_hair_under_a_whole_minute_carries_into_the_minutes():
    """Rounded to thousandths after the minutes were taken out, 119.9996 s read 1:60.000."""
    assert kpis.lap_time_text(119.9996) == "2:00.000"
    assert kpis.lap_time_text(59.9996) == "1:00.000"
    assert kpis.lap_time_text(59.9994) == "59.999"
    assert kpis.lap_time_text(83.4567) == "1:23.457"
    assert kpis.lap_time_text(0.0) == "0.000"
    # With the decimals of the marks of an axis, too.
    assert kpis.lap_time_text(59.96, 1) == "1:00.0" and kpis.lap_time_text(108.5, 1) == "1:48.5"
    assert kpis.lap_time_text(59.6, 0) == "1:00" and kpis.lap_time_text(65, 0) == "1:05"
    assert kpis.lap_time_text(58.25, 2) == "58.25" and kpis.lap_time_text(7, 0) == "7"
