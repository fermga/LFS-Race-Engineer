"""Switch chart skins with loaded laps without resetting the analysis."""

from __future__ import annotations

import sys

import numpy as np
import pytest

pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QFont

from lfs_telemetry.studio import export, theme
from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.charts import MultiChannelChart
from lfs_telemetry.studio.charts.lap_legend import LapLegend
from lfs_telemetry.studio.charts.xy_panel import XYScatterPanel
from lfs_telemetry.studio.signals import SignalBus
from lfs_telemetry.studio.skins import DEFAULT_SKIN, SKINS
from lfs_telemetry.studio.widgets.dampers_tab import DampersTab
from lfs_telemetry.studio.widgets.sectors_tab import SectorsTab
from lfs_telemetry.studio.widgets.stint_tab import StintTab
from lfs_telemetry.studio.widgets.track_elevation_dock import TrackElevationDock
from lfs_telemetry.studio.widgets.workbook_tab import _BarPanel
from tests.studio._tab_fixtures import analysis_lap
from tests.studio._workbook_fixtures import FakeLoader, deliver_laps, dispose, make_lap


@pytest.fixture
def studio():
    app = create_app([sys.argv[0]])
    original = theme.current_skin()
    widgets = []

    def keep(widget):
        widgets.append(widget)
        return widget

    try:
        # Apply colours in memory only, without saving a user's preferences.
        theme._apply_skin(SKINS[DEFAULT_SKIN, False])
        yield keep
    finally:
        for widget in widgets:
            dispose(widget)
        theme._apply_skin(original)
        app.processEvents()


def _canvas(plot, skin):
    assert plot.backgroundBrush().color() == QColor(skin.paper)
    for name in ("left", "bottom"):
        assert plot.getAxis(name).textPen().color() == QColor(skin.ink)


def test_zoomed_trace_and_delta_retain_samples_cursor_and_legend(studio):
    chart = studio(MultiChannelChart())
    chart.resize(900, 500)
    chart.show()
    legend = studio(LapLegend())
    laps = [make_lap(f"{i}.csv", columns=["throttle"], seed=i) for i in range(2)]
    chart.set_channels(["throttle"])
    chart.set_laps(laps)
    chart.set_bands([(100, 200, "C1")])
    chart.set_x_range(30, 300)
    chart.set_cursor_x(42)
    legend.set_laps(laps)
    row = chart._rows["throttle"]
    trace = row.items[0, "throttle"]
    delta = chart._delta_row.items[1, "__delta__"]
    samples = trace.getOriginalDataset()[1]
    reference = legend.reference_name()

    for skin in (SKINS[DEFAULT_SKIN, True], SKINS["graphite", False]):
        theme._apply_skin(skin)
        _canvas(row.plot, skin)
        _canvas(chart._delta_row.plot, skin)
        assert trace is row.items[0, "throttle"]
        assert trace.getOriginalDataset()[1] is samples
        assert delta is chart._delta_row.items[1, "__delta__"]
        assert chart.x_range() == pytest.approx((30, 300))
        assert row.cursor.value() == 42
        assert row.cursor.pen.widthF() > trace.opts["pen"].widthF()
        assert trace.opts["pen"].color() == QColor(theme.trace_color(0))
        assert delta.opts["pen"].style() == Qt.PenStyle.SolidLine
        assert delta.opts["pen"].color() == QColor(theme.trace_color(1))
        assert legend.reference_name() == reference
        assert theme.trace_color(1) in legend.text()
        image = export.compose_image("Telemetry", [], [], [])
        assert image.pixelColor(0, 0) == QColor(skin.bg)


