"""The channel registry describes every column an enriched frame has (CON-08).

46 columns of an enriched lap used to have no ``ChannelInfo`` (they showed
up in a group called "Other" with their raw name), 12 help texts were
keyed by names that are not channels, and several labels described
something other than the data.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from lfs_telemetry.telemetry import CHANNELS, channel_info, channels_by_group, enrich_dataframe
from lfs_telemetry.telemetry import channel_interpretations as texts
from lfs_telemetry.telemetry import i18n_es as es
from lfs_telemetry.telemetry.observables import car_spec_for
from lfs_telemetry.telemetry.protocol.packets import DL_HANDBRAKE, DL_SHIFT, WHEEL_ORDER
from lfs_telemetry.telemetry.replay import (
    _OUTSIM2_FIELDS,
    SCHEMA_COLUMNS,
    _wheel_columns,
    read_csv_dataframe,
)
from lfs_telemetry.telemetry.track import loader as tg_loader
from tests.synth import real_lap_csv, world_motion
from tests.test_track_geometry_enrich import _write_synthetic_racing_csv

_TEXT_VALUES = {
    "car": "XFG",
    "ctx_track": "XX1",
    "ctx_view_car": "XFG",
    "ctx_lfs_version": "0.8B",
    "ctx_view_last_hlv_name": "wall",
    "ctx_view_tyre_compounds": "4|4|4|4",
}
_WHEEL_VALUES = {
    "susp_deflect_m": 0.05,
    "vertical_load_n": 2500.0,
    "slip_ratio": 0.02,
    "tan_slip_angle": 0.05,
    "x_force_n": 800.0,
    "y_force_n": -300.0,
    "ang_vel_rads": 90.0,
    "lean_rel_road_rad": -0.02,
    "air_temp_c": 60,
    "slip_fraction": 0.4,
    "touching": 1,
    "steer_rad": 0.0,
}


def _raw_frame(wheel_data: str, n: int = 300) -> pd.DataFrame:
    """A frame with every column of the capture schema.

    ``wheel_data`` is ``"full"`` (extended OutSim), ``"empty"`` (the
    extended columns exist but are blank, as in a basic 64-byte OutSim
    capture) or ``"absent"`` (a frame that never had them).
    """
    t = np.arange(n) * 0.01
    # Cruise, then brake into a left-hander: exercises every derived family.
    a_long = np.where(t < 1.0, 0.0, -4.0)
    a_lat = np.where(t < 1.5, 0.0, -6.0)
    cols: dict[str, object] = {
        "time_ms": (t * 1000).astype(int),
        **world_motion(
            n, heading=0.4 + 0.1 * t, v_long=30.0, v_lat=0.3, a_long=a_long, a_lat=a_lat
        ),
        "ang_vel_x": 0.01,
        "ang_vel_y": -0.02,
        "ang_vel_z": 0.2,
        "pitch": 0.01,
        "roll": -0.02,
        "accel_z": 0.1,
        "vel_z": 0.0,
        "pos_x": np.linspace(10.0, 90.0, n),  # along the synthetic racing line
        "pos_y": 0.0,
        "pos_z": 0.5,
        "gear": 4,
        "speed_ms": 30.0,
        "rpm": 6000.0,
        "throttle": np.clip(1.0 - t, 0.0, 1.0),
        "brake": np.clip(t - 1.0, 0.0, 1.0),
        "clutch": 0.0,
        "fuel": 0.5,
        "eng_temp_c": 0.0,
        "oil_temp_c": 0.0,
        "oil_pressure_bar": 0.0,
        "turbo_bar": 0.0,
        "og_flags": 49152,
        "dash_lights": DL_SHIFT | DL_HANDBRAKE,
        "show_lights": 0,
        "og_player_id": 1,
        "current_lap_dist_m": 30.0 * t,
        "indexed_distance_m": 30.0 * t,
        "steer_torque_nm": 40.0 * np.sin(t),
        "engine_ang_vel_rads": 628.0,
        "max_torque_at_vel_nm": 140.0,
        "input_throttle": np.clip(1.0 - t, 0.0, 1.0),
        "input_brake": np.clip(t - 1.0, 0.0, 1.0),
        "input_steer": 0.1 * np.sin(2.0 * t),
        "input_clutch": 0.0,
        "input_handbrake": 0.0,
    }
    for c in WHEEL_ORDER:
        for field, value in _WHEEL_VALUES.items():
            cols[f"wheel_{c}_{field}"] = value
    for name in SCHEMA_COLUMNS:
        if name.startswith("ctx_"):
            cols[name] = _TEXT_VALUES.get(name, 1)
    cols.update({k: v for k, v in _TEXT_VALUES.items() if not k.startswith("ctx_")})
    frame = pd.DataFrame(cols)[list(SCHEMA_COLUMNS)]  # KeyError if the schema grew
    extended = [*_OUTSIM2_FIELDS, *_wheel_columns()]
    if wheel_data == "empty":
        frame[extended] = np.nan
    elif wheel_data == "absent":
        frame = frame.drop(columns=extended)
    return frame


@pytest.fixture
def racing_line(tmp_path, monkeypatch):
    """A racing line for track "XX1", so the track channels are produced too."""
    rl_dir = tmp_path / "racing_lines"
    rl_dir.mkdir()
    _write_synthetic_racing_csv(rl_dir / "XX1_racing.csv")
    monkeypatch.setattr(tg_loader, "candidate_racing_lines_dirs", lambda: [rl_dir])
    tg_loader._CACHE.clear()
    yield
    tg_loader._CACHE.clear()


@pytest.mark.parametrize("wheel_data", ["full", "empty", "absent"])
def test_every_enriched_column_has_a_channel_info(racing_line, wheel_data):
    out = enrich_dataframe(_raw_frame(wheel_data), car_spec_for("XFG"))
    unregistered = [c for c in out.columns if c not in CHANNELS]
    assert not unregistered, f"columns without ChannelInfo: {unregistered}"
    assert not [c for c in out.columns if channel_info(c).group == "Other"]
    # The frame really went through the enrichment, track geometry included.
    for col in ("accel_long_mps2", "beta_deg", "roll_rate_rads", "dl_handbrake", "track_s_m"):
        assert col in out.columns, col
    if wheel_data == "full":
        for col in ("friction_use_FL", "wheel_FR_tyre_lat_force_n", "understeer_index"):
            assert col in out.columns, col
    else:
        assert not out.get("friction_use_FL", pd.Series(dtype=float)).notna().any()


def test_real_lap_has_no_unregistered_column():
    out = enrich_dataframe(read_csv_dataframe(real_lap_csv()))
    assert not [c for c in out.columns if c not in CHANNELS]


def test_every_channel_is_fully_described_in_both_languages():
    groups = {info.group for info in CHANNELS.values()}
    assert "Other" not in groups
    for column, info in CHANNELS.items():
        assert info.label and info.label != column, column
        assert info.description, column
        assert info.interpretation, column
        assert texts._interpretation_for_lang(column, info.group, language="es"), column
        assert _base_label(column) in es._LABEL_ES_FALLBACK, column
        assert info.description in es._DESCRIPTION_ES_FALLBACK, (column, info.description)
        html = info.tooltip_html(language="es")
        assert es._GROUP_ES_FALLBACK[info.group] in html
    assert groups <= set(es._GROUP_ES_FALLBACK)
    assert groups <= set(texts._INTERP_BY_GROUP)
    assert groups <= set(es._INTERP_BY_GROUP_ES)


def _suffixes(table) -> list[str]:
    return [key for key, _text in table]


def test_no_help_text_is_keyed_by_something_that_is_not_a_channel():
    columns = set(CHANNELS)
    groups = {info.group for info in CHANNELS.values()}
    for name, table in (
        ("EN interpretation", texts._INTERP_BY_COLUMN),
        ("ES interpretation", es._INTERP_BY_COLUMN_ES),
        ("EN focus", texts._FOCUS_BY_COLUMN_EN),
        ("ES focus", es._FOCUS_BY_COLUMN_ES),
    ):
        orphans = sorted(set(table) - columns)
        assert not orphans, f"{name} keys that are not channels: {orphans}"
    for name, table in (
        ("EN suffix", texts._INTERP_BY_SUFFIX),
        ("ES suffix", es._INTERP_BY_SUFFIX_ES),
        ("EN focus suffix", texts._FOCUS_BY_SUFFIX_EN),
        ("ES focus suffix", texts._FOCUS_BY_SUFFIX_ES),
    ):
        for suffix in _suffixes(table):
            assert any(c.endswith(suffix) for c in columns), f"{name} {suffix!r} matches nothing"
    for name, table in (
        ("EN pattern", texts._INTERP_BY_PATTERN),
        ("ES pattern", es._INTERP_BY_PATTERN_ES),
        ("EN focus pattern", texts._FOCUS_BY_PATTERN_EN),
        ("ES focus pattern", texts._FOCUS_BY_PATTERN_ES),
    ):
        for prefix in _suffixes(table):
            assert any(c.startswith(prefix) for c in columns), f"{name} {prefix!r} matches nothing"
    for name, table in (
        ("EN group", texts._INTERP_BY_GROUP),
        ("ES group", es._INTERP_BY_GROUP_ES),
        ("EN focus group", texts._FOCUS_BY_GROUP_EN),
        ("ES focus group", texts._FOCUS_BY_GROUP_ES),
    ):
        assert set(table) <= groups, f"{name} keys that are not groups: {set(table) - groups}"
    # Shapes: one text per interpretation, an (engineer, driver) pair per focus.
    for table in (texts._INTERP_BY_COLUMN, es._INTERP_BY_COLUMN_ES):
        assert all(isinstance(v, str) and v for v in table.values())
    for table in (texts._FOCUS_BY_COLUMN_EN, es._FOCUS_BY_COLUMN_ES):
        assert all(isinstance(v, tuple) and len(v) == 2 and all(v) for v in table.values())
    # The Spanish tables are a translation of the English ones, key for key.
    assert set(texts._INTERP_BY_COLUMN) == set(es._INTERP_BY_COLUMN_ES)
    assert _suffixes(texts._INTERP_BY_SUFFIX) == _suffixes(es._INTERP_BY_SUFFIX_ES)
    assert _suffixes(texts._INTERP_BY_PATTERN) == _suffixes(es._INTERP_BY_PATTERN_ES)
    assert set(texts._INTERP_BY_GROUP) == set(es._INTERP_BY_GROUP_ES)
    assert set(texts._FOCUS_BY_COLUMN_EN) == set(es._FOCUS_BY_COLUMN_ES)
    assert not set(es._LABEL_ES_FALLBACK) - _all_base_labels(), "stale Spanish labels"
    assert not set(es._DESCRIPTION_ES_FALLBACK) - {i.description for i in CHANNELS.values()}


def _base_label(column: str) -> str:
    """Label without the corner code of a per-wheel channel ("Lockup FL" -> "Lockup")."""
    label = CHANNELS[column].label
    head, _, corner = label.rpartition(" ")
    per_wheel = corner in WHEEL_ORDER and (column.endswith(corner) or f"_{corner}_" in column)
    return head if per_wheel else label


def _all_base_labels() -> set[str]:
    return {_base_label(column) for column in CHANNELS}


def test_a_suffix_rule_does_not_capture_a_whole_car_channel():
    """``engine_ang_vel_rads`` ends like ``wheel_<c>_ang_vel_rads``."""
    for language in ("en", "es"):
        engine = texts._interpretation_for_lang("engine_ang_vel_rads", "Engine", language=language)
        wheel = texts._interpretation_for_lang("wheel_FL_ang_vel_rads", "Tyre", language=language)
        assert engine and wheel and engine != wheel
    assert "rpm" in channel_info("engine_ang_vel_rads").interpretation


def test_labels_and_units_say_what_the_data_is():
    wind = channel_info("ctx_wind")
    assert wind.units == "enum" and "m/s" not in wind.units
    assert "0 = off" in wind.description
    # AngVel is a world-frame vector: X is neither the roll nor the pitch axis.
    assert channel_info("ang_vel_x").label == "Ang. vel. X (world)"
    assert channel_info("ang_vel_y").label == "Ang. vel. Y (world)"
    assert channel_info("roll_rate_rads").label == "Roll rate"
    assert channel_info("pitch_rate_rads").label == "Pitch rate"
    steer = channel_info("input_steer")
    assert "road-wheel" in steer.description and "not the steering-wheel" in steer.description
    assert "Steering wheel angle" not in steer.interpretation
    for dead in ("eng_temp_c", "oil_temp_c", "oil_pressure_bar"):
        info = channel_info(dead)
        assert info.group == "Engine"
        assert "Always 0" in info.description
        assert "always sends 0" in info.interpretation
    for text in (
        channel_info("accel_y").interpretation,
        channel_info("accel_lat_mps2").interpretation,
        es._INTERP_BY_COLUMN_ES["accel_y"],
        es._INTERP_BY_COLUMN_ES["accel_lat_mps2"],
    ):
        assert "+left" not in text and "+izquierda" not in text
    assert "right" in channel_info("accel_lat_mps2").interpretation
    assert "derecha" in es._INTERP_BY_COLUMN_ES["accel_lat_mps2"]
    # A refuel makes the level go up, in both languages.
    assert "rise" in channel_info("fuel").interpretation
    assert "drop" not in channel_info("fuel").interpretation
    assert "subida" in es._INTERP_BY_COLUMN_ES["fuel"]
    # The track ruler does wrap every lap.
    assert "wraps" in channel_info("indexed_distance_m").interpretation
    assert "does not reset" not in channel_info("indexed_distance_m").interpretation
    assert channel_info("indexed_distance_m").group == "Lap"


def test_unknown_columns_still_get_pattern_help():
    info = channel_info("wheel_XX_slip_ratio")  # not registered, but follows a pattern
    assert info.group == "Other" and info.label == "wheel_XX_slip_ratio"
    assert "slip ratio" in info.interpretation.lower()
    assert channel_info("totally_made_up_column").interpretation == ""


def test_the_groups_come_in_one_order_with_the_unknown_ones_last():
    """The panel of channels and the guide had an order each, and they had come apart."""
    from lfs_telemetry.telemetry.channels import GROUP_ORDER

    assert list(channels_by_group()) == list(GROUP_ORDER)
    of_a_file = channels_by_group(["zz_mine", "speed_ms", "track_s_m", "throttle", "rpm"])
    assert list(of_a_file) == ["Driver", "Vehicle", "Engine", "Track", "Other"]


def test_browser_listing_leaves_text_columns_out():
    text_columns = {c for c, info in CHANNELS.items() if not info.plottable}
    assert {"car", "ctx_track", "gear_label", "segment_kind"} <= text_columns
    listed = {info.column for items in channels_by_group().values() for info in items}
    assert not listed & text_columns
    assert listed == set(CHANNELS) - text_columns
    # ...but an explicit request returns whatever was asked for.
    asked = channels_by_group(["car", "speed_ms"])
    assert {i.column for items in asked.values() for i in items} == {"car", "speed_ms"}
    # Text columns of a frame really are text, numeric channels numeric.
    out = enrich_dataframe(_raw_frame("full"), car_spec_for("XFG"))
    for column in out.columns:
        numeric = pd.api.types.is_numeric_dtype(out[column]) or pd.api.types.is_bool_dtype(
            out[column]
        )
        assert numeric == channel_info(column).plottable, column


def test_per_wheel_labels_use_the_translator_for_the_base_label():
    translate = {"Lockup": "Bloqueo (UI)"}.get
    html = channel_info("wheel_FL_lockup").tooltip_html(
        translate=lambda s: translate(s, s), language="es"
    )
    assert "Bloqueo (UI) FL" in html
    # Without a translator the built-in Spanish table is used.
    assert "Bloqueo FL" in channel_info("wheel_FL_lockup").tooltip_html(language="es")
