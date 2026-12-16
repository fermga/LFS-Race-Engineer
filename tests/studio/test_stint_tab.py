"""The Stint tab shows what the stint table says (ERR-21).

The header used to show the mean fuel use multiplied by 100 a second time
(2.5 %/lap read "250.00 %/lap"), a one-lap selection printed "+nan s/lap",
and the damper-work chart was always empty: it looked for a derived
channel in the raw table and matched the laps by an index nobody set.
"""

from __future__ import annotations

import sys

import numpy as np
import pytest

pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.i18n import tr
from lfs_telemetry.studio.signals import SignalBus
from lfs_telemetry.studio.theme import trace_color
from lfs_telemetry.studio.widgets.stint_tab import (
    StintTab,
    damper_rms_mm_s,
    lap_numbers,
    stint_summary_html,
)
from lfs_telemetry.telemetry import StintTelemetry
from tests.studio._tab_fixtures import WHEELS, analysis_lap, bars_of, lines_of
from tests.studio._workbook_fixtures import FakeLoader, deliver_laps, dispose


@pytest.fixture(scope="module")
def qapp():
    return create_app([sys.argv[0]])


@pytest.fixture
def studio(qapp):
    """A Stint tab whose laps the test delivers by hand: ``(tab, bus, loader)``."""
    bus = SignalBus()
    loader = FakeLoader()
    tab = StintTab(loader, bus)
    yield tab, bus, loader
    dispose(tab)


@pytest.fixture(scope="module")
def three_laps():
    """60.0 s, 60.5 s and 59.5 s; 2.5 % of the tank each; rising damper work."""
    return [
        analysis_lap("a.csv", sector_times_s=(20.0, 20.0, 20.0), fuel_start=0.500),
        analysis_lap(
            "b.csv", sector_times_s=(19.0, 21.0, 20.5), fuel_start=0.475, damper_amp_m=0.006
        ),
        analysis_lap(
            "c.csv", sector_times_s=(20.0, 19.5, 20.0), fuel_start=0.450, damper_amp_m=0.008
        ),
    ]


# ---------------------------------------------------------------------------
# Header
# ---------------------------------------------------------------------------


def test_the_header_gives_the_fuel_use_in_percent_once(studio, three_laps):
    tab, bus, loader = studio

    deliver_laps(bus, loader, three_laps)

    text = tab._summary.text()
    assert tr("avg {mean:.2f} %/lap").format(mean=2.5) in text
    assert "250.00" not in text, "the mean is already a percentage"
    assert tr("fuel total <b>{total:.2f}</b> %").format(total=7.5) in text
    # 42.5 % left after the last lap, at 2.5 % a lap.
    assert tr("≈{laps:.1f} laps left").format(laps=17.0) in text


def test_the_header_gives_pace_and_theoretical_best(studio, three_laps):
    tab, bus, loader = studio

    deliver_laps(bus, loader, three_laps)

    text = tab._summary.text()
    assert tr("<b>{n}</b> lap(s) — {car} @ {track}").format(n=3, car="XFG", track="XX1") in text
    assert tr("best <b>{time}</b>").format(time="59.500") in text
    assert tr("mean {time}").format(time="1:00.000") in text
    # Best sectors 19.0 + 19.5 + 20.0, one second under the best lap.
    assert tr("theoretical {time}").format(time="58.500") in text
    assert tr(" (gap {gap})").format(gap="+1.000") in text
    assert tr("drop-off {slope} s/lap").format(slope="-0.250") in text


def test_one_lap_has_no_slope_to_show(studio, three_laps):
    tab, bus, loader = studio

    deliver_laps(bus, loader, three_laps[:1])

    text = tab._summary.text()
    assert "nan" not in text.lower()
    assert tr("drop-off {slope} s/lap").split("{")[0] not in text
    assert tr("best <b>{time}</b>").format(time="1:00.000") in text