def test_lap_patterns_match_stacked_shared_and_delta_lines_but_not_flags(studio):
    chart = studio(MultiChannelChart())
    flag = "wheel_FL_lockup"
    chart.set_channels([flag])
    assert not chart.has_lap_lines()
    chart.set_channels(["throttle", "brake", flag])
    assert chart.has_lap_lines()  # The legend can be built before first paint.
    chart.resize(900, 620)
    chart.show()
    laps = [make_lap(f"{i}.csv", columns=["throttle", "brake", flag]) for i in range(5)]
    chart.set_laps(laps)
    styles = [
        Qt.PenStyle.SolidLine,
        Qt.PenStyle.DashLine,
        Qt.PenStyle.DotLine,
        Qt.PenStyle.DashDotLine,
        Qt.PenStyle.SolidLine,
    ]
    for shared in (False, True):
        chart.set_overlay_mode(shared)
        theme._apply_skin(SKINS[DEFAULT_SKIN, shared])
        assert chart.has_shared_rows() == shared
        for row in chart._all_rows():
            for (lap_index, channel), item in row.items.items():
                pen = item.opts["pen"]
                expected = Qt.PenStyle.SolidLine if channel == flag else styles[lap_index]
                assert pen.style() == expected
                assert pen.isCosmetic()
                if len(row.channels) == 1:
                    assert pen.color() == QColor(theme.trace_color(lap_index))


def test_axis_emphasis_preserves_explicit_tick_font_and_major_only_grid(studio):
    chart = studio(MultiChannelChart())
    chart.show()
    chart.set_channels(["speed_ms"])
    plot = chart._rows["speed_ms"].plot
    axis = plot.getAxis("left")
    assert axis.style["tickFont"].weight() >= QFont.Weight.DemiBold
    assert axis.style["tickFont"].pointSizeF() == axis.font().pointSizeF()
    assert axis.style["maxTickLevel"] == 1
    axis.setStyle(maxTickLevel=0)
    font = QFont(axis.font())
    font.setItalic(True)
    axis.setTickFont(font)
    theme._apply_skin(SKINS[DEFAULT_SKIN, True])
    assert axis.style["tickFont"] == font
    assert axis.style["maxTickLevel"] == 0


def test_stint_and_sorted_sectors_keep_their_lap_and_damper_samples(studio):
    loader, bus = FakeLoader(), SignalBus()
    stint = studio(StintTab(loader, bus))
    sectors = studio(SectorsTab(loader, bus))
    dampers = studio(DampersTab(loader, bus))
    elevation = studio(TrackElevationDock(loader, bus))
    laps = [
        analysis_lap("a.csv", sector_times_s=(20.0, 20.0, 20.0)),
        analysis_lap("b.csv", sector_times_s=(19.0, 21.0, 20.5)),
    ]
    deliver_laps(bus, loader, laps)
    stint._lap_picker.setCurrentIndex(2)
    sectors._table.sortItems(0, Qt.SortOrder.DescendingOrder)
    sectors._table.setCurrentCell(0, 0)
    name = sectors._table.item(0, 0)
    histogram = dampers._histograms["FL"][0]
    skin = SKINS[DEFAULT_SKIN, True]
    theme._apply_skin(skin)
    for plot in (
        stint._c_times._view,
        sectors._plot_widget,
        dampers._tiles["FL"]._plot,
        elevation._plot,
    ):
        _canvas(plot, skin)
    assert stint._lap_picker.currentIndex() == 2
    assert "L2" in stint._c_times._reading.text()
    assert theme.wheel_color("FL") in stint._wheel_legend.text()
    assert sectors._table.currentItem() is name
    assert name.data(Qt.ItemDataRole.DecorationRole) == QColor(theme.trace_color(1))
    assert dampers._histograms["FL"][0] is histogram
    assert dampers._tiles["FL"]._color == theme.wheel_color("FL")


def test_scatter_and_workbook_bars_follow_the_active_lap_colour(studio):
    xy = studio(XYScatterPanel())
    bars = studio(_BarPanel())
    t = np.linspace(0, 2 * np.pi, 600)
    xy.set_channels(["accel_lat_mps2", "accel_long_mps2"])
    xy.set_laps(
        [
            make_lap(
                columns=[],
                extra={"accel_lat_mps2": 12 * np.cos(t), "accel_long_mps2": 8 * np.sin(t)},
            )
        ]
    )
    bars.set_channels(["throttle"])
    bars.set_laps([make_lap(columns=["throttle"])])
    radii = xy.ring_radii()
    skin = SKINS[DEFAULT_SKIN, True]
    theme._apply_skin(skin)
    _canvas(xy._plot, skin)
    _canvas(bars._plot, skin)
    assert xy.ring_radii() == radii
    assert xy._items[0].opts["brush"].color().name() == theme.trace_color(0)
    assert bars._bars[0].opts["brush"].color() == QColor(theme.trace_color(0))
