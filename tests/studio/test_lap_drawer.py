"""The lap selector opens on the left and leaves the map on the right."""

from __future__ import annotations

import sys
from contextlib import contextmanager
from pathlib import Path

import pytest

pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

from PySide6.QtCore import QEvent, QPoint, QPointF, QRect, Qt
from PySide6.QtGui import QEnterEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QDockWidget, QMainWindow

from lfs_telemetry import lfs_paths
from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.main_window import MainWindow
from lfs_telemetry.studio.widgets import lap_drawer
from tests.studio._tab_fixtures import write_lap_csv
from tests.studio._workbook_fixtures import dispose, forbid_modal_dialogs


@pytest.fixture(scope="module")
def qapp():
    return create_app([sys.argv[0]])


@pytest.fixture(autouse=True)
def _no_dialogs(monkeypatch):
    opened = forbid_modal_dialogs(monkeypatch)
    yield
    assert opened == []


@contextmanager
def _session(qapp, folder: Path):
    win = MainWindow(folder)
    try:
        win.show()
        win.activateWindow()
        assert win._captures.wait_until_indexed()
        for _ in range(3):
            qapp.processEvents()
        yield win
    finally:
        win._loader.shutdown(30_000)
        dispose(win)


def test_opening_the_left_hand_lap_drawer_leaves_the_right_map_and_analysis_in_place(
    qapp, tmp_path
):
    with _session(qapp, tmp_path) as win:
        drawer = win._lap_drawer
        selector = win._captures
        dock, track = win._captures_dock, win._track_dock
        assert win.dockWidgetArea(dock) == Qt.DockWidgetArea.LeftDockWidgetArea
        assert win.dockWidgetArea(track) == Qt.DockWidgetArea.RightDockWidgetArea
        assert not dock.isVisible()
        assert track.geometry().left() > win.width() // 2
        assert drawer.handle.isVisible() and not drawer.is_pinned()
        assert drawer.isAncestorOf(selector) and not selector.isVisible()
        before = win._center.geometry(), track.geometry()

        drawer.handle.click()
        qapp.processEvents()
        assert selector.isVisible() and not drawer.isWindow()
        assert drawer.x() < 12 and drawer.geometry().right() < track.geometry().left()
        assert (win._center.geometry(), track.geometry()) == before

        drawer.dismiss()
        qapp.processEvents()
        assert not selector.isVisible() and drawer.handle.isVisible()
        assert (win._center.geometry(), track.geometry()) == before


@pytest.mark.parametrize("maximized", [False, True])
def test_studio_full_screen_preserves_the_window_and_drawer(qapp, tmp_path, maximized):
    with _session(qapp, tmp_path) as win:
        if maximized:
            win.showMaximized()
        qapp.processEvents()
        before = win.geometry()
        QTest.keyClick(win, Qt.Key.Key_F11)
        qapp.processEvents()
        assert win.isFullScreen() and win._full_screen.isChecked()
        assert win.menuBar().isVisible()
        win._lap_drawer.open_action.trigger()
        qapp.processEvents()
        assert win._lap_drawer.isVisible()
        QTest.keyClick(win, Qt.Key.Key_Escape)
        assert not win._lap_drawer.isVisible()
        assert win.isFullScreen()
        QTest.keyClick(win, Qt.Key.Key_Escape)
        qapp.processEvents()
        assert not win.isFullScreen() and not win._full_screen.isChecked()
        assert win.isMaximized() == maximized
        assert win.geometry() == before
        win._full_screen.trigger()
        assert win.isFullScreen()
        QTest.keyClick(win, Qt.Key.Key_F11)
        qapp.processEvents()
        assert not win.isFullScreen() and win.isMaximized() == maximized


def test_hover_keeps_the_drawer_closed_and_click_toggles_it(qapp, tmp_path):
    with _session(qapp, tmp_path) as win:
        handle = win._lap_drawer.handle
        point = handle.rect().center()
        event = QEnterEvent(
            QPointF(point), QPointF(handle.mapTo(win, point)), QPointF(handle.mapToGlobal(point))
        )
        qapp.sendEvent(handle, event)
        QTest.qWait(350)
        assert not win._captures.isVisible()
        QTest.mouseClick(handle, Qt.MouseButton.LeftButton)
        assert win._captures.isVisible()
        QTest.mouseClick(handle, Qt.MouseButton.LeftButton)
        assert not win._captures.isVisible()
        QTest.mouseClick(handle, Qt.MouseButton.LeftButton)
        assert win._captures.isVisible()
        QTest.mouseClick(win._center.tabBar(), Qt.MouseButton.LeftButton)
        assert not win._captures.isVisible()


