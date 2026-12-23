"""Analysis readings follow the active lap, the plot units and the cursor axis."""

from __future__ import annotations

import sys

import numpy as np
import pytest

pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

from PySide6.QtGui import QTextDocumentFragment

from lfs_telemetry.app.capture_runner import CaptureRunner
from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.charts.lap_arrays import LapArrayCache
from lfs_telemetry.studio.i18n import tr
from lfs_telemetry.studio.models.lap_set import LapSet
from lfs_telemetry.studio.signals import SignalBus
from lfs_telemetry.studio.widgets._analysis_values import LapReading, comparison
from lfs_telemetry.studio.widgets._format import EMDASH
from lfs_telemetry.studio.widgets.center_tabs import CenterTabs
from lfs_telemetry.studio.widgets.question_page import QuestionPage
from lfs_telemetry.studio.widgets.question_pages import ENGINE, TYRES
from lfs_telemetry.telemetry.lap_kpis import Kpi
from tests.studio._tab_fixtures import analysis_lap
from tests.studio._workbook_fixtures import FakeLoader, deliver_laps, dispose, make_lap


@pytest.fixture(scope="module")
def qapp():
    return create_app([sys.argv[0]])


def test_comparison_uses_displayed_precision_and_percentage_points():
    assert comparison(Kpi(9.54, "%", 1), Kpi(8.96, "%", 1)) == f"+0.5 {tr('pp')}"
    assert comparison(Kpi(59.915, "s", 3), Kpi(60, "s", 3)) == "−0.085 s"
    assert comparison(Kpi(12.49, "km/h"), Kpi(12.1, "km/h")) == ""
    for invalid in [Kpi(None, "s"), Kpi(np.nan, "s"), Kpi(4, "m")]:
        assert comparison(Kpi(1, "s"), invalid) == ""


def test_reading_uses_plot_units_and_does_not_replace_missing_samples():
    lap = make_lap(
        n=3,
        duration_s=2,
        length_m=100,
        columns=[],
        extra={
            "wheel_FL_vertical_load_n": [3000, 3150, 3200],
            "wheel_RR_susp_speed_mps": 0.125,
            "accel_lat_mps2": -9.80665,
            "gear_lfs": [-1, 0, 1],
            "throttle": [0.2, 0.75, np.nan],
            "car": "XFG",
        },
    )
    cache = LapArrayCache()
    at = LapReading(cache, lap, "distance", 49.9)
    assert at.value("wheel_FL_vertical_load_n") == "3.15 kN"
    assert at.value("wheel_RR_susp_speed_mps") == "125 mm/s"
    assert at.value("accel_lat_mps2") == "-1.00 g"
    assert at.value("throttle") == "75.0 %"
    assert at.value("gear_lfs") == "N"
    assert at.value("car") == at.value("brake") == EMDASH
    assert LapReading(cache, lap, "time", 1.99).value("throttle") == EMDASH
    for x in (-1, 101, np.nan):
        assert LapReading(cache, lap, "distance", x).value("speed_ms") == EMDASH


def test_nearest_handles_reversing_missing_positions_and_time_only_laps():
    cache = LapArrayCache()
    lap = make_lap(n=5, columns=[])
    lap.raw["current_lap_dist_m"] = [0, 12, np.nan, 8, 24]
    assert cache.nearest(lap, "distance", 8.2) == 3
    assert cache.nearest(lap, "distance", 25) is None
    limited = make_lap(n=5, columns=[], duration_s=4)
    limited.raw["current_lap_dist_m"] = np.nan
    assert cache.nearest(limited, "distance", 0) is None
    assert cache.nearest(limited, "time", 2.98) == 3


def _speed(page):
    label = next(label for label, cols in page._readings if cols == ("speed_ms",))
    return QTextDocumentFragment.fromHtml(label.text()).toPlainText()


