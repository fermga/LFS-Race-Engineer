"""``ffb_load_ratio``: steering torque against a meaningful reference (ERR-08).

The channel used to be ``|torque| / 25 N·m`` clipped at 1.5 and called
``ffb_load_pct``. OutSim reports the torque on the front wheels (about
74 N·m typical, 284 N·m peak on a real XFG lap), so it sat on the clip.
"""

from __future__ import annotations

import json

import numpy as np
import pandas as pd
import pytest

from lfs_telemetry.telemetry import (
    LapTelemetry,
    StintTelemetry,
    channel_info,
    enrich_dataframe,
    observables,
)
from lfs_telemetry.telemetry.derived import FFB_REFERENCE_PERCENTILE, steer_torque_reference_nm
from lfs_telemetry.telemetry.observables import CarSpec, car_spec_for
from lfs_telemetry.telemetry.replay import read_csv_dataframe
from tests.synth import real_lap_csv


def _torque(n: int = 4000) -> np.ndarray:
    """Front-wheel steering torque of a road car: +-150 N·m with a few spikes."""
    t = np.arange(n) * 0.01
    torque = 120.0 * np.sin(2 * np.pi * 0.11 * t) + 30.0 * np.sin(2 * np.pi * 0.83 * t)
    torque[n // 3] = 280.0  # kerb strike
    torque[2 * n // 3] = -260.0
    return torque


def _frame(torque: np.ndarray) -> pd.DataFrame:
    return pd.DataFrame(
        {"time_ms": np.arange(torque.size) * 10, "car": "XFG", "steer_torque_nm": torque}
    )


def test_ratio_is_not_pegged_on_a_real_car_torque_range():
    out = enrich_dataframe(_frame(_torque()), CarSpec())
    ratio = out["ffb_load_ratio"]
    assert "ffb_load_pct" not in out.columns
    assert ratio.min() >= 0.0
    assert 0.2 < ratio.median() < 0.8  # the old channel had a median of 1.5
    # The reference is the lap's own 99.5th percentile, so the lap sits
    # between 0 and 1 except for the spikes.
    assert ratio.quantile(0.99) <= 1.0
    assert 0.0 < (ratio > 1.0).mean() <= 0.006
    assert ratio.max() == pytest.approx(280.0 / np.percentile(np.abs(_torque()), 99.5))


def test_reference_comes_from_the_lap_when_the_car_has_none():
    torque = _torque()
    ref, origin = steer_torque_reference_nm(torque, CarSpec())
    assert origin == "lap"
    assert ref == pytest.approx(np.percentile(np.abs(torque), FFB_REFERENCE_PERCENTILE))


def test_car_reference_wins_over_the_lap_percentile():
    spec = CarSpec(steer_torque_ref_nm=200.0)
    torque = _torque()
    assert steer_torque_reference_nm(torque, spec) == (200.0, "car")
    out = enrich_dataframe(_frame(torque), spec)
    np.testing.assert_allclose(out["ffb_load_ratio"], np.abs(torque) / 200.0)


def test_explicit_reference_wins_over_everything():
    spec = CarSpec(steer_torque_ref_nm=200.0)
    torque = _torque()
    assert steer_torque_reference_nm(torque, spec, 50.0) == (50.0, "argument")
    out = enrich_dataframe(_frame(torque), spec, ffb_max_torque_nm=50.0)
    np.testing.assert_allclose(out["ffb_load_ratio"], np.abs(torque) / 50.0)


@pytest.mark.parametrize("bad", [0.0, -5.0, float("nan")])
def test_unusable_car_reference_is_ignored(bad):
    _ref, origin = steer_torque_reference_nm(_torque(), CarSpec(steer_torque_ref_nm=bad))
    assert origin == "lap"


def test_no_torque_gives_nan_not_infinity():
    out = enrich_dataframe(_frame(np.zeros(100)), CarSpec())
    assert out["ffb_load_ratio"].isna().all()
    assert steer_torque_reference_nm(np.zeros(100))[1] == "none"
    assert steer_torque_reference_nm(np.full(100, np.nan))[1] == "none"


def test_stint_clip_fraction_matches_the_channel():
    torque = _torque()
    with_ref = LapTelemetry.from_dataframe(_frame(torque), car=CarSpec(steer_torque_ref_nm=100.0))
    without_ref = LapTelemetry.from_dataframe(_frame(torque), car=CarSpec())
    per_lap = StintTelemetry.from_laps([with_ref, without_ref]).per_lap

    # With a fixed reference: the share of the lap with ffb_load_ratio >= 1.
    expected = float((with_ref.enriched["ffb_load_ratio"] >= 1.0).mean())
    assert 0.1 < expected < 0.9
    assert per_lap["ffb_clip_fraction"].iloc[0] == pytest.approx(expected)
    assert per_lap["ffb_reference_nm"].iloc[0] == 100.0

    # Normalised by its own peak a lap cannot say anything about clipping.
    assert np.isnan(per_lap["ffb_clip_fraction"].iloc[1])
    assert per_lap["ffb_reference_nm"].iloc[1] == pytest.approx(
        np.percentile(np.abs(torque), FFB_REFERENCE_PERCENTILE)
    )


def test_registry_name_units_and_text_agree():
    info = channel_info("ffb_load_ratio")
    assert info.label == "FFB load"
    assert info.units == "ratio"
    assert "reference" in info.description
    assert "front wheels" in channel_info("steer_torque_nm").description
    assert "felt at the wheel" not in channel_info("steer_torque_nm").interpretation
    assert channel_info("ffb_load_pct").group == "Other"  # no longer a channel
    assert "referencia" in info.tooltip_html(language="es")


def test_cars_json_can_set_the_reference(tmp_path, monkeypatch):
    registry = tmp_path / "cars.json"
    registry.write_text(
        json.dumps({"cars": {"XFG": {"mass_kg": 975.0, "steer_torque_ref_nm": 160.0}}}),
        encoding="utf-8",
    )
    monkeypatch.setenv("LFS_TELEMETRY_CARS_JSON", str(registry))
    observables.reload_car_registry()
    try:
        assert car_spec_for("XFG").steer_torque_ref_nm == 160.0
    finally:
        monkeypatch.delenv("LFS_TELEMETRY_CARS_JSON")
        observables.reload_car_registry()


def test_real_lap_ffb_load_is_a_ratio():
    out = enrich_dataframe(read_csv_dataframe(real_lap_csv()))
    ratio = out["ffb_load_ratio"]
    assert ratio.median() < 0.5  # was 1.5: pegged on the clip
    assert (ratio >= 1.0).mean() < 0.01
