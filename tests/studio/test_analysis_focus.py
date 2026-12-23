"""Following a corner across topics never changes the reference or rewrites a lap."""

from __future__ import annotations

import sys

import numpy as np
import pytest

pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

from lfs_telemetry.app.capture_runner import CaptureRunner
from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.i18n import tr
from lfs_telemetry.studio.models.lap_set import LapSet
from lfs_telemetry.studio.signals import SignalBus
from lfs_telemetry.studio.widgets import corner_table, question_page
from lfs_telemetry.studio.widgets._corner_metrics import corner_change, corner_labels, corner_values
from lfs_telemetry.studio.widgets.center_tabs import CenterTabs
from lfs_telemetry.studio.widgets.question_pages import PAGES, SUMMARY
from lfs_telemetry.telemetry.corners import Corner, corners_of
from lfs_telemetry.telemetry.lap_kpis import Kpi
from tests.studio._workbook_fixtures import FakeLoader, deliver_laps, dispose, make_lap


@pytest.fixture(scope="module")
def qapp():
    return create_app([sys.argv[0]])


CORNERS = [Corner(1, "left", 300, 450, 600, 50), Corner(2, "right", 700, 800, 900, 80)]


def _lap(name="lap01.csv", shift=0):
    distance = np.arange(1001)
    return make_lap(
        name,
        n=len(distance),
        columns=[],
        length_m=1000,
        duration_s=50,
        extra={
            "speed_ms": np.abs(distance - 450) / 10 + 15,
            "brake": ((distance >= 240 + shift) & (distance < 420)).astype(float),
            "throttle": (distance >= 510 + shift).astype(float),
            "slip_angle_balance_rad": np.deg2rad(1.25),
            "roll": np.deg2rad(-2.0),
            "pitch": np.deg2rad(1.0),
            "wheel_FL_susp_deflect_m": distance / 10000,
            "wheel_FR_susp_deflect_m": distance / 20000,
            **{
                f"wheel_{wheel}_lockup": (distance >= 310) & (distance < 314)
                for wheel in ("FL", "FR", "RL", "RR")
            },
        },
    )


def test_corner_reports_use_the_same_apex_and_braking_window_as_summary():
    lap = _lap()
    brakes = corner_values("brakes", lap, CORNERS, 0)
    assert brakes["time"].value == pytest.approx(15)
    assert brakes["brake"].value == 210
    assert brakes["lock"].value == pytest.approx(0.2)  # Four wheels at once.
    assert brakes["minimum"].value == pytest.approx(54)
    engine = corner_values("engine", lap, CORNERS, 0)
    assert engine["throttle"].value == 60
    assert engine["exit"].value == pytest.approx(108)
    assert engine["spin"].value is None
    assert corner_values("brakes", lap, CORNERS, 1)["brake"].value is None
    assert corner_values("engine", lap, [Corner(3, "left", 1050, 1100, 1200, 50)], 0) == {}


def test_travel_uses_the_wider_span_and_never_treats_missing_as_zero():
    metrics = corner_values("suspension", _lap(), CORNERS, 0)
    assert metrics["front"].value == pytest.approx(29.7)
    assert metrics["rear"].value is None
    assert metrics["roll"].value == pytest.approx(2)
    assert metrics["pitch"].value == pytest.approx(1)
    metrics = corner_values("balance", _lap(), CORNERS, 0)
    assert metrics["balance"].value == pytest.approx(1.25)
    assert metrics["front"].value is None


def test_pedal_differences_read_in_the_same_direction_on_either_side_of_the_apex():
    assert corner_change("brake", Kpi(106, "m"), Kpi(100, "m")) == tr("{n} m earlier").format(n=6)
    assert corner_change("throttle", Kpi(6, "m"), Kpi(0, "m")) == tr("{n} m later").format(n=6)
    assert corner_change("brake", Kpi(None), Kpi(100, "m")) == ""