def test_the_header_counts_the_laps_it_shows(studio, three_laps):
    tab, bus, loader = studio
    from_grid = analysis_lap("grid.csv", sector_times_s=(25.0, 20.0, 20.0), standing_start=True)
    assert from_grid.is_race_start, "precondition: a lap that starts at rest is a race start"
    laps = [from_grid, *three_laps[:2]]

    deliver_laps(bus, loader, laps)

    text = tab._summary.text()
    # Three bars are drawn, so three laps are announced; the one left out
    # of the averages is named as such.
    assert tr("<b>{n}</b> lap(s) — {car} @ {track}").format(n=3, car="XFG", track="XX1") in text
    assert tr("{n} from a standing start (not in the averages)").format(n=1) in text
    assert tr("best <b>{time}</b>").format(time="1:00.000") in text  # not the 65 s lap
    assert len(bars_of(tab._p_times)[0].opts["x"]) == 3


def test_a_theoretical_best_slower_than_the_best_lap_shows_no_gap(three_laps, monkeypatch):
    # What a stint with a lap that has no sector times used to produce.
    stint = StintTelemetry.from_laps(three_laps)
    monkeypatch.setattr(
        StintTelemetry,
        "theoretical_best_lap",
        lambda self: {"theoretical_best_s": 59.5, "actual_best_s": 0.0, "gap_s": -59.5},
    )

    text = stint_summary_html(stint, [1, 2, 3])

    assert tr("theoretical {time}").format(time="59.500") in text
    assert tr(" (gap {gap})").split("{")[0] not in text
    assert "-59.5" not in text


def test_pit_laps_are_listed_with_their_number(studio, three_laps):
    tab, bus, loader = studio
    stop = analysis_lap("stop.csv", fuel_start=0.40, pit_stop=True)

    deliver_laps(bus, loader, [three_laps[0], stop])

    text = tab._summary.text()
    assert tr("🔧 pit ×<b>{n}</b> ({laps})").format(n=1, laps="L2") in text


def test_text_from_the_capture_is_escaped(three_laps):
    stint = StintTelemetry.from_laps(three_laps[:1])
    stint.trends["car"] = "<i>X&Y"

    text = stint_summary_html(stint, [1])

    assert "&lt;i&gt;X&amp;Y" in text
    assert "<i>X" not in text


# ---------------------------------------------------------------------------
# Charts
# ---------------------------------------------------------------------------


def test_the_damper_chart_shows_the_rms_speed_of_every_lap(studio, three_laps):
    tab, bus, loader = studio

    deliver_laps(bus, loader, three_laps)

    lines = lines_of(tab._p_damper)
    assert sorted(lines) == sorted(WHEELS), "one line per wheel, none missing"
    for corner in WHEELS:
        x, y = lines[corner]
        np.testing.assert_array_equal(x, [1.0, 2.0, 3.0])
        expected = []
        for lap in three_laps:
            speed = lap.enriched[f"wheel_{corner}_susp_speed_mps"].to_numpy(dtype=float)
            expected.append(float(np.sqrt(np.nanmean(speed**2))) * 1000.0)
        np.testing.assert_allclose(y, expected, rtol=1e-9)
        assert y[0] < y[1] < y[2], "the dampers work harder lap after lap in this stint"
    # A 4 mm sine at 2 Hz on the front left: 0.004 * 2*pi*2 / sqrt(2) m/s.
    assert lines["FL"][1][0] == pytest.approx(35.5, abs=0.2)


def test_the_damper_speed_is_read_from_the_derived_table(three_laps):
    lap = three_laps[0]
    assert "wheel_FL_susp_speed_mps" not in lap.raw.columns
    assert "wheel_FL_susp_speed_mps" in lap.enriched.columns

    rms = damper_rms_mm_s(lap)

    assert sorted(rms) == sorted(WHEELS)
    assert rms["RR"] == pytest.approx(2.0 * rms["FL"], rel=1e-6)


def test_lap_time_bars_have_the_colours_of_the_telemetry_tab(studio, three_laps):
    tab, bus, loader = studio

    deliver_laps(bus, loader, three_laps)

    (bars,) = bars_of(tab._p_times)
    np.testing.assert_array_equal(bars.opts["x"], [1.0, 2.0, 3.0])
    np.testing.assert_allclose(bars.opts["height"], [60.0, 60.5, 59.5])
    colours = [brush.color().name() for brush in bars.opts["brushes"]]
    assert colours == [trace_color(i) for i in range(3)]
    assert tab._mean_line is not None and tab._mean_line.value() == pytest.approx(60.0)