def test_closing_the_pinned_dock_restores_the_flyout(qapp, tmp_path):
    with _session(qapp, tmp_path) as win:
        drawer = win._lap_drawer
        drawer.handle.click()
        drawer._pin.click()
        qapp.processEvents()
        assert win._captures_dock.isVisible() and not drawer.isVisible()
        win._captures_dock.close()
        qapp.processEvents()
        assert not drawer.is_pinned()
        drawer.handle.click()
        assert drawer.isVisible() and win._captures.isVisible()


def test_loading_progress_includes_the_reference_but_stint_uses_only_checked_laps(qapp, tmp_path):
    paths = [
        write_lap_csv(
            tmp_path / f"practice_lap{n:02d}.csv",
            sector_times_s=(2.0, 2.0, 2.0),
            sector_lengths_m=(100.0, 100.0, 100.0),
        )
        for n in range(5)
    ]
    with _session(qapp, tmp_path) as win:
        assert win._captures.select_paths(paths[1:]) == 4
        # Pin another lap while the selection is still loading.
        win._signals.set_reference_lap(paths[0])
        assert win._lap_progress.isVisible()
        assert win._lap_progress.maximum() == 5
        assert win._loader.wait_idle()
        assert win._lap_progress.isHidden()
        center = win._center
        assert [lap.source_path for lap in center.charts._ordered_loaded_laps()] == paths
        assert [lap.source_path for lap in center.stint._chart_laps] == paths[1:]
        assert [lap.source_path for lap in center.sectors._chart_laps] == paths[1:]
        assert [lap.source_path for lap in center.dampers._export_laps()] == paths[1:3]
        assert win._captures.select_paths(paths[1:][::-1]) == 4
        assert not win._loader.is_loading()
        assert [lap.source_path for lap in center.dampers._export_laps()] == paths[4:2:-1]


def _far_away(monkeypatch, win) -> None:
    """Put the pointer well outside the list and its button."""
    monkeypatch.setattr(lap_drawer, "_pointer", lambda: win.mapToGlobal(QPoint(5000, 5000)))


def test_pointer_leave_closes_the_drawer_but_keeps_an_active_search(qapp, tmp_path, monkeypatch):
    with _session(qapp, tmp_path) as win:
        drawer = win._lap_drawer
        _far_away(monkeypatch, win)
        drawer.reveal()
        win._captures._search.setFocus()
        win._captures._search.setText("practice")
        qapp.sendEvent(drawer, QEvent(QEvent.Type.Leave))
        QTest.qWait(lap_drawer._CLOSE_MS + 150)
        assert drawer.isVisible()
        win._captures._search.clear()
        qapp.sendEvent(drawer, QEvent(QEvent.Type.Leave))
        QTest.qWait(lap_drawer._CLOSE_MS + 150)
        assert not drawer.isVisible()


