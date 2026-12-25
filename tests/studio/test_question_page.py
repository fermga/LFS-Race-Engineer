"""The analysis page (``widgets.question_page``) and its six predefined views."""

from __future__ import annotations

import sys
import weakref

import numpy as np
import pytest

pytest.importorskip("PySide6")

from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QLabel

from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.charts import MultiChannelChart
from lfs_telemetry.studio.charts.wheel_grid import WheelGridChart
from lfs_telemetry.studio.i18n import _ES, tr
from lfs_telemetry.studio.models.lap_set import LapSet
from lfs_telemetry.studio.signals import SignalBus
from lfs_telemetry.studio.widgets._info_button import InfoButton
from lfs_telemetry.studio.widgets._metric_help import metric_help
from lfs_telemetry.studio.widgets.question_page import (
    CORNERS,
    GRAPH,
    WHEELS,
    XY,
    PageSpec,
    QuestionPage,
    Section,
    Tile,
)
from lfs_telemetry.studio.widgets.question_pages import PAGES
from lfs_telemetry.telemetry import lap_kpis as kpis
from lfs_telemetry.telemetry.channels import CHANNELS
from tests.studio._workbook_fixtures import FakeLoader, deliver_laps, dispose, make_lap


@pytest.fixture(scope="module")
def qapp():
    return create_app([sys.argv[0]])


SPEC = PageSpec(
    key="test",
    title="Tyres",
    tiles=(
        Tile("top", "Top speed", kpis.top_speed),
        Tile("full", "At full throttle", kpis.full_throttle_share, note=lambda _lap: "a note"),
        Tile("none", "Fuel used", kpis.fuel_used),
    ),
    sections=(
        Section("Speed", "The result of everything below.", GRAPH, ("speed_ms",)),
        Section(
            "Load on each tyre",
            "What presses each tyre on the road: more load, more grip, up to a point.",
            WHEELS,
            ("wheel_*_vertical_load_n",),
        ),
        Section(
            "G-G diagram",
            "The angle between where the car points and where it goes.",
            XY,
            ("accel_lat_mps2", "accel_long_mps2"),
        ),
    ),
)

_COLUMNS = [
    "throttle",
    "accel_lat_mps2",
    "accel_long_mps2",
    *[f"wheel_{wheel}_vertical_load_n" for wheel in ("FL", "FR", "RL", "RR")],
]


def _lap(name: str, top_ms: float, seed: int = 0):
    """A lap whose speedometer peaks at ``top_ms`` and that is half at full throttle."""
    speed = np.full(600, 30.0)
    speed[300] = top_ms
    throttle = np.where(np.arange(600) < 300, 1.0, 0.0)
    return make_lap(
        name, columns=_COLUMNS, extra={"speed_ms": speed, "throttle": throttle}, seed=seed
    )


@pytest.fixture
def page(qapp):
    """``(page, bus, loader)``: a page of ``SPEC`` on screen, without laps."""
    bus, loader = SignalBus(), FakeLoader()
    page = QuestionPage(SPEC, LapSet(loader, bus), bus)
    page.resize(1100, 900)
    yield page, bus, loader
    dispose(page)


def _show(page, qapp) -> None:
    page.show()
    for _ in range(4):
        qapp.processEvents()


def test_explanations_open_on_click_and_close_on_escape(page, qapp):
    widget, bus, loader = page
    deliver_laps(bus, loader, [_lap("a.csv", 40.0)])
    _show(widget, qapp)
    tile = widget._tiles.tile("top")
    button = tile.findChild(InfoButton)
    assert not tile.toolTip() and not button.toolTip()
    assert qapp.activePopupWidget() is None
    button.click()
    qapp.processEvents()
    popup = qapp.activePopupWidget()
    assert popup is not None
    texts = [label.text() for label in popup.findChildren(QLabel)]
    assert metric_help("Top speed") in texts and "144 km/h" in texts
    QTest.keyClick(popup, Qt.Key.Key_Escape)
    assert qapp.activePopupWidget() is None


def test_every_lap_figure_has_an_explanation():
    assert all(metric_help(tile.title) for page in PAGES for tile in page.tiles)
    assert "SlipFraction" in metric_help("At the limit")


