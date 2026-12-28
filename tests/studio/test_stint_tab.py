"""The Stint tab: tiles with the figures of the stint and a column of per-lap charts.

The tab used to open with five lines of numbers in a paragraph and draw
the lap times as bars from zero (three laps of 109, 117 and 110 s looked
the same), the fuel used per lap (1 %) on the axis of the fuel left
(50 %), a legend over the first points of every chart and "Lap no."
under each of them.

Also kept from before (ERR-21): the mean fuel use is a percentage once
(2.5 %/lap, not "250.00"), a one-lap selection shows no "+nan s/lap",
and the damper-work chart reads the derived channel.
"""

from __future__ import annotations

import sys
from dataclasses import replace

import numpy as np
import pytest

pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

import pyqtgraph as pg
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor

from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.i18n import tr
from lfs_telemetry.studio.signals import SignalBus
from lfs_telemetry.studio.theme import (
    WHEEL_COLORS,
    current_skin,
    trace_color,
)
from lfs_telemetry.studio.widgets import sectors_tab
from lfs_telemetry.studio.widgets._format import EMDASH
from lfs_telemetry.studio.widgets.sectors_tab import sector_table
from lfs_telemetry.studio.widgets.stint_tab import (
    StintTab,
    _comparable_times,
    damper_rms_mps,
    lap_time_ticks,
    stint_notes_html,
    stint_tiles,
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


@pytest.fixture(scope="module")
def from_grid():
    lap = analysis_lap("0_grid.csv", sector_times_s=(25.0, 20.0, 20.0), standing_start=True)
    assert lap.is_race_start, "precondition: a lap that starts at rest is a race start"
    return lap


def _tile(tab: StintTab, key: str) -> tuple[str, str]:
    tile = tab._tiles.tile(key)
    return tile.value_text(), tile.note_text()


def _points(plot) -> pg.ScatterPlotItem:
    """The points of a chart that draws its laps one by one."""
    (points,) = [item for item in plot.items if isinstance(item, pg.ScatterPlotItem)]
    return points


def _texts(plot) -> list[str]:
    return [item.toPlainText() for item in plot.items if isinstance(item, pg.TextItem)]


def _y_range(plot) -> tuple[float, float]:
    low, high = plot.getViewBox().viewRange()[1]
    return float(low), float(high)


def _shown(tab: StintTab) -> list:
    return [chart for chart in tab._all_charts() if not chart.isHidden()]


# ---------------------------------------------------------------------------
# Tiles
# ---------------------------------------------------------------------------


def test_the_tiles_give_pace_and_theoretical_best(studio, three_laps):
    tab, bus, loader = studio

    deliver_laps(bus, loader, three_laps)

    assert _tile(tab, "laps") == ("3", "XFG · XX1")
    assert _tile(tab, "best") == ("59.500", "L3")
    assert _tile(tab, "mean") == ("1:00.000", tr("over {n} lap(s)").format(n=3))
    # 60.0, 60.5 and 59.5: a standard deviation of 0.408 s.
    assert _tile(tab, "consistency") == ("±0.408 s", tr("standard deviation"))
    # Best sectors 19.0 + 19.5 + 20.0, one second under the best lap.
    assert _tile(tab, "theoretical") == ("58.500", tr("Gap by sectors {gap} s").format(gap="1.000"))
    assert _tile(tab, "pace") == ("\u22120.250 s", tr("Change per lap"))
    # 60 m/s in the quickest sector of the three laps.
    value, note = _tile(tab, "top_speed")
    assert value.endswith(" km/h") and float(value.split()[0]) == pytest.approx(189.5, abs=0.1)
    assert note == "L2"
    for key in ("peak_lat", "peak_long"):
        value, note = _tile(tab, key)
        assert value.endswith(" g") and float(value.split()[0]) > 0.0 and note.startswith("L")


def test_the_fuel_tiles_give_the_use_in_percent_once(studio, three_laps):
    tab, bus, loader = studio

    deliver_laps(bus, loader, three_laps)

    assert _tile(tab, "fuel_lap") == (
        "2.50 %",
        tr("{total:.2f} % used in all").format(total=7.5),
    )
    assert "250" not in _tile(tab, "fuel_lap")[0], "the mean is already a percentage"
    # 42.5 % left after the last lap, at 2.5 % a lap.
    assert _tile(tab, "fuel_left") == (
        tr("{laps:.1f} laps").format(laps=17.0),
        tr("{pct:.1f} % in the tank").format(pct=42.5),
    )
    assert current_skin().ink in tab._tiles.tile("fuel_left")._value.styleSheet(), (
        "plenty: no level"
    )


def test_the_fuel_left_and_the_tank_beside_it_are_of_the_same_lap(studio, three_laps):
    """With a stop at the end, the laps were of one lap and the level of another."""
    tab, bus, loader = studio

    deliver_laps(
        bus, loader, [*three_laps, analysis_lap("stop.csv", fuel_start=0.40, pit_stop=True)]
    )

    assert _tile(tab, "fuel_left") == (
        tr("{laps:.1f} laps").format(laps=17.0),
        tr("{pct:.1f} % in the tank").format(pct=42.5),
    )


@pytest.mark.parametrize(
    ("fuel_start", "level"),
    [(0.065, "warn"), (0.040, "bad")],  # 1.6 laps left, 0.6 laps left
)
def test_the_fuel_left_takes_the_warnings_of_the_overlay(studio, fuel_start, level):
    tab, bus, loader = studio

    deliver_laps(bus, loader, [analysis_lap("low.csv", fuel_start=fuel_start)])

    assert getattr(current_skin(), level) in tab._tiles.tile("fuel_left")._value.styleSheet()
    # No other tile has a threshold behind it.
    for key in ("best", "mean", "pace", "top_speed", "fuel_lap"):
        assert current_skin().ink in tab._tiles.tile(key)._value.styleSheet(), key


def test_one_lap_has_no_trend_and_no_spread_to_show(studio, three_laps):
    tab, bus, loader = studio

    deliver_laps(bus, loader, three_laps[:1])

    assert _tile(tab, "pace") == (EMDASH, ""), 'never "+nan s/lap"'
    assert _tile(tab, "consistency") == (EMDASH, ""), "one lap is not perfectly consistent"
    assert _tile(tab, "best") == ("1:00.000", "L1")
    assert _tile(tab, "laps")[0] == "1"
    assert not any("nan" in "".join(_tile(tab, key)).lower() for key in stint_tiles_keys(tab))
    assert tab._summary.isHidden(), "nothing to add: no empty line under the tiles"


def stint_tiles_keys(tab: StintTab) -> list[str]:
    return list(tab._tiles._tiles)


def test_the_laps_left_out_of_the_averages_are_named(studio, three_laps, from_grid):
    tab, bus, loader = studio
    laps = [from_grid, *three_laps[:2]]

    deliver_laps(bus, loader, laps)

    # Three points are drawn, so three laps are announced; the one left out
    # of the averages is named as such.
    assert _tile(tab, "laps")[0] == "3"
    assert tab._summary.text() == tr("Not in the averages (standing start): {laps}").format(
        laps="L1"
    )
    assert not tab._summary.isHidden()
    assert _tile(tab, "best") == ("1:00.000", "L2")  # not the 65 s lap
    assert _tile(tab, "mean")[1] == tr("over {n} lap(s)").format(n=2)
    assert len(_points(tab._p_times).getData()[0]) == 3


def test_a_theoretical_best_slower_than_the_best_lap_shows_no_gap(three_laps, monkeypatch):
    # What a stint with a lap that has no sector times used to produce.
    stint = StintTelemetry.from_laps(three_laps)
    monkeypatch.setattr(
        StintTelemetry,
        "theoretical_best_lap",
        lambda self, **_cut: {"theoretical_best_s": 59.5, "actual_best_s": 0.0, "gap_s": -59.5},
    )

    value, note, level = stint_tiles(stint, [1, 2, 3])["theoretical"]

    assert (value, note, level) == ("59.500", "", None)


def test_the_theoretical_best_is_the_one_of_the_sectors_tab(studio):
    tab, bus, loader = studio
    # Sectors of 500, 1000 and 1500 m. Cut in three equal parts instead,
    # these laps have other "sectors" and their best add up to 59.5 s.
    lengths = (500.0, 1000.0, 1500.0)
    grid = analysis_lap(
        "0_grid.csv",
        sector_times_s=(15.0, 17.0, 29.0),
        sector_lengths_m=lengths,
        standing_start=True,
    )
    laps = [
        grid,
        analysis_lap("a.csv", sector_times_s=(10.0, 20.0, 30.0), sector_lengths_m=lengths),
        analysis_lap("b.csv", sector_times_s=(11.0, 18.0, 31.5), sector_lengths_m=lengths),
    ]

    deliver_laps(bus, loader, laps)

    # 10 + 18 + 30: the track's own sectors, and not the two quick ones
    # of the lap started from the grid.
    table = sector_table(laps)
    assert table is not None and table.from_insim
    assert table.theoretical_best_s == pytest.approx(58.0)
    assert _tile(tab, "theoretical") == ("58.000", tr("Gap by sectors {gap} s").format(gap="2.000"))


def test_laps_left_out_for_another_reason_are_not_called_standing_starts(three_laps):
    # A stint that averages fewer laps than it has flying ones (it leaves
    # out a pit stop, or a lap that is not whole).
    stint = StintTelemetry.from_laps(three_laps)
    stint.__dict__["stint_lap_indices"] = [1, 2]

    text = stint_notes_html(stint, [1, 2, 3])

    assert text == tr(
        "Not in the averages (standing start, pit stop or incomplete lap): {laps}"
    ).format(laps="L3")


def test_pit_laps_are_listed_with_their_number_and_marked(studio, three_laps):
    tab, bus, loader = studio
    stop = analysis_lap("stop.csv", fuel_start=0.40, pit_stop=True)

    deliver_laps(bus, loader, [three_laps[0], stop])

    text = tab._summary.text()
    assert tr("Pit stop in: {laps}").format(laps="L2") in text
    assert (
        tr("Not in the averages (standing start, pit stop or incomplete lap): {laps}").format(
            laps="L2"
        )
        in text
    )
    # On the chart, the word stands beside the time of that lap.
    assert [text for text in _texts(tab._p_times) if tr("PIT") in text] == ["1:00.000 " + tr("PIT")]


def test_text_from_the_capture_is_not_read_as_markup(studio, three_laps):
    tab, _bus, _loader = studio
    stint = StintTelemetry.from_laps(three_laps[:1])
    stint.trends["car"] = "<i>X&Y"

    _value, note, _level = stint_tiles(stint, [1])["laps"]

    # A tile shows its texts as they are: nothing in them is markup.
    assert note == "<i>X&Y · XX1"
    assert tab._tiles.tile("laps")._note.textFormat() == Qt.TextFormat.PlainText
    assert tab._tiles.tile("laps")._value.textFormat() == Qt.TextFormat.PlainText


# ---------------------------------------------------------------------------
# Lap times
# ---------------------------------------------------------------------------


def test_lap_times_are_points_on_an_axis_fitted_to_them(studio, three_laps):
    tab, bus, loader = studio

    deliver_laps(bus, loader, three_laps)

    assert bars_of(tab._p_times) == [], "no bars from zero"
    x, y = _points(tab._p_times).getData()
    np.testing.assert_array_equal(x, [1.0, 2.0, 3.0])
    np.testing.assert_allclose(y, [60.0, 60.5, 59.5])
    low, high = _y_range(tab._p_times)
    assert low > 50.0, "a time axis never starts at zero"
    assert low <= 59.5 and high >= 60.5 and high - low >= 2.0
    # Joined by a line, in lap order.
    (line,) = [item for item in tab._p_times.items if isinstance(item, pg.PlotDataItem)]
    np.testing.assert_allclose(line.getData()[1], [60.0, 60.5, 59.5])
    # Each point with its time.
    assert sorted(_texts(tab._p_times)) == ["1:00.000", "1:00.500", "59.500"]


def test_lap_time_points_have_the_colours_of_the_telemetry_tab(studio, three_laps):
    tab, bus, loader = studio

    deliver_laps(bus, loader, three_laps)

    brushes = [brush.color().name() for brush in _points(tab._p_times).data["brush"]]
    assert brushes == [trace_color(i) for i in range(3)]


def test_the_dashed_line_is_the_best_lap_of_the_tiles(studio, three_laps, monkeypatch):
    tab, bus, loader = studio
    deliver_laps(bus, loader, three_laps)
    assert tab._best_line is not None and tab._best_line.value() == pytest.approx(59.5)
    assert tab._best_line.pen.style() == Qt.PenStyle.DashLine

    # A stint whose best is not the lowest point: it averages only the
    # laps of the stint proper.
    computed = StintTelemetry.trends

    def trends(stint):
        return {**computed.func(stint), "lap_time_best_s": 60.0}

    monkeypatch.setattr(StintTelemetry, "trends", property(trends))

    deliver_laps(bus, loader, three_laps)

    assert _tile(tab, "best")[0] == "1:00.000"
    assert tab._best_line is not None and tab._best_line.value() == pytest.approx(60.0)


def test_a_lap_from_the_grid_is_hollow_and_does_not_stretch_the_axis(studio, three_laps, from_grid):
    tab, bus, loader = studio

    deliver_laps(bus, loader, [from_grid, *three_laps[:2]])

    low, high = _y_range(tab._p_times)
    assert high < 63.0, "the 65 s of the launch do not flatten 60.0 against 60.5"
    points = _points(tab._p_times)
    x, y = points.getData()
    np.testing.assert_array_equal(x, [1.0, 2.0, 3.0])
    np.testing.assert_allclose(y[1:], [60.0, 60.5])
    # It is on the chart all the same: an arrow at the edge it left by, with its time.
    assert low < y[0] < high
    assert list(points.data["symbol"]) == ["t1", "o", "o"]
    assert "1:05.000" in _texts(tab._p_times)
    # Hollow: filled with the colour of the panel, outlined with its own.
    brushes = [brush.color().name() for brush in points.data["brush"]]
    assert brushes == [
        QColor(
            current_skin().panel if current_skin().key == "classic" else current_skin().paper
        ).name(),
        trace_color(1),
        trace_color(2),
    ]
    assert points.data["pen"][0].color().name() == trace_color(0)
    # The line joins the laps of the stint proper only.
    (line,) = [item for item in tab._p_times.items if isinstance(item, pg.PlotDataItem)]
    np.testing.assert_array_equal(line.getData()[0], [2.0, 3.0])


def test_a_stint_of_laps_that_are_all_left_out_still_has_its_chart(studio, from_grid):
    tab, bus, loader = studio

    deliver_laps(bus, loader, [from_grid])

    _x, y = _points(tab._p_times).getData()
    np.testing.assert_allclose(y, [65.0])
    low, high = _y_range(tab._p_times)
    assert low < 65.0 < high
    assert tab._best_line is None, "no lap is averaged: there is no best"
    assert _tile(tab, "mean") == (EMDASH, "") and _tile(tab, "best") == (EMDASH, "")


def test_close_laps_have_room_on_the_axis_and_keep_their_times(studio):
    tab, bus, loader = studio
    deliver_laps(
        bus,
        loader,
        [
            analysis_lap("a.csv"),
            analysis_lap("b.csv", sector_times_s=(20.01, 20.02, 20.03)),
        ],
    )
    low, high = _y_range(tab._p_times)
    assert low < 60 < 60.06 < high and high - low == pytest.approx(0.5)
    np.testing.assert_allclose(_points(tab._p_times).getData()[1], [60, 60.06])


def test_the_lap_time_axis_reads_as_lap_times():
    assert lap_time_ticks(108.5, 110.75) == [
        (108.5, "1:48.5"),
        (109.0, "1:49.0"),
        (109.5, "1:49.5"),
        (110.0, "1:50.0"),
        (110.5, "1:50.5"),
    ]
    assert [text for _value, text in lap_time_ticks(59.0, 61.0)] == [
        "59.0",
        "59.5",
        "1:00.0",
        "1:00.5",
        "1:01.0",
    ]
    assert [text for _v, text in lap_time_ticks(84.0, 96.0)] == ["1:25", "1:30", "1:35"]


# ---------------------------------------------------------------------------
# Fuel: two things, two scales
# ---------------------------------------------------------------------------


def test_fuel_left_and_fuel_used_have_a_chart_each(studio, three_laps):
    tab, bus, loader = studio

    deliver_laps(bus, loader, three_laps)

    _x, left = lines_of(tab._p_fuel)[tr("remaining @ end")]
    np.testing.assert_allclose(left, [47.5, 45.0, 42.5])
    assert bars_of(tab._p_fuel) == []
    assert _y_range(tab._p_fuel)[0] == pytest.approx(0.0), "read against an empty tank"
    assert _y_range(tab._p_fuel)[1] >= 47.5

    (used,) = bars_of(tab._p_fuel_used)
    np.testing.assert_allclose(used.opts["height"], [2.5, 2.5, 2.5])
    low, high = _y_range(tab._p_fuel_used)
    # On the axis of what is left, 2.5 % a lap was a line at zero.
    assert low == pytest.approx(0.0) and 2.5 < high <= 4.0
    assert "(%)" in tab._c_fuel._title.text() and "(%)" in tab._c_fuel_used._title.text()


# ---------------------------------------------------------------------------
# Per-wheel charts
# ---------------------------------------------------------------------------


def test_the_damper_chart_shows_the_rms_speed_of_every_lap(studio, three_laps):
    tab, bus, loader = studio

    deliver_laps(bus, loader, three_laps)

    lines = lines_of(tab._c_damper.plot)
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
    # A 4 mm sine at 2 Hz on the front left: 0.004 * 2*pi*2 / sqrt(2) m/s, in mm/s.
    assert lines["FL"][1][0] == pytest.approx(35.5, abs=0.2)
    assert "(mm/s)" in tab._c_damper._title.text()
    assert _y_range(tab._c_damper.plot)[0] == pytest.approx(0.0)


def test_the_damper_speed_is_read_from_the_derived_table(three_laps):
    lap = three_laps[0]
    assert "wheel_FL_susp_speed_mps" not in lap.raw.columns
    assert "wheel_FL_susp_speed_mps" in lap.enriched.columns

    rms = damper_rms_mps(lap)

    assert sorted(rms) == sorted(WHEELS)
    assert rms["RR"] == pytest.approx(2.0 * rms["FL"], rel=1e-6)
    assert rms["FL"] == pytest.approx(0.0355, abs=0.0002), "metres per second, as stored"


def test_every_per_wheel_chart_has_its_four_lines_in_the_units_a_driver_reads(studio, three_laps):
    tab, bus, loader = studio

    deliver_laps(bus, loader, three_laps)

    for plot in (
        tab._c_tyre.plot,
        tab._c_susp.plot,
        tab._c_friction.plot,
        tab._c_grip.plot,
        tab._c_damper.plot,
    ):
        assert sorted(lines_of(plot)) == sorted(WHEELS)
    np.testing.assert_allclose(lines_of(tab._c_tyre.plot)["FL"][1], [70.0, 70.0, 70.0])
    # Newtons in the table, kN on the chart.
    np.testing.assert_allclose(lines_of(tab._c_susp.plot)["FL"][1], [3.0, 3.0, 3.0], rtol=1e-6)
    assert "(kN)" in tab._c_susp._title.text() and "(°C)" in tab._c_tyre._title.text()
    assert _y_range(tab._c_susp.plot)[0] == pytest.approx(0.0)
    assert _y_range(tab._c_grip.plot) == pytest.approx((0.0, 100.0))
    low, high = _y_range(tab._c_tyre.plot)
    assert low < 70.0 < high and high - low >= 20.0


def test_one_legend_for_the_four_wheels_and_none_inside_the_plots(studio, three_laps):
    tab, bus, loader = studio
    assert tab._wheel_legend.isHidden(), "no chart, no legend"

    deliver_laps(bus, loader, three_laps)

    assert all(chart.plot.legend is None for chart in tab._all_charts())
    text = tab._wheel_legend.text()
    positions = [text.index(f"&nbsp;{corner}") for corner in ("FL", "FR", "RL", "RR")]
    assert positions == sorted(positions), "front left, front right, rear left, rear right"
    for corner in WHEELS:
        assert WHEEL_COLORS[corner] in text
        (curve,) = [c for c in tab._c_tyre.plot.listDataItems() if c.name() == corner]
        assert curve.opts["pen"].color().name() == QColor(WHEEL_COLORS[corner]).name()
    assert not tab._wheel_legend.isHidden()
    # It stays in place while the charts scroll: it is not in the scrolling page.
    assert tab._wheel_legend.parent() is tab
    assert tab._scroll.widget().isAncestorOf(tab._c_tyre)


def test_the_friction_chart_keeps_its_reference_at_one(studio, three_laps):
    tab, bus, loader = studio

    deliver_laps(bus, loader, three_laps)

    (line,) = [item for item in tab._c_friction.plot.items if isinstance(item, pg.InfiniteLine)]
    assert line.value() == pytest.approx(1.0)
    low, high = _y_range(tab._c_friction.plot)
    assert low < 1.0 < high, "the line is in view whatever the laps did"


# ---------------------------------------------------------------------------
# The page: one lap axis, charts that share the height, nothing empty
# ---------------------------------------------------------------------------


def test_the_lap_axis_is_named_once_and_shared(studio, three_laps):
    tab, bus, loader = studio

    deliver_laps(bus, loader, three_laps)

    charts = _shown(tab)
    assert charts == tab._all_charts()
    lead = charts[0].plot.getViewBox()
    for chart in charts:
        axis = chart.plot.getAxis("bottom")
        assert axis._tickLevels == [[(1.0, "1"), (2.0, "2"), (3.0, "3")]], "no lap 1.5"
        assert axis.autoSIPrefix is False, 'no "Lap # (x0.001)"'
        assert axis.label.isVisible() == (chart is charts[-1]), "named under the last chart only"
        if chart is not charts[0]:
            assert chart.plot.getViewBox().linkedView(pg.ViewBox.XAxis) is lead
    assert charts[-1].plot.getAxis("bottom").labelText == tr("Lap")
    x_low, x_high = lead.viewRange()[0]
    assert x_low <= 0.5 and x_high >= 3.5


def test_many_laps_are_ticked_at_whole_laps_only():
    ticks = StintTab._lap_ticks(list(range(1, 60)))[0]

    assert 10 <= len(ticks) <= 25
    assert all(value == int(value) and text == str(int(value)) for value, text in ticks)
    assert ticks[0] == (1.0, "1")


def test_the_charts_share_the_height_and_scroll_when_it_is_short(studio, three_laps):
    tab, bus, loader = studio

    deliver_laps(bus, loader, three_laps)

    assert tab._scroll.widgetResizable(), "with room to spare the charts grow"
    for chart in _shown(tab):
        assert chart.minimumHeight() >= 170, "never squashed below what can be read"
        # The wheel scrolls the page wherever the pointer is.
        assert chart._view.testAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        assert chart.plot.getViewBox().state["mouseEnabled"] == [False, False]
    assert tab._scroll.widget().minimumSizeHint().height() >= 8 * 170


def test_a_capture_without_wheel_channels_hides_the_charts_it_cannot_draw(studio):
    tab, bus, loader = studio
    laps = [
        analysis_lap("a.csv", with_wheels=False),
        analysis_lap("b.csv", sector_times_s=(19.0, 21.0, 20.5), with_wheels=False),
    ]

    deliver_laps(bus, loader, laps)

    assert _shown(tab) == [tab._c_times, tab._c_fuel, tab._c_fuel_used], "hidden, not empty"
    assert tab._wheel_legend.isHidden(), "no per-wheel chart: no legend for the wheels"
    # The lap axis is named under what is now the last chart.
    assert tab._p_fuel_used.getAxis("bottom").label.isVisible()
    assert not tab._p_fuel.getAxis("bottom").label.isVisible()
    assert _tile(tab, "best") == ("1:00.000", "L1")


def test_a_stint_of_one_lap_has_its_charts(studio, three_laps):
    tab, bus, loader = studio

    deliver_laps(bus, loader, three_laps[:1])

    assert _shown(tab) == tab._all_charts()
    assert sorted(lines_of(tab._c_tyre.plot)) == sorted(WHEELS)
    # One lap is a point in the middle of the axis, not a bar across the window.
    x_low, x_high = tab._p_times.getViewBox().viewRange()[0]
    assert x_low < 1.0 < x_high and x_high - x_low >= 4.0


def test_a_new_selection_does_not_keep_the_previous_charts(studio, three_laps):
    tab, bus, loader = studio
    deliver_laps(bus, loader, three_laps)
    assert _shown(tab)

    other = analysis_lap("other.csv")
    bus.laps_selected.emit([other.source_path])  # requested, not loaded yet

    assert tab._summary.text() == tr("Loading {n} lap(s)…").format(n=1)
    assert not tab._summary.isHidden()
    assert _shown(tab) == [] and tab._wheel_legend.isHidden()
    assert lines_of(tab._c_damper.plot) == {} and bars_of(tab._p_fuel_used) == []
    assert tab._p_times.getAxis("bottom")._tickLevels is None
    assert all(_tile(tab, key) == (EMDASH, "") for key in stint_tiles_keys(tab))

    bus.laps_selected.emit([])
    assert tab._summary.text() == tr("No laps selected.")


# ---------------------------------------------------------------------------
# Lap numbers
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "names",
    [
        ("a.csv", "b.csv", "c.csv"),
        ("run_lap03.csv", "run_lap05.csv"),
        ("one_lap05.csv", "two_lap02.csv"),
    ],
)
def test_the_tabs_number_the_laps_as_the_stint_table_does(names):
    # Whatever the stint table takes its lap numbers from (the place in the
    # stint, or the number in the file name), a lap is "L<that number>" in
    # both tabs. The rule itself is the stint's (tests/test_stint.py).
    laps = [analysis_lap(name) for name in names]
    stint = StintTelemetry.from_laps(laps)
    in_the_table = [int(index) for index in stint.per_lap["lap_index"]]

    assert stint.lap_indices == in_the_table
    assert sectors_tab.stint_view(laps) == (stint.laps, in_the_table)
    table = sectors_tab.sector_table(laps)
    assert table is not None and table.numbers == in_the_table


