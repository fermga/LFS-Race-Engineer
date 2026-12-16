"""The ``dl_*`` channels show the lamps that are lit (ERR-05).

OutGauge ``DashLights`` lists the lamps a dashboard has (constant for a
car) and ``ShowLights`` the ones currently on. Decoding the first made
the handbrake, oil, battery, full-beam and indicator channels read 1 for
whole laps.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from lfs_telemetry.telemetry import LapTelemetry, StintTelemetry, channel_info, enrich_dataframe
from lfs_telemetry.telemetry.observables import CarSpec
from lfs_telemetry.telemetry.protocol.packets import (
    DL_ABS,
    DL_BATTERY,
    DL_FULLBEAM,
    DL_HANDBRAKE,
    DL_OILWARN,
    DL_PITSPEED,
    DL_SHIFT,
    DL_SIGNAL_L,
    DL_SIGNAL_R,
    DL_TC,
)
from lfs_telemetry.telemetry.replay import read_csv_dataframe
from tests.synth import real_lap_csv

ALL_LAMPS = (
    DL_SHIFT
    | DL_FULLBEAM
    | DL_HANDBRAKE
    | DL_PITSPEED
    | DL_TC
    | DL_SIGNAL_L
    | DL_SIGNAL_R
    | DL_OILWARN
    | DL_BATTERY
    | DL_ABS
)
DL_COLUMNS = (
    "dl_shift_light",
    "dl_fullbeam",
    "dl_handbrake",
    "dl_pit_limiter",
    "dl_tc_active",
    "dl_signal_l",
    "dl_signal_r",
    "dl_oil_warn",
    "dl_battery_warn",
    "dl_abs_active",
)


def _frame(show_lights, dash_lights=ALL_LAMPS) -> pd.DataFrame:
    show = np.asarray(show_lights)
    n = show.size
    return pd.DataFrame(
        {
            "time_ms": np.arange(n) * 10,
            "car": "FOX",
            "dash_lights": np.full(n, dash_lights),
            "show_lights": show,
        }
    )


def test_available_lamps_are_not_lit_lamps():
    """Every lamp exists on the dashboard, none of them is on."""
    out = enrich_dataframe(_frame(np.zeros(50, dtype=int)), CarSpec())
    for col in DL_COLUMNS:
        assert not out[col].any(), col


def test_lit_lamps_are_decoded_sample_by_sample():
    show = np.zeros(10, dtype=int)
    show[2:5] = DL_TC
    show[4:7] |= DL_PITSPEED
    out = enrich_dataframe(_frame(show), CarSpec())
    assert out["dl_tc_active"].tolist() == [False, False, True, True, True] + [False] * 5
    assert out["dl_pit_limiter"].tolist() == [False] * 4 + [True, True, True] + [False] * 3
    assert not out["dl_abs_active"].any()
    assert out["dl_tc_active"].dtype == bool


def test_no_lamp_channels_without_show_lights():
    frame = _frame(np.zeros(5, dtype=int))
    out = enrich_dataframe(frame.drop(columns=["show_lights"]), CarSpec())
    assert not [c for c in out.columns if c.startswith("dl_")]
    frame["show_lights"] = np.nan  # column present but empty (e.g. an imported lap)
    out = enrich_dataframe(frame, CarSpec())
    assert not [c for c in out.columns if c.startswith("dl_")]


def test_tc_and_abs_labels_say_lamp():
    tc = channel_info("dl_tc_active")
    assert tc.label == "TC lamp"
    assert "switched off" in tc.description
    assert "switched off" in tc.interpretation
    abs_ = channel_info("dl_abs_active")
    assert abs_.label == "ABS lamp"
    assert "switched off" in abs_.description
    assert "Testigo TC" in tc.tooltip_html(language="es")
    assert "desconectado" in tc.tooltip_html(language="es")


def _lap(show_lights, dash_lights=ALL_LAMPS) -> LapTelemetry:
    return LapTelemetry.from_dataframe(_frame(show_lights, dash_lights), car="FOX")


def test_stint_aid_fractions_follow_the_lamp_semantics():
    n = 1000
    flashing = np.zeros(n, dtype=int)
    flashing[100:200] = DL_TC  # TC intervened for 10 % of the lap
    always_on = np.full(n, DL_TC | DL_ABS)  # both lamps never go out: aids off
    stint = StintTelemetry.from_laps([_lap(flashing), _lap(always_on)])
    per_lap = stint.per_lap

    assert per_lap["tc_active_fraction"].iloc[0] == pytest.approx(0.10)
    assert not per_lap["tc_switched_off"].iloc[0]
    assert per_lap["abs_active_fraction"].iloc[0] == 0.0
    assert not per_lap["abs_switched_off"].iloc[0]

    # A lamp lit for the whole lap is an aid that is switched off, not an
    # aid that worked for 100 % of the lap.
    assert per_lap["tc_active_fraction"].iloc[1] == 0.0
    assert per_lap["tc_switched_off"].iloc[1]
    assert per_lap["abs_active_fraction"].iloc[1] == 0.0
    assert per_lap["abs_switched_off"].iloc[1]

    assert stint.trends["tc_active_fraction_mean"] == pytest.approx(0.05)


def test_stint_aid_fraction_is_nan_on_a_car_without_the_lamp():
    """XFG-like dashboard: no TC and no ABS lamp at all."""
    dash = DL_HANDBRAKE | DL_FULLBEAM | DL_SIGNAL_L | DL_SIGNAL_R | DL_OILWARN | DL_BATTERY
    per_lap = StintTelemetry.from_laps([_lap(np.zeros(100, dtype=int), dash)]).per_lap
    assert np.isnan(per_lap["tc_active_fraction"].iloc[0])
    assert np.isnan(per_lap["abs_active_fraction"].iloc[0])
    assert not per_lap["tc_switched_off"].iloc[0]


def test_real_lap_has_no_lamp_lit():
    """The XFG lap was driven with every lamp off (ShowLights = 0)."""
    raw = read_csv_dataframe(real_lap_csv())
    assert (raw["dash_lights"] != 0).all()  # the lamps exist...
    out = enrich_dataframe(raw)
    for col in DL_COLUMNS:
        assert not out[col].any(), col  # ...but none was on