def test_nothing_is_built_until_the_page_is_first_shown(page, qapp):
    widget, bus, loader = page
    deliver_laps(bus, loader, [_lap("a.csv", 40.0)])
    assert widget.charts() == [] and widget.findChildren(MultiChannelChart) == []
    assert widget.tile_texts()["top"][0] == "—", "a tab nobody opens works nothing out"

    _show(widget, qapp)

    assert widget.tile_texts()["top"][0] == "144 km/h"
    graphs = widget.charts()
    assert [type(graph) for graph in graphs] == [MultiChannelChart, WheelGridChart]
    assert isinstance(graphs[1], WheelGridChart)
    assert graphs[1].family() == "wheel_*_vertical_load_n"
    assert graphs[0]._delta_row is None, "the delta is the strip of the page, not a row here"


def test_hidden_page_releases_old_laps_and_plots_until_shown_again(page, qapp):
    widget, bus, loader = page
    _show(widget, qapp)
    a, b = _lap("a.csv", 40.0), _lap("b.csv", 50.0)
    deliver_laps(bus, loader, [a, b])
    graph, grid = widget.charts()
    cloud = widget._clouds[0]
    assert cloud.point_counts() == [600, 600]
    graph.set_x_range(400.0, 650.0)
    bus.cursor_moved.emit(420.0)
    assert widget._samples._x

    widget.hide()
    old = weakref.ref(b)
    del b
    deliver_laps(bus, loader, [a])
    assert old() is None
    assert not widget._samples._x
    for chart in widget.findChildren(MultiChannelChart):
        assert not chart._cache._y
        assert all(not row.items for row in chart._all_rows())
    assert cloud.point_counts() == []

    _show(widget, qapp)
    assert widget.study_lap() is a
    assert graph.x_range() == pytest.approx((400.0, 650.0))
    assert not graph.visible_frame().empty and not grid.chart("FL").visible_frame().empty
    assert cloud.point_counts() == [600]


def test_the_figures_describe_the_first_compared_lap_against_the_reference(page, qapp):
    widget, bus, loader = page
    a, b, c = _lap("a.csv", 40.0), _lap("b.csv", 50.0, seed=1), _lap("c.csv", 45.0, seed=2)
    _show(widget, qapp)

    deliver_laps(bus, loader, [a])
    assert widget.study_lap() is a
    assert widget.tile_texts()["top"] == ("144 km/h", ""), "one lap: nothing to compare it with"
    assert not widget._lap_combo.isEnabled()

    deliver_laps(bus, loader, [a, b, c])
    assert widget.study_lap() is b
    assert widget.tile_texts()["top"] == ("180 km/h", tr("ref {value}").format(value="144 km/h"))
    # A figure with a note of its own keeps it; one without data is a dash.
    assert widget.tile_texts()["full"] == ("50 %", tr("ref {value}").format(value="50 %"))
    assert "a note" in widget._tiles.tile("full").accessibleName()
    assert widget.tile_texts()["none"][0] == "—"

    widget._lap_combo.setCurrentIndex(2)  # the user wants the third lap
    assert widget.study_lap() is c and widget.tile_texts()["top"][0] == "162 km/h"
    deliver_laps(bus, loader, [a, c])  # the second lap leaves the selection
    assert widget.study_lap() is c, "the choice is the lap, not its place in the list"

    widget._lap_combo.setCurrentIndex(0)  # the reference lap itself
    assert widget.tile_texts()["top"] == ("144 km/h", "")

    deliver_laps(bus, loader, [])
    assert widget.study_lap() is None
    assert {value for value, _note in widget.tile_texts().values()} == {"—"}