def test_reading_a_lap_keeps_the_same_lap_across_charts_and_exports(studio):
    tab, bus, loader = studio
    deliver_laps(
        bus,
        loader,
        [
            analysis_lap("run_lap03.csv"),
            analysis_lap("run_lap07.csv", tyre_temp_end_c=81.0, sector_times_s=(19.0, 20.0, 21.0)),
        ],
    )
    tyre = tab._c_tyre
    exported = tyre.export_table()
    assert tab._lap_picker.itemText(2) == "L7"
    tab._lap_picker.setCurrentIndex(2)
    for chart in _shown(tab):
        assert chart._guide.value() == 7
        assert "L7" in chart._reading.text()
    for wheel in WHEELS:
        assert WHEEL_COLORS[wheel] in tyre._reading.text()
        assert wheel in tyre._reading.text()
    assert "81.00" in tyre._reading.text()
    assert "1:00.000" in tab._c_times._reading.text()
    assert tr("vs previous L{n}").format(n=3) not in tab._gaps.text(), "L3 is not before L7"
    assert tyre.export_table().equals(exported)
    tab._lap_picker.setCurrentIndex(0)
    assert all(c._guide is None and c._reading.isHidden() for c in _shown(tab))
    tab._lap_picker.setCurrentIndex(1)
    bus.laps_selected.emit([])
    assert tab._reader.isHidden() and tyre._guide is None and not tyre._reading.text()
    assert not tab._gaps.text()


