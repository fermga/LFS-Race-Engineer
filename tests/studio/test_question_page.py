"""A page that answers one question (``widgets.question_page``) and the pages there are."""

from __future__ import annotations

import sys

import numpy as np
import pytest

pytest.importorskip("PySide6")

from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.charts import MultiChannelChart
from lfs_telemetry.studio.charts.wheel_grid import WheelGridChart
from lfs_telemetry.studio.i18n import _ES, tr
from lfs_telemetry.studio.models.lap_set import LapSet
from lfs_telemetry.studio.signals import SignalBus
from lfs_telemetry.studio.widgets.question_page import (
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
    question="Are the tyres working inside their grip?",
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
    assert widget.tile_texts()["full"] == ("50 %", "a note")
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


def test_the_pages_are_named_ask_a_question_and_differ():
    keys = [spec.key for spec in PAGES]
    assert len(set(keys)) == len(keys)
    assert len({spec.title for spec in PAGES}) == len(PAGES)
    for spec in PAGES:
        assert spec.question.endswith("?")
        assert spec.tiles and spec.sections
        assert len({tile.key for tile in spec.tiles}) == len(spec.tiles)
        for text in (spec.title, spec.question, *[t.title for t in spec.tiles]):
            assert text in _ES, f"{spec.key}: {text!r} has no Spanish entry"
        for section in spec.sections:
            assert section.title in _ES and section.how in _ES


def test_every_page_draws_channels_that_exist():
    for spec in PAGES:
        for section in spec.sections:
            assert section.kind in (GRAPH, WHEELS, XY)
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
    finally:
        for widget in shown:
            dispose(widget)