def test_the_fuel_chart_is_in_percent_of_the_tank(studio, three_laps):
    tab, bus, loader = studio

    deliver_laps(bus, loader, three_laps)

    (used,) = bars_of(tab._p_fuel)
    np.testing.assert_allclose(used.opts["height"], [2.5, 2.5, 2.5])
    _x, left = lines_of(tab._p_fuel)[tr("remaining @ end")]
    np.testing.assert_allclose(left, [47.5, 45.0, 42.5])


def test_every_per_wheel_chart_has_its_four_lines(studio, three_laps):
    tab, bus, loader = studio

    deliver_laps(bus, loader, three_laps)

    for plot in (tab._p_tyre, tab._p_susp, tab._p_friction, tab._p_grip, tab._p_damper):
        assert sorted(lines_of(plot)) == sorted(WHEELS)
    np.testing.assert_allclose(lines_of(tab._p_tyre)["FL"][1], [70.0, 70.0, 70.0])
    # Newtons in the table, kN on the chart.
    np.testing.assert_allclose(lines_of(tab._p_susp)["FL"][1], [3.0, 3.0, 3.0], rtol=1e-6)


def test_the_lap_axis_is_ticked_at_the_laps(studio, three_laps):
    tab, bus, loader = studio

    deliver_laps(bus, loader, three_laps)

    for plot in tab._all_plots():
        axis = plot.getAxis("bottom")
        assert axis._tickLevels == [[(1.0, "1"), (2.0, "2"), (3.0, "3")]], "no lap 1.5"
        assert axis.autoSIPrefix is False, 'no "Lap # (x0.001)"'

    # With many laps pyqtgraph spaces the ticks itself.
    tab._set_lap_ticks(list(range(1, 60)))
    assert tab._p_times.getAxis("bottom")._tickLevels is None


def test_a_new_selection_does_not_keep_the_previous_charts(studio, three_laps):
    tab, bus, loader = studio
    deliver_laps(bus, loader, three_laps)
    assert bars_of(tab._p_times)

    other = analysis_lap("other.csv")
    bus.laps_selected.emit([other.source_path])  # requested, not loaded yet

    assert tab._summary.text() == tr("Loading {n} lap(s)…").format(n=1)
    assert bars_of(tab._p_times) == []
    assert lines_of(tab._p_damper) == {}
    assert tab._p_times.getAxis("bottom")._tickLevels is None

    bus.laps_selected.emit([])
    assert tab._summary.text() == tr("No laps selected.")


# ---------------------------------------------------------------------------
# Lap numbers
# ---------------------------------------------------------------------------


def test_laps_are_numbered_by_position_when_they_carry_no_number():
    plain = [analysis_lap(f"{name}.csv") for name in "xyz"]
    for lap in plain:
        lap.summary.pop("lap_index", None)  # today's laps have none; be explicit

    assert lap_numbers(plain) == [1, 2, 3]
    assert lap_numbers([]) == []


def test_laps_keep_their_own_number_when_every_lap_has_a_different_one():
    laps = [analysis_lap(f"{name}.csv") for name in "xyz"]
    for lap, number in zip(laps, (3, 4, 7), strict=True):
        lap.summary["lap_index"] = number

    assert lap_numbers(laps) == [3, 4, 7]

    # Two laps called "lap 3" (two sessions): positions tell them apart.
    laps[1].summary["lap_index"] = 3
    assert lap_numbers(laps) == [1, 2, 3]
    # A lap without a number among numbered ones: positions again.
    laps[1].summary["lap_index"] = None
    assert lap_numbers(laps) == [1, 2, 3]


def test_the_charts_use_the_lap_numbers(studio):
    tab, bus, loader = studio
    laps = [analysis_lap("x.csv"), analysis_lap("y.csv", pit_stop=True)]
    for lap, number in zip(laps, (3, 7), strict=True):
        lap.summary["lap_index"] = number

    deliver_laps(bus, loader, laps)

    (bars,) = bars_of(tab._p_times)
    np.testing.assert_array_equal(bars.opts["x"], [3.0, 7.0])
    np.testing.assert_array_equal(lines_of(tab._p_damper)["FL"][0], [3.0, 7.0])
    assert tr("🔧 pit ×<b>{n}</b> ({laps})").format(n=1, laps="L7") in tab._summary.text()
    # Colours still follow the position in the selection.
    assert [b.color().name() for b in bars.opts["brushes"]] == [trace_color(0), trace_color(1)]