def test_summary_uses_the_reference_bands_when_each_lap_defines_its_own_path(qapp):
    def bend(name, approach):
        lap = _lap(name)
        angle = np.clip((np.arange(len(lap.raw)) - approach) / 75, 0, np.pi / 2)
        lap.raw["pos_x"] = np.cumsum(np.cos(angle))
        lap.raw["pos_y"] = np.cumsum(np.sin(angle))
        return lap

    reference, study = bend("ref.csv", 300), bend("mine.csv", 335)
    (corner,) = corners_of(reference)
    assert corners_of(study)[0].apex_m != corner.apex_m
    bus, loader = SignalBus(), FakeLoader()
    page = question_page.QuestionPage(SUMMARY, LapSet(loader, bus), bus)
    try:
        page.show()
        deliver_laps(bus, loader, [reference, study])
        (table,) = page.corner_tables()
        assert table.corners() == [corner]
        assert page.charts()[0].bands() == [(corner.start_m, corner.end_m, "1")]
        table.cellClicked.emit(0, 0)
        assert page._corner_pick.currentIndex() == 1
        assert page._cursor == corner.apex_m
        page._lap_combo.setCurrentIndex(0)
        assert table.corners() == [corner]
    finally:
        dispose(page)


@pytest.mark.parametrize("spec", PAGES[1:], ids=lambda s: s.key)
def test_groups_cover_each_chart_without_replacing_its_signals(spec):
    assert set().union(*(set(g.sections) for g in spec.groups)) == set(range(len(spec.sections)))
    assert all(len(set(g.sections)) == len(g.sections) for g in spec.groups)
    assert corner_labels(spec.key).keys() == corner_values(spec.key, _lap(), CORNERS, 0).keys()


def test_filter_and_corner_follow_selection_without_loading_unvisited_topics(qapp, monkeypatch):
    for module in (question_page, corner_table):
        monkeypatch.setattr(module, "corners_of", lambda _lap: CORNERS)
    bus, loader = SignalBus(), FakeLoader()
    tabs = CenterTabs(loader, bus, CaptureRunner())
    tabs.resize(1000, 760)
    try:
        tabs.show()
        deliver_laps(bus, loader, [_lap(), _lap("lap02.csv", 5)])
        qapp.processEvents()
        tabs.pages["summary"].corner_tables()[0].cellClicked.emit(0, 0)
        brakes = tabs.pages["brakes"]
        assert not brakes.charts()
        tabs.setCurrentWidget(brakes)
        qapp.processEvents()
        assert brakes._corner_pick.currentIndex() == 1
        assert brakes._corner_tiles.isVisible() and not brakes._tiles.isVisible()
        assert tr("{n} m later").format(n=5) in brakes._corner_tiles.tile("brake").accessibleName()
        assert brakes.charts()[0].x_range() == pytest.approx((200, 700))
        brakes._groups.button(2).click()
        assert [i for i, f in enumerate(brakes._frames) if f.isVisible()] == [1, 3, 4]
        brakes._jump.menu().actions()[5].trigger()
        assert brakes._groups.checkedId() == 0 and brakes._frames[5].isVisible()
        brakes._next.click()
        assert brakes._corner_pick.currentIndex() == 2
        brakes._previous.click()
        brakes._delta_btn.click()
        assert not brakes._delta_box.isVisible()
        assert brakes._corner_tiles.isVisible()
        engine = tabs.pages["engine"]
        tabs.setCurrentWidget(engine)
        qapp.processEvents()
        assert engine._corner_tiles.isVisible()
        assert (
            tr("{n} m later").format(n=5) in engine._corner_tiles.tile("throttle").accessibleName()
        )
        engine._lap_combo.setCurrentIndex(0)
        assert not engine._corner_tiles.tile("throttle").note_text()
        balance = tabs.pages["balance"]
        tabs.setCurrentWidget(balance)
        balance._groups.button(3).click()
        assert not balance._corner_pick.isVisible()
        assert not balance._corner_tiles.isVisible() and balance._tiles.isVisible()
        balance._groups.button(0).click()
        assert balance._corner_tiles.isVisible()
        bus.set_x_axis_kind("time")
        assert not balance._corner_tiles.isVisible() and not balance._corner_pick.isVisible()
        tabs.setCurrentWidget(brakes)
        bus.set_x_axis_kind("distance")
        assert brakes._corner_pick.currentIndex() == 0
        assert brakes._tiles.isVisible()
        assert not tabs.pages["tyres"].charts()
    finally:
        tabs.live.shutdown()
        tabs.observer.shutdown()
        dispose(tabs)