def test_the_drawer_gives_time_and_room_to_reach_it(qapp, tmp_path, monkeypatch):
    with _session(qapp, tmp_path) as win:
        drawer = win._lap_drawer
        where = {"pos": QPoint(5000, 5000)}
        monkeypatch.setattr(lap_drawer, "_pointer", lambda: win.mapToGlobal(where["pos"]))
        drawer.reveal()
        box, reach = drawer.geometry(), lap_drawer._REACH_PX
        button = QRect(drawer.handle.mapTo(win, QPoint(0, 0)), drawer.handle.size())

        # It used to close 380 ms after the pointer left: too soon to reach a lap.
        qapp.sendEvent(drawer, QEvent(QEvent.Type.Leave))
        QTest.qWait(550)
        assert drawer.isVisible()
        QTest.qWait(lap_drawer._CLOSE_MS - 550 + 200)
        assert not drawer.isVisible()

        # Near the list, its button or the gap between them, it stays open for good.
        near = (
            QPoint(box.right() + reach - 4, box.center().y()),
            QPoint(box.center().x(), box.bottom() + reach - 4),
            QPoint(button.right() + reach - 4, button.center().y()),
            QPoint(button.center().x(), (button.bottom() + box.top()) // 2),
        )
        for spot in near:
            where["pos"] = spot
            drawer.reveal()
            assert drawer._within_reach(), spot
            qapp.sendEvent(drawer, QEvent(QEvent.Type.Leave))
            QTest.qWait(lap_drawer._CLOSE_MS + 200)
            assert drawer.isVisible(), spot

        # Past that margin it closes after the wait, with no further event.
        where["pos"] = QPoint(box.right() + reach + 8, box.center().y())
        assert not drawer._within_reach()
        QTest.qWait(lap_drawer._CLOSE_MS + 250)
        assert not drawer.isVisible()

        # A press elsewhere still closes it at once, however near.
        where["pos"] = near[0]
        drawer.reveal()
        QTest.mouseClick(win.centralWidget(), Qt.MouseButton.LeftButton)
        assert not drawer.isVisible()


@pytest.mark.parametrize("show_log", [False, True])
def test_previous_layout_migrates_the_map_once_and_retains_log_visibility(
    qapp, tmp_path, monkeypatch, show_log
):
    # Layout 6 split the left column vertically, with two tabs below Captures.
    old = QMainWindow()
    area = Qt.DockWidgetArea

    def dock(name, side):
        widget = QDockWidget(old)
        widget.setObjectName(name)
        old.addDockWidget(side, widget)
        return widget

    captures = dock("CapturesDock", area.LeftDockWidgetArea)
    dock("ChannelsDock", area.RightDockWidgetArea).hide()
    track = dock("TrackMapDock", area.LeftDockWidgetArea)
    old.splitDockWidget(captures, track, Qt.Orientation.Vertical)
    elevation = dock("TrackElevationDock", area.LeftDockWidgetArea)
    old.tabifyDockWidget(track, elevation)
    log = dock("CaptureLogDock", area.BottomDockWidgetArea)
    log.setVisible(show_log)
    old.show()
    qapp.processEvents()
    settings = lfs_paths.settings()
    settings.setValue("layoutVersion", 6)
    settings.setValue("geometry", old.saveGeometry())
    settings.setValue("windowState", old.saveState())
    dispose(old)

    # Catch a regression before Qt can crash in tabifyDockWidget.
    restored = []
    restore = MainWindow.restoreState

    def restore_current(win, state):
        version = settings.value("layoutVersion", 0, int)
        assert version != 6
        restored.append(version)
        return restore(win, state)

    monkeypatch.setattr(MainWindow, "restoreState", restore_current)
    with _session(qapp, tmp_path) as win:
        assert win.dockWidgetArea(win._track_dock) == Qt.DockWidgetArea.RightDockWidgetArea
        assert win._elev_dock in win.tabifiedDockWidgets(win._track_dock)
        assert win._log_dock.isVisible() == show_log
        assert not win._captures.isVisible()
        win._log_dock.setVisible(not show_log)
    with _session(qapp, tmp_path) as win:
        assert restored == [settings.value("layoutVersion", 0, int)]
        assert win._log_dock.isVisible() != show_log


def test_shortcuts_preserve_search_and_lap_order_across_dismissals(qapp, tmp_path):
    session = tmp_path / "Weekend" / "Saturday"
    session.mkdir(parents=True)
    laps = [
        write_lap_csv(
            session / f"practice_lap{n:02d}.csv",
            sector_times_s=(2.0, 2.0, 2.0),
            sector_lengths_m=(100.0, 100.0, 100.0),
        )
        for n in (2, 1)
    ]
    with _session(qapp, tmp_path) as win:
        selector = win._captures
        QTest.keyClick(win, Qt.Key.Key_L, Qt.KeyboardModifier.ControlModifier)
        qapp.processEvents()
        assert selector.isVisible()
        selector._search.setFocus()
        selector._search.setText("practice")
        assert selector.select_paths(laps) == 2

        QTest.keyClick(selector._search, Qt.Key.Key_Escape)
        qapp.processEvents()
        assert not selector.isVisible()
        assert "2" in win._lap_drawer.handle.text()

        win._lap_drawer.reveal()
        qapp.processEvents()
        assert selector.isVisible() and selector._search.text() == "practice"
        assert selector.selected_paths() == laps


def test_pinning_reuses_the_selector_and_survives_restart(qapp, tmp_path):
    with _session(qapp, tmp_path) as win:
        drawer = win._lap_drawer
        selector = win._captures
        drawer.reveal()
        selector._search.setText("race")
        drawer.set_pinned(True)
        qapp.processEvents()
        assert drawer.is_pinned() and selector.isVisible()
        assert win._captures_dock.isAncestorOf(selector)
        assert selector is win._captures and selector._search.text() == "race"
        drawer.dismiss()
        assert selector.isVisible()

    with _session(qapp, tmp_path) as win:
        assert win._lap_drawer.is_pinned() and win._captures.isVisible()
        selector = win._captures
        win._lap_drawer.set_pinned(False)
        win._lap_drawer.dismiss()
        qapp.processEvents()
        assert win._lap_drawer.isAncestorOf(selector) and not selector.isVisible()
        win._lap_drawer.reveal()
        assert selector is win._captures and selector.isVisible()

    with _session(qapp, tmp_path) as win:
        assert not win._lap_drawer.is_pinned()
        assert win._lap_drawer.handle.isVisible() and not win._captures.isVisible()