def test_same_filename_in_two_folders_keeps_the_chosen_lap_and_reference(page, qapp, tmp_path):
    widget, bus, loader = page
    _show(widget, qapp)
    a = _lap(str(tmp_path / "A" / "lap01.csv"), 40.0)
    b = _lap(str(tmp_path / "B" / "lap01.csv"), 50.0)
    c = _lap("lap02.csv", 45.0)
    deliver_laps(bus, loader, [a, b])
    combo = widget._lap_combo
    assert combo.itemText(0) != combo.itemText(1)
    assert all(
        "lap01" in combo.itemText(i) and str(tmp_path) not in combo.itemText(i) for i in (0, 1)
    )
    assert combo.itemText(0) in widget.reference_text()
    combo.setCurrentIndex(0)
    assert widget.study_lap() is a
    combo.setCurrentIndex(1)
    assert widget.study_lap() is b
    assert widget.tile_texts()["top"] == ("180 km/h", tr("ref {value}").format(value="144 km/h"))

    # Removing the duplicate changes both the display name and the index.
    deliver_laps(bus, loader, [b, c])
    assert widget.study_lap() is b and combo.currentText() == "lap01"
    deliver_laps(bus, loader, [a, c, b])
    assert widget.study_lap() is b and combo.currentIndex() == 2
    assert widget.tile_texts()["top"][0] == "180 km/h"


def test_the_delta_is_shown_once_and_only_when_there_is_one(page, qapp):
    widget, bus, loader = page
    a, b = _lap("a.csv", 40.0), _lap("b.csv", 50.0, seed=1)
    _show(widget, qapp)
    strip = widget.delta_chart()
    assert strip is not None and not widget._delta_box.isVisible()
    assert not widget._scroll.isVisible() and widget._empty.isVisible(), "no laps: say so"

    deliver_laps(bus, loader, [a])
    assert widget._scroll.isVisible() and not widget._empty.isVisible()
    assert not widget._delta_box.isVisible(), "one lap has nothing to be compared with"

    deliver_laps(bus, loader, [a, b])
    assert widget._delta_box.isVisible()
    assert sorted(strip._delta_row.items) == [(1, "__delta__")]

    bus.set_x_axis_kind("time")
    assert not widget._delta_box.isVisible(), "no delta against time"
    assert widget._axis_combo.currentData() == "time"
    bus.set_x_axis_kind("distance")
    assert widget._delta_box.isVisible()


def test_the_axis_chosen_on_the_page_is_the_axis_of_studio(page, qapp):
    widget, bus, _loader = page
    _show(widget, qapp)
    heard: list[str] = []
    bus.x_axis_changed.connect(heard.append)

    widget._axis_combo.setCurrentIndex(widget._axis_combo.findData("time"))

    assert heard == ["time"] and bus.x_axis_kind() == "time"
    bus.set_x_axis_kind("distance")


def test_every_graph_of_the_page_zooms_with_the_others_and_with_the_delta(page, qapp):
    widget, bus, loader = page
    _show(widget, qapp)
    deliver_laps(bus, loader, [_lap("a.csv", 40.0), _lap("b.csv", 50.0, seed=1)])
    qapp.processEvents()
    speed, loads = widget.charts()
    strip = widget.delta_chart()

    view = speed._all_rows()[-1].view()
    view.setXRange(500.0, 900.0, padding=0)
    view.sigRangeChangedManually.emit([True, False])

    assert loads.x_range() == pytest.approx((500.0, 900.0))
    assert strip.x_range() == pytest.approx((500.0, 900.0))

    # Zooming one wheel of the grid moves the page too.
    wheel = loads.chart("RR")._all_rows()[0].view()
    wheel.setXRange(1000.0, 1200.0, padding=0)
    wheel.sigRangeChangedManually.emit([True, False])
    assert speed.x_range() == pytest.approx((1000.0, 1200.0))
    assert strip.x_range() == pytest.approx((1000.0, 1200.0))

    widget._reset_btn.click()
    assert speed.x_is_auto() and loads.x_is_auto() and strip.x_is_auto()


def test_the_crosshair_of_studio_is_drawn_on_the_page_on_screen_only(page, qapp):
    widget, bus, loader = page
    _show(widget, qapp)
    deliver_laps(bus, loader, [_lap("a.csv", 40.0)])
    speed = widget.charts()[0]

    bus.cursor_moved.emit(1500.0)
    cursor = speed._all_rows()[0].cursor
    assert cursor.isVisible() and cursor.value() == pytest.approx(1500.0)
    bus.cursor_left.emit()
    assert not cursor.isVisible()

    widget.hide()  # another tab is on screen
    bus.cursor_moved.emit(900.0)
    assert not cursor.isVisible()