def test_cursor_tracks_distance_time_lap_switch_and_exit(qapp):
    loader, bus = FakeLoader(), SignalBus()
    page = QuestionPage(ENGINE, LapSet(loader, bus), bus)
    try:
        page.show()
        reference = make_lap("a.csv", columns=[], extra={"speed_ms": 20.0})
        study = make_lap(
            "b.csv", columns=[], n=301, duration_s=66, extra={"speed_ms": np.linspace(20, 50, 301)}
        )
        deliver_laps(bus, loader, [reference, study])
        qapp.processEvents()
        delta = page.delta_chart()
        assert delta.delta_at(1, 1500.25) == pytest.approx(3.0005)
        for index, distance in ((0, 100), (2, 100), (1, -1), (1, 3001), (1, np.nan)):
            assert delta.delta_at(index, distance) is None
        page.charts()[0].cursor_moved.emit(1500)
        assert page._position.minimumSize() == page._position.maximumSize()
        assert page._delta_value.minimumSize() == page._delta_value.maximumSize()
        assert "126.0 km/h" in _speed(page) and "72.0 km/h" in _speed(page)
        assert "+3.000 s" in page._delta_value.text()
        assert "+108 km/h" in page._tiles.tile("top").accessibleName()
        page._lap_combo.setCurrentIndex(0)
        assert _speed(page) == "72.0 km/h"
        assert "+3.000 s" not in page._delta_value.text()
        assert "+108 km/h" not in page._tiles.tile("top").accessibleName()
        page._lap_combo.setCurrentIndex(1)
        bus.set_x_axis_kind("time")
        assert not _speed(page) and not page._position.text()
        assert delta.delta_at(1, 1500) is None
        bus.cursor_moved.emit(22)
        assert "108.0 km/h" in _speed(page)
        bus.cursor_moved.emit(65)
        assert EMDASH in _speed(page)  # the reference ends at 60 s
        bus.cursor_left.emit()
        assert page._position.minimumWidth() < page._position.maximumWidth()
        assert page._delta_value.minimumWidth() < page._delta_value.maximumWidth()
        assert not page._position.text() and all(not label.text() for label, _ in page._readings)
    finally:
        dispose(page)


def test_cursor_updates_only_shown_sections_and_catches_up_on_group_change(qapp, monkeypatch):
    loader, bus = FakeLoader(), SignalBus()
    page = QuestionPage(TYRES, LapSet(loader, bus), bus)
    calls = []
    section = LapReading.section

    def record(self, columns, reference):
        calls.append(columns)
        return section(self, columns, reference)

    monkeypatch.setattr(LapReading, "section", record)
    try:
        page.show()
        deliver_laps(bus, loader, [make_lap("a.csv"), make_lap("b.csv", seed=1)])
        page._groups.button(1).click()
        bus.cursor_moved.emit(900)
        assert calls == [cols for label, cols in page._readings if label.isVisible()]
        assert len(calls) == 2
        calls.clear()
        page._groups.button(2).click()
        assert calls == [cols for label, cols in page._readings if label.isVisible()]
        assert len(calls) == 3
        for chart in page.charts()[1:4]:
            assert chart.isVisible()
            assert all(row.cursor.value() == 900 for row in chart._all_rows())
        page._delta_btn.click()
        bus.cursor_moved.emit(1300)
        page._delta_btn.click()
        assert page.delta_chart()._all_rows()[0].cursor.value() == 1300
    finally:
        dispose(page)


def test_a_previously_opened_topic_follows_the_chosen_lap(qapp):
    loader, bus = FakeLoader(), SignalBus()
    tabs = CenterTabs(loader, bus, CaptureRunner())
    try:
        tabs.show()
        summary, engine = tabs.pages["summary"], tabs.pages["engine"]
        laps = [analysis_lap("a.csv"), analysis_lap("b.csv", sector_times_s=(25.0, 25.0, 25.0))]
        deliver_laps(bus, loader, laps)
        tabs.setCurrentWidget(engine)
        assert engine.study_lap() is laps[1]
        tabs.setCurrentWidget(summary)
        summary._lap_combo.setCurrentIndex(0)
        tabs.setCurrentWidget(engine)
        assert engine.study_lap() is laps[0] and engine._lap_combo.currentIndex() == 0
        assert engine.tile_texts()["top"] == summary.tile_texts()["top"]
        assert not tabs.pages["tyres"].charts()
    finally:
        tabs.live.shutdown()
        tabs.observer.shutdown()
        dispose(tabs)


def test_study_change_in_another_topic_updates_a_stationary_cursor(qapp):
    loader, bus = FakeLoader(), SignalBus()
    page = QuestionPage(ENGINE, LapSet(loader, bus), bus)
    try:
        page.show()
        reference = make_lap("a.csv", columns=[], extra={"speed_ms": 20.0})
        study = make_lap("b.csv", columns=[], extra={"speed_ms": 40.0})
        deliver_laps(bus, loader, [reference, study])
        bus.cursor_moved.emit(900)
        assert "144.0 km/h" in _speed(page)
        page.hide()
        page.follow_study(reference.source_path)
        page.show()
        assert page._lap_combo.currentIndex() == 0
        assert _speed(page) == "72.0 km/h"
    finally:
        dispose(page)