def test_reading_a_lap_compares_recorded_times_and_clears_with_the_guide(studio):
    tab, bus, loader = studio
    deliver_laps(
        bus,
        loader,
        [
            analysis_lap("run_lap03.csv", sector_times_s=(19.0, 20.0, 20.0)),
            analysis_lap("run_lap04.csv", sector_times_s=(21.0, 20.0, 20.0)),
            analysis_lap("run_lap05.csv"),
        ],
    )
    tab._lap_picker.setCurrentIndex(3)
    text = tab._gaps.text()
    assert tr("vs best L{n}").format(n=3) in text and "+1.000" in text
    assert tr("vs previous L{n}").format(n=4) in text and "\u22121.000" in text
    tab._lap_picker.setCurrentIndex(2)
    assert tr("vs L{n} (previous and best)").format(n=3) in tab._gaps.text()
    assert tab._gaps.text().count("+2.000") == 1
    tab._lap_picker.setCurrentIndex(1)
    assert tab._gaps.text() == tr("Best lap")
    tab._lap_picker.setCurrentIndex(0)
    assert not tab._gaps.text()


def test_previous_lap_never_crosses_session_boundaries_or_exclusions(studio):
    tab, bus, loader = studio
    deliver_laps(
        bus,
        loader,
        [
            analysis_lap("a_lap01.csv", standing_start=True),
            analysis_lap("a_lap02.csv"),
            analysis_lap("b_lap03.csv", sector_times_s=(20.0, 20.0, 20.5)),
        ],
    )
    assert _tile(tab, "pace")[1] == tr("2 laps · one interval")
    tab._lap_picker.setCurrentIndex(1)
    assert not tab._gaps.text()
    tab._lap_picker.setCurrentIndex(2)
    assert tab._gaps.text() == tr("Best lap")
    tab._lap_picker.setCurrentIndex(3)
    text = tab._gaps.text()
    assert tr("vs best L{n}").format(n=2) in text and "+0.500" in text
    assert tr("vs previous L{n}").format(n=2) not in text