def test_the_plot_of_the_delta_strip_is_as_wide_as_the_graphs_under_it(page, qapp):
    from PySide6.QtCore import QPoint

    widget, bus, loader = page
    _show(widget, qapp)
    deliver_laps(bus, loader, [_lap("a.csv", 40.0), _lap("b.csv", 50.0, seed=1)])
    for _ in range(4):
        qapp.processEvents()
    speed, strip = widget.charts()[0], widget.delta_chart()

    def span(chart) -> tuple[int, int]:
        left = chart.mapTo(widget, QPoint(0, 0)).x()
        return left, left + chart.width()

    assert span(strip) == span(speed)


# ---------------------------------------------------------------------------
# The pages there are
# ---------------------------------------------------------------------------


def test_the_pages_have_distinct_titles_and_translated_content():
    keys = [spec.key for spec in PAGES]
    assert len(set(keys)) == len(keys)
    assert len({spec.title for spec in PAGES}) == len(PAGES)
    for spec in PAGES:
        assert spec.tiles and spec.sections
        assert len({tile.key for tile in spec.tiles}) == len(spec.tiles)
        for text in (spec.title, *[t.title for t in spec.tiles]):
            assert text in _ES, f"{spec.key}: {text!r} has no Spanish entry"
        for section in spec.sections:
            assert section.title in _ES and section.how in _ES


def test_every_page_draws_channels_that_exist():
    for spec in PAGES:
        for section in spec.sections:
            assert section.kind in (GRAPH, WHEELS, XY, CORNERS)
            if section.kind == CORNERS:
                assert section.channels == (), "a table of corners draws no channel"
                continue
            if section.kind == WHEELS:
                (family,) = section.channels
                columns = [family.replace("*", wheel) for wheel in ("FL", "FR", "RL", "RR")]
            else:
                columns = list(section.channels)
            if section.kind == XY:
                assert len(columns) == 2
            for column in columns:
                assert column in CHANNELS, f"{spec.key}: {column} is not a channel"


def test_the_figures_of_every_page_cope_with_a_lap_that_lacks_everything():
    bare = make_lap(columns=[])
    for spec in PAGES:
        for tile in spec.tiles:
            figure = tile.figure(bare)
            assert isinstance(figure, kpis.Kpi)
            if tile.note is not None:
                assert isinstance(tile.note(bare), str)


def test_narrow_wheel_readings_use_the_full_row_before_the_cursor_moves(page, qapp):
    widget, bus, loader = page
    deliver_laps(bus, loader, [_lap("ref.csv", 40), _lap("lap.csv", 41)])
    widget.resize(655, 900)
    _show(widget, qapp)
    reading = next(label for label, columns in widget._readings if len(columns) == 4)
    assert reading.width() > widget.width() * 0.85
    before = reading.geometry()
    for x in (100, 200, 400):
        bus.cursor_moved.emit(x)
        qapp.processEvents()
        assert all(wheel in reading.text() for wheel in ("FL", "FR", "RL", "RR"))
        assert reading.geometry() == before
        assert reading.heightForWidth(reading.width()) <= reading.height()
    widget.resize(1400, 900)
    _show(widget, qapp)
    assert not reading._below
    assert widget.reference_text().endswith("ref")


def test_every_page_can_be_shown_with_laps(qapp):
    bus, loader = SignalBus(), FakeLoader()
    laps = LapSet(loader, bus)
    shown = []
    try:
        for spec in PAGES:
            widget = QuestionPage(spec, laps, bus)
            widget.resize(1000, 800)
            widget.show()
            shown.append(widget)
        deliver_laps(bus, loader, [make_lap("a.csv"), make_lap("b.csv", seed=1)])
        qapp.processEvents()
        for widget in shown:
            assert widget.charts(), widget.spec.key
            assert all(value for value, _note in widget.tile_texts().values())
            # The tab already identifies the page. Keep only the comparison and controls.
            header = widget.layout().itemAt(0).layout()
            items = [
                row.itemAt(i).widget()
                for j in range(header.count())
                for row in (header.itemAt(j).layout(),)
                for i in range(row.count())
            ]
            assert [item.text() for item in items if isinstance(item, QLabel)] == [
                widget.reference_text(),
                tr("Lap:"),
                tr("X-axis: "),
            ]
            assert widget.reference_text()
            controls = (widget._lap_combo, widget._axis_combo, widget._reset_btn)
            assert all(control in items for control in controls)
    finally:
        for widget in shown:
            dispose(widget)


