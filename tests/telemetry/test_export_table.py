"""Numbers for an exported table (``telemetry.export_table``)."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from lfs_telemetry.telemetry import LapTelemetry
from lfs_telemetry.telemetry.export_table import (
    decimals_for,
    delta_to_reference,
    resample_by_distance,
    shown_column,
)
from lfs_telemetry.telemetry.observables import CarSpec


def _lap(name: str = "a.csv", *, duration_s: float = 60.0, **extra) -> LapTelemetry:
    """600 samples over 3000 m at a steady pace, with the given channels."""
    n = 600
    time_ms = np.linspace(0.0, duration_s * 1000.0, n)
    raw = pd.DataFrame(
        {
            "time_ms": time_ms,
            "current_lap_dist_m": np.linspace(0.0, 3000.0, n),
            "speed_ms": np.full(n, 3000.0 / duration_s),
        }
    )
    lap = LapTelemetry(raw=raw, car=CarSpec(), source_path=Path(name))
    lap._enriched_cache = raw.assign(**extra)
    return lap


def test_a_value_is_shown_in_its_unit_with_the_digits_it_deserves():
    assert shown_column("speed_ms", [50.123456]) == pytest.approx([180.4])  # km/h, a tenth
    assert shown_column("throttle", [0.98765]) == pytest.approx([98.8])  # per cent
    assert shown_column("accel_lat_mps2", [9.80665]) == pytest.approx([1.0])  # g
    assert shown_column("wheel_FL_vertical_load_n", [4321.9]) == pytest.approx([4.322])  # kN
    assert decimals_for("wheel_FL_lockup") == 0 and decimals_for("gear_lfs") == 0
    assert decimals_for("understeer_index") == 4, "no unit: four significant decimals"


def test_one_row_for_every_step_of_the_lap():
    lap = _lap(throttle=np.linspace(0.0, 1.0, 600))

    table = resample_by_distance(lap, ["throttle"], 10.0)

    assert list(table.columns) == ["distance_m", "time_s", "throttle"]
    assert table["distance_m"].tolist()[:3] == [0.0, 10.0, 20.0]
    assert len(table) == 301, "3000 m in steps of 10 m, the last one starting at the line"
    position = lap.raw["current_lap_dist_m"].to_numpy()
    inside = (position >= 500.0) & (position < 510.0)
    row = table[table["distance_m"] == 500.0].iloc[0]
    assert row["throttle"] == pytest.approx(lap.enriched["throttle"].to_numpy()[inside].mean())
    assert row["time_s"] == pytest.approx(lap.time_s[inside].min())


def test_a_flag_is_on_if_it_was_on_at_any_moment_of_the_step_and_a_gear_keeps_its_last():
    lock = np.zeros(600)
    lock[101] = 1.0  # one sample, at about 506 m
    gear = np.where(np.arange(600) < 101, 2.0, 3.0)  # the shift falls inside that step
    lap = _lap(wheel_FL_lockup=lock, gear_lfs=gear)

    table = resample_by_distance(lap, ["wheel_FL_lockup", "gear_lfs"], 10.0)

    row = table[table["distance_m"] == 500.0].iloc[0]
    assert row["wheel_FL_lockup"] == 1.0, "not the 0.5 a mean would give"
    assert row["gear_lfs"] == 3.0, "not 2.5"
    assert table["wheel_FL_lockup"].sum() == 1.0


def test_a_window_a_missing_channel_and_a_text_column():
    lap = _lap(throttle=np.linspace(0.0, 1.0, 600), car=["XFG"] * 600)

    table = resample_by_distance(lap, ["throttle", "brake", "car"], 5.0, window=(1000.0, 1100.0))

    assert list(table.columns) == ["distance_m", "time_s", "throttle"]
    assert table["distance_m"].min() >= 1000.0 and table["distance_m"].max() <= 1100.0
    # Steps are counted from the finish line, so two laps share their rows.
    assert (table["distance_m"] % 5.0 == 0.0).all()
    with pytest.raises(ValueError):
        resample_by_distance(lap, ["throttle"], 0.0)


def test_filling_an_empty_step_preserves_missing_readings_in_other_steps():
    # One sample per 5 m except for an empty step just before the finish.
    values = np.ones(600)
    values[100] = np.nan
    columns = ["throttle", "wheel_FL_lockup", "gear_lfs"]
    lap = _lap(**dict.fromkeys(columns, values))

    table = resample_by_distance(lap, columns, 5.0).set_index("distance_m")

    assert table.loc[500.0, columns].isna().all()
    assert table.loc[2995.0, columns].tolist() == [1, 0, 1]


def test_the_delta_to_the_reference_lap_at_any_position():
    reference = _lap("ref.csv", duration_s=60.0)
    slower = _lap("slow.csv", duration_s=66.0)  # loses 6 s evenly over the lap

    delta = delta_to_reference(reference, slower, [0.0, 1500.0, 3000.0])

    assert delta is not None
    assert delta == pytest.approx([0.0, 3.0, 6.0], abs=0.05)
    beyond = delta_to_reference(reference, slower, [5000.0])
    assert beyond is not None and np.isnan(beyond[0])