def test_comparison_uses_only_valid_times_for_one_car_and_track(three_laps, monkeypatch):
    stint = StintTelemetry.from_laps(three_laps)
    stint.mark_lap_invalid(3)
    assert _comparable_times(stint) == {0: 60000, 1: 60500}
    stint.per_lap.loc[0, "lap_time_s"] = np.nan
    assert not _comparable_times(stint)
    stint.per_lap.loc[0, "lap_time_s"] = 0.0
    assert not _comparable_times(stint)
    stint.per_lap.loc[0, "lap_time_s"] = 60.0
    lap = stint.laps[0]
    monkeypatch.setattr(lap, "facts", replace(lap.facts, track="XX2"))
    assert not _comparable_times(stint)


def test_sector_gap_does_not_mix_interpolated_and_official_times(studio):
    tab, bus, loader = studio
    lap = analysis_lap()
    lap.meta["lap_time_ms"] = 60_001
    deliver_laps(bus, loader, [lap])
    assert _tile(tab, "best")[0] == "1:00.001"
    assert _tile(tab, "theoretical") == (
        "1:00.000",
        tr("Gap by sectors {gap} s").format(gap="0.000"),
    )
    assert sector_table([lap]).best_lap_row == 0
    assert sector_table([lap]).lap_times_s[0] == pytest.approx(60.0)


def test_the_charts_use_the_lap_numbers(studio):
    tab, bus, loader = studio
    # The number of a lap in its session is the one in its file name.
    laps = [analysis_lap("run_lap03.csv"), analysis_lap("run_lap07.csv", pit_stop=True)]

    deliver_laps(bus, loader, laps)

    points = _points(tab._p_times)
    np.testing.assert_array_equal(points.getData()[0], [3.0, 7.0])
    np.testing.assert_array_equal(lines_of(tab._c_damper.plot)["FL"][0], [3.0, 7.0])
    assert tr("Pit stop in: {laps}").format(laps="L7") in tab._summary.text()
    assert _tile(tab, "best") == ("1:00.000", "L3")
    # Colours still follow the position in the selection: the lap with the
    # stop is not in the averages, so it is an outline of its colour.
    assert points.data["brush"][0].color().name() == trace_color(0)
    assert points.data["pen"][1].color().name() == trace_color(1)