# ---------------------------------------------------------------------------
# The corners of the track: shaded on the graphs, listed in the summary
# ---------------------------------------------------------------------------


@pytest.fixture
def two_corners(monkeypatch):
    """Make every lap a lap of a track with two corners (the geometry is not the point here)."""
    from lfs_telemetry.studio.widgets import corner_table as table_mod
    from lfs_telemetry.studio.widgets import question_page as page_mod
    from lfs_telemetry.telemetry.corners import Corner

    corners = [
        Corner(1, "right", 400.0, 450.0, 500.0, 30.0),
        Corner(2, "left", 1600.0, 1650.0, 1700.0, 60.0),
    ]
    monkeypatch.setattr(page_mod, "corners_of", lambda _lap: list(corners))
    monkeypatch.setattr(table_mod, "corners_of", lambda _lap: list(corners))
    return corners


def test_the_corners_are_shaded_and_numbered_on_every_graph_of_a_page(page, qapp, two_corners):
    widget, bus, loader = page
    _show(widget, qapp)
    deliver_laps(bus, loader, [_lap("a.csv", 40.0), _lap("b.csv", 50.0, seed=1)])
    speed, loads = widget.charts()

    wanted = [(400.0, 500.0, "1"), (1600.0, 1700.0, "2")]
    assert speed.bands() == wanted
    assert loads.chart("FL").bands() == wanted and widget.delta_chart().bands() == wanted
    # A band per corner on each row; the numbers on the first row only.
    assert len(speed._all_rows()[0].band_items) == 4
    assert len(widget.delta_chart()._all_rows()[0].band_items) == 4

    bus.set_x_axis_kind("time")  # a corner is a place on the lap
    assert speed._all_rows()[0].band_items == []
    bus.set_x_axis_kind("distance")
    assert len(speed._all_rows()[0].band_items) == 4


def test_the_summary_page_lists_the_corners_and_shows_the_one_clicked(qapp, two_corners):
    from lfs_telemetry.studio.widgets.question_pages import SUMMARY

    bus, loader = SignalBus(), FakeLoader()
    widget = QuestionPage(SUMMARY, LapSet(loader, bus), bus)
    widget.resize(1200, 900)
    try:
        _show(widget, qapp)
        reference, lap = _lap("ref.csv", 40.0), _lap("mine.csv", 50.0, seed=1)
        deliver_laps(bus, loader, [reference, lap])
        (table,) = widget.corner_tables()
        assert table.rowCount() == 4, "two corners, the straights and the lap"
        assert table.cell_text(0, 0).startswith("1") and table.cell_text(1, 0).startswith("2")
        assert table.cell_text(2, 0) == tr("Straights") and table.cell_text(3, 0) == tr("Lap")
        assert "(" in table.cell_text(0, 1), "each figure with its difference to the reference"

        # The other lap of the selection: the table follows the lap being read.
        widget._lap_combo.setCurrentIndex(0)
        assert "(" not in table.cell_text(0, 1), "the reference lap has nothing to differ from"

        heard: list[float] = []
        bus.cursor_moved.connect(heard.append)
        table.cellClicked.emit(1, 0)
        speed = widget.charts()[0]
        assert speed.x_range() == pytest.approx((1500.0, 1800.0)), "the corner and a margin"
        assert heard == [1650.0], "the cursor goes to its apex, on the map too"
        table.cellClicked.emit(3, 0)  # the row of the whole lap is not a corner
        assert heard == [1650.0]
    finally:
        dispose(widget)
