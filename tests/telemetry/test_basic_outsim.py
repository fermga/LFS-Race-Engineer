"""Captures made with LFS's basic 64-byte OutSim packet (ERR-31).

The capture schema always writes the per-wheel, input and distance
columns; with the basic packet they are empty. An empty column is a
channel the capture does not have: nothing may be derived from it, least
of all zeros, and the lap must still be drawn by time.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from lfs_telemetry.studio.charts import LapArrayCache
from lfs_telemetry.telemetry import lap_cache
from lfs_telemetry.telemetry.car_calibration import CarSpec
from lfs_telemetry.telemetry.derived import enrich_dataframe
from lfs_telemetry.telemetry.lap import LAP_TIME_DURATION, LapTelemetry
from lfs_telemetry.telemetry.protocol.packets import WHEEL_ORDER
from tests.lap_builders import schema_frame, write_capture

# What can still be computed from position, velocity, acceleration and the
# dashboard, and what needs the extended packet.
_STILL_THERE = ("ground_speed_ms", "accel_long_mps2", "accel_lat_mps2", "g_total_g", "gear_lfs")
_NEEDS_OUTSIM2 = (
    "steer_rate_rads",
    "steer_reversal_rate_hz",
    "yaw_rate_theoretical_rads",
    "understeer_index",
    "ffb_load_ratio",
    "brake_power_w",
    "brake_bias_front_real",
    "trail_brake_intensity",
    "load_total_n",
    "transfer_long_n_real",
    "susp_compression_front_avg_m",
    "slip_angle_balance_rad",
    *(f"wheel_{c}_susp_speed_mps" for c in WHEEL_ORDER),
    *(f"wheel_{c}_lockup" for c in WHEEL_ORDER),
    *(f"wheel_{c}_tyre_long_force_n" for c in WHEEL_ORDER),
    *(f"friction_use_{c}" for c in WHEEL_ORDER),
    *(f"tyre_work_w_{c}" for c in WHEEL_ORDER),
)


@pytest.fixture
def basic_capture(tmp_path: Path) -> Path:
    return write_capture(tmp_path / "basic_lap01.csv", schema_frame(outsim2=False))


def test_the_file_has_the_columns_but_they_are_empty(basic_capture: Path):
    table = pd.read_csv(basic_capture, comment="#")
    assert "wheel_FL_susp_deflect_m" in table.columns and "input_steer" in table.columns
    assert table["wheel_FL_susp_deflect_m"].isna().all()
    assert table["indexed_distance_m"].isna().all()


def test_empty_columns_are_channels_the_lap_does_not_have(basic_capture: Path):
    lap = LapTelemetry.from_csv(basic_capture)

    assert lap.is_basic_outsim and lap.summary["basic_outsim"] is True
    for table in (lap.raw, lap.enriched):
        assert not [c for c in table.columns if c.startswith("wheel_")]
        assert "input_steer" not in table.columns and "indexed_distance_m" not in table.columns
    # Nothing derived from data that is not there...
    assert not set(_NEEDS_OUTSIM2) & set(lap.enriched.columns)
    # ... and what the basic packet does allow is still computed.
    for column in _STILL_THERE:
        assert lap.enriched[column].notna().all(), column
    assert lap.enriched["throttle_rate_per_s"].abs().max() > 0.1
    # The channel list offered to the user is that of the enriched table.
    offered = {info.column for info in lap.channels}
    assert "wheel_FL_susp_speed_mps" not in offered and "ground_speed_ms" in offered


def test_a_basic_capture_is_drawn_by_time(basic_capture: Path):
    lap = LapTelemetry.from_csv(basic_capture)
    n = len(lap.raw)

    assert not lap.axis.available and lap.lap_span is None
    assert lap.time_s.shape == (n,) and lap.time_s[0] == 0.0
    assert lap.time_s[-1] == pytest.approx((n - 1) * 0.01)
    cache = LapArrayCache()
    time, speed = cache.xy(lap, "ground_speed_ms", "time")
    assert time.size == n and np.isfinite(time).all() and np.isfinite(speed).all()
    assert cache.x_extent(lap, "time") == pytest.approx((0.0, (n - 1) * 0.01))
    # By distance there is nothing to place the samples with, and the cache says so.
    assert cache.x_extent(lap, "distance") is None
    # It is a lap all the same: as long as the time its rows cover.
    assert lap.facts.kind == "lap" and lap.facts.lap_time_source == LAP_TIME_DURATION
    assert lap.facts.lap_time_s == pytest.approx(n * 0.01)
    assert lap.facts.distance_m is None


def test_a_capture_with_the_extended_packet_is_not_flagged(tmp_path: Path):
    lap = LapTelemetry.from_csv(write_capture(tmp_path / "full_lap01.csv", schema_frame()))
    assert not lap.is_basic_outsim and lap.summary["basic_outsim"] is False
    assert lap.axis.available
    assert set(_NEEDS_OUTSIM2) <= set(lap.enriched.columns)
    # Suspension that moves gives a damper speed that is not zero.
    assert lap.enriched["wheel_FL_susp_speed_mps"].abs().max() > 0.01
    # Columns that are empty in any capture (no InSim here) are absent too.
    assert "ctx_track" not in lap.raw.columns
    assert not LapTelemetry.from_dataframe(schema_frame().iloc[:0]).is_basic_outsim


def test_a_basic_capture_goes_through_the_lap_cache_unchanged(basic_capture: Path):
    first = LapTelemetry.from_csv(basic_capture)
    columns = list(first.enriched.columns)
    assert lap_cache.load(basic_capture) is not None  # raw is a subset of enriched: cacheable

    again = LapTelemetry.from_csv(basic_capture)
    assert again._enriched_cache is not None, "served from the cache"
    assert list(again.enriched.columns) == columns
    assert list(again.raw.columns) == list(first.raw.columns)
    assert again.is_basic_outsim


def test_enrichment_derives_nothing_from_empty_columns():
    table = schema_frame(outsim2=False)
    out = enrich_dataframe(table, CarSpec())

    # The table that came in is all there, empty columns included...
    assert list(out.columns[: len(table.columns)]) == list(table.columns)
    assert out["wheel_FL_susp_deflect_m"].isna().all()
    # ... and no channel was made out of them. It used to give a damper
    # speed and a steering speed of exactly zero for the whole lap.
    assert not set(_NEEDS_OUTSIM2) & set(out.columns)
    assert out["ground_speed_ms"].notna().all()


def test_a_gap_in_a_channel_is_a_gap_in_its_rate_not_a_zero():
    table = schema_frame()
    table.loc[100:119, "wheel_FL_susp_deflect_m"] = np.nan
    table.loc[100:119, "input_steer"] = np.nan
    out = enrich_dataframe(table, CarSpec())

    speed = out["wheel_FL_susp_speed_mps"]
    assert speed.iloc[0] == 0.0  # no previous sample
    assert speed.iloc[100:121].isna().all()  # the gap and the first sample after it
    assert speed.iloc[1:100].notna().all() and speed.iloc[121:].notna().all()
    assert out["steer_rate_rads"].iloc[100:121].isna().all()
    assert out["steer_rate_rads"].iloc[121:].notna().all()
    # A channel without gaps is as before.
    assert out["wheel_RR_susp_speed_mps"].notna().all()
    assert out["throttle_rate_per_s"].iloc[0] == 0.0 and out["throttle_rate_per_s"].notna().all()
