"""The capture bar in the main window.

The Capture tab is gone: its button and the light of the link to LFS are
a strip under the menu bar, on show from every tab; its form is the dialog
**Capture settings…**; its log is a panel of the View menu, hidden until
asked for. The window looks for LFS only when the launcher says so.
"""

from __future__ import annotations

import asyncio
import socket
import sys
import threading
import time
from pathlib import Path

import pytest

pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

from PySide6.QtCore import QCoreApplication, QPoint, Qt
from PySide6.QtGui import QAction
from PySide6.QtWidgets import (
    QDialog,
    QDockWidget,
    QLabel,
    QPlainTextEdit,
    QPushButton,
    QToolBar,
    QWidget,
)

from lfs_telemetry.studio import __main__ as launcher
from lfs_telemetry.studio import lfs_link
from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.i18n import tr
from lfs_telemetry.studio.lfs_link import OFF
from lfs_telemetry.studio.main_window import MainWindow
from lfs_telemetry.studio.theme import LED_IDLE_COLOR, LED_OK_COLOR, LED_WAITING_COLOR
from lfs_telemetry.studio.widgets.about_dialog import AboutDialog
from lfs_telemetry.studio.widgets.capture_bar import CaptureBar, CaptureLogPanel
from lfs_telemetry.studio.widgets.capture_settings_dialog import (
    CaptureSettings,
    CaptureSettingsDialog,
)
from lfs_telemetry.studio.widgets.lfs_config_dialog import LfsConfigDialog
from tests._fake_insim import WAIT_S, FakeInSim, is_npl, is_sta, is_ver
from tests._wire import TINY
from tests.studio._workbook_fixtures import dispose, forbid_modal_dialogs


@pytest.fixture(scope="module")
def qapp():
    return create_app([sys.argv[0]])


@pytest.fixture(autouse=True)
def _no_unanswered_dialogs(monkeypatch):
    """An unexpected modal dialog fails the test instead of hanging the run."""
    opened = forbid_modal_dialogs(monkeypatch)
    yield
    assert opened == []


@pytest.fixture
def window_in(qapp, tmp_path: Path):
    """Build main windows on one workspace (and one settings file); all are disposed of."""
    workspace = tmp_path / "captures"
    workspace.mkdir()
    windows: list[MainWindow] = []

    def build() -> MainWindow:
        win = MainWindow(workspace)
        windows.append(win)
        return win

    yield build
    for win in windows:
        dispose(win)


@pytest.fixture
def window(window_in) -> MainWindow:
    return window_in()


def _menu(win: MainWindow, title: str) -> dict[str, QAction]:
    """The entries of one menu of the window, by their text."""
    for top in win.menuBar().actions():
        if top.text() == title and top.menu() is not None:
            return {action.text(): action for action in top.menu().actions() if action.text()}
    raise AssertionError(f"no menu {title!r}")


def _monitor_threads() -> list[threading.Thread]:
    return [t for t in threading.enumerate() if t.name == "lfs-link" and t.is_alive()]


def _top(win: MainWindow, widget) -> int:
    return widget.mapTo(win, QPoint(0, 0)).y()


# ---------------------------------------------------------------------------
# The strip
# ---------------------------------------------------------------------------


def test_there_is_no_capture_tab_any_more(window):
    tabs = window.centralWidget()
    titles = [tabs.tabText(i) for i in range(tabs.count())]
    assert tr("Capture") not in titles
    # Three groups of three analysis topics, then the separate workspaces.
    assert titles == [
        tr("Summary"),
        tr("Sectors"),
        tr("Stint"),
        tr("Tyres"),
        tr("Brakes"),
        tr("Engine"),
        tr("Suspension"),
        tr("Dampers"),
        tr("Handling balance"),
        tr("Telemetry channels"),
        tr("Overlay"),
        tr("Observer"),
        tr("Crew Chief"),
    ]


def test_the_bar_is_a_fixed_strip_under_the_menus_above_docks_and_tabs(qapp, window):
    window.show()
    qapp.processEvents()
    strip = window._capture_toolbar
    bar = window._capture
    assert isinstance(strip, QToolBar) and isinstance(bar, CaptureBar)
    assert window.toolBarArea(strip) == Qt.ToolBarArea.TopToolBarArea
    assert not strip.isMovable() and not strip.isFloatable()

    assert bar.isVisible() and bar._button.isVisible() and bar._btn_settings.isVisible()
    assert bar.width() > 0.9 * window.width(), "it runs the width of the window"
    menu_bottom = _top(window, window.menuBar()) + window.menuBar().height()
    strip_bottom = _top(window, strip) + strip.height()
    assert _top(window, strip) >= menu_bottom
    # (A panel behind another in a group of tabs is parked outside the window.)
    below = [window.centralWidget(), *window.findChildren(QDockWidget)]
    on_show = [w for w in below if w.isVisible() and window.rect().intersects(w.geometry())]
    assert window._center in on_show and window._track_dock in on_show
    assert window._captures_dock not in on_show and window._lap_drawer.handle.isVisible()
    assert all(_top(window, widget) >= strip_bottom for widget in on_show)

    # The main action of the window: clearly bigger than the button next to it.
    assert bar._button.height() > 1.3 * bar._btn_settings.height()
    assert bar._button.width() > 1.3 * bar._btn_settings.width()


def test_the_bar_is_on_show_from_every_tab(qapp, window):
    window.show()
    tabs = window.centralWidget()
    for index in range(tabs.count()):
        tabs.setCurrentIndex(index)
        qapp.processEvents()
        assert window._capture.isVisible() and window._capture._button.isVisible()


def test_workspace_switches_keep_the_last_analysis_and_live_tools_independent(qapp, window):
    tabs = window._center
    window.resize(1280, 720)
    window.show()
    qapp.processEvents()
    modes = tabs._modes
    # The one of Crew Chief is there only for those who share captures with it.
    shown = [button for button in modes.buttons() if not button.isHidden()]
    ordered = sorted(shown, key=lambda button: button.x())
    assert [button.text() for button in ordered] == [
        tr("Analysis"),
        tr("Overlay"),
        tr("Observer"),
        tr("Telemetry channels"),
    ]
    assert [button for button in ordered if button.property("secondary")] == [ordered[-1]]
    for button in shown:
        assert button.isVisibleTo(window) and button.width() >= button.minimumSizeHint().width()
    assert tabs.tabBar().isVisible()
    assert [i for i in range(tabs.count()) if tabs.isTabVisible(i)] == list(range(9))
    tabs.setCurrentWidget(tabs.sectors)
    for page in (tabs.charts, tabs.live, tabs.observer):
        modes.button(tabs.indexOf(page)).click()
        qapp.processEvents()
        assert tabs.currentWidget() is page and page.isVisible()
        assert tabs.tabBar().isHidden()
        assert window._channels_dock.isVisible() == (page is tabs.charts)
    modes.button(0).click()
    assert tabs.tabBar().isVisible()
    assert tabs.currentWidget() is tabs.sectors
    assert not window._capture.runner.running


def test_the_bar_cannot_be_hidden(qapp, window_in):
    first = window_in()
    first.show()
    # Not offered in the menu of bars and panels (a right click on a title bar) ...
    offered = [action.text() for action in first.createPopupMenu().actions() if action.isVisible()]
    assert tr("Capture") not in offered and tr("Captures") in offered
    # ... and a layout saved with it hidden does not hide it at the next start.
    first._capture_toolbar.hide()
    assert first.close()

    second = window_in()
    second.show()
    qapp.processEvents()
    assert second._capture.isVisible()


def test_the_overlay_tab_follows_the_capture_of_the_bar(window):
    runner = window._capture.runner
    assert window._center.live._runner is runner


def test_closing_the_window_stops_a_capture_in_progress(window):
    """The capture is another process: it must not outlive the window."""

    class Running:
        running = True
        stops = 0

        def stop(self) -> str:
            self.stops += 1
            return "Stopping\u2026"

        def status(self) -> dict:
            return {"running": True}

    capture = Running()
    window._capture.runner = window._capture._runner = capture

    assert window.close()

    assert capture.stops == 1
    assert not window._capture._timer.isActive(), "and the bar stops looking at it"


def test_the_overlay_tab_says_where_a_capture_is_started(window):
    window._center.live._poll_runner()
    said = window._center.live._status.text()
    assert said == tr("Set up layers at any time. Press Capture above for live data.")


# ---------------------------------------------------------------------------
# The log panel
# ---------------------------------------------------------------------------


def test_the_capture_log_is_a_panel_hidden_until_asked_for(qapp, window):
    window.show()
    qapp.processEvents()
    dock = window._log_dock
    assert dock.windowTitle() == tr("Capture log")
    assert isinstance(dock.widget(), CaptureLogPanel)
    assert window._capture._log is dock.widget(), "the bar writes the capture's text there"
    assert dock.isHidden()

    # Listed in the View menu with the other panels.
    view = _menu(window, tr("&View"))
    panels = [d.windowTitle() for d in window.findChildren(QDockWidget)]
    assert set(panels) <= set(view) and tr("Capture log") in panels
    entry = view[tr("Capture log")]
    assert entry is dock.toggleViewAction()
    assert entry.isCheckable() and not entry.isChecked()

    entry.trigger()
    qapp.processEvents()
    assert dock.isVisible() and dock.widget().isVisible()

    entry.trigger()
    qapp.processEvents()
    assert dock.isHidden()


def test_nothing_is_drawn_across_the_open_log_panel(qapp, window):
    """Qt leaves an unused tab bar of the tabbed panels where the window ended.

    It is a child of the window like the panels, still on show; the status
    bar used to hide it. Whatever lies over the log panel must be under it
    in the stacking order.
    """
    window.show()
    window._log_dock.show()
    qapp.processEvents()
    dock = window._log_dock
    assert window.dockWidgetArea(dock) == Qt.DockWidgetArea.BottomDockWidgetArea

    stacking = window.children()
    across = [
        child
        for child in stacking
        if isinstance(child, QWidget)
        and child is not dock
        and child.parent() is window
        and child.isVisible()
        and not child.isWindow()
        and child.geometry().intersects(dock.geometry())
    ]
    above = [child for child in across if stacking.index(child) > stacking.index(dock)]
    assert above == [], f"drawn over the log panel: {above}"


def test_reset_layout_puts_the_log_away_and_keeps_the_bar(qapp, window):
    window.show()
    window._log_dock.show()
    qapp.processEvents()
    assert window._log_dock.isVisible()

    _menu(window, tr("&View"))[tr("Reset Layout")].trigger()
    qapp.processEvents()

    assert window._log_dock.isHidden()
    assert window.dockWidgetArea(window._log_dock) == Qt.DockWidgetArea.BottomDockWidgetArea
    assert window._capture.isVisible()
    assert window._lap_drawer.handle.isVisible()
    assert not window._captures_dock.isVisible()
    assert window._track_dock.isVisible()


def test_a_log_panel_left_open_is_open_at_the_next_start(qapp, window_in):
    first = window_in()
    first.show()
    first._log_dock.show()
    qapp.processEvents()
    assert first.close()

    second = window_in()
    second.show()
    qapp.processEvents()
    assert not second._log_dock.isHidden()


# ---------------------------------------------------------------------------
# The settings dialog
# ---------------------------------------------------------------------------


def test_one_click_lfs_guide_keeps_copy_actions_in_sync_with_capture_settings(window, monkeypatch):
    opened: list[CaptureSettingsDialog] = []

    def accept(dialog: CaptureSettingsDialog) -> QDialog.DialogCode:
        opened.append(dialog)
        dialog._insim_host.setText("192.168.1.20")
        dialog._insim_port.setValue(30123)
        dialog._outsim_port.setValue(31000)
        dialog._outgauge_port.setValue(31001)
        return QDialog.DialogCode.Accepted

    monkeypatch.setattr(CaptureSettingsDialog, "exec", accept)
    configured: list[LfsConfigDialog] = []

    def configure(dialog: LfsConfigDialog) -> None:
        configured.append(dialog)
        dialog.findChild(QPushButton, "captureSettings").click()

    monkeypatch.setattr(LfsConfigDialog, "exec", configure)
    action = next(a for a in window.menuBar().actions() if a.text() == tr("Configure LFS…"))
    assert action.menu() is None
    action.trigger()

    assert len(configured) == 1 and configured[0].parent() is window
    assert len(opened) == 1 and opened[0].parent() is configured[0]
    assert window._capture.settings == CaptureSettings(
        insim_host="192.168.1.20", insim_port=30123, outsim_port=31000, outgauge_port=31001
    )
    # The link looks where the capture will connect ...
    link = window._lfs_link.state
    assert (link.status, link.host, link.port) == (OFF, "192.168.1.20", 30123)
    assert not window._lfs_link.running, "and changing the settings does not start it"

    # ... the About box names the port to type ...
    about: list[AboutDialog] = []
    monkeypatch.setattr(AboutDialog, "exec", lambda dialog: about.append(dialog))
    window._action_about()
    assert any("/insim 30123" in label.text() for label in about[0].findChildren(QLabel))

    # ... and the same open guide shows the new ports ready to copy.
    block = configured[0].findChild(QPlainTextEdit, "cfgSnippet").toPlainText()
    assert "OutSim Port 31000" in block.splitlines()
    assert "OutGauge Port 31001" in block.splitlines()
    assert configured[0].findChild(QLabel, "insimCommand").text() == "/insim 30123"


def test_the_settings_are_those_of_the_last_session(window_in):
    CaptureSettings(stem="race", insim_port=30123).save()
    win = window_in()
    assert win._capture.settings == CaptureSettings(stem="race", insim_port=30123)
    assert win._lfs_link.state.port == 30123


# ---------------------------------------------------------------------------
# The link to LFS
# ---------------------------------------------------------------------------


def test_building_a_window_opens_no_connection(qapp, window):
    """Only the launcher starts the link: tests and the self-test of the build never do."""
    window.show()
    qapp.processEvents()
    assert not window._lfs_link.running
    assert window._lfs_link.state.status == OFF
    assert _monitor_threads() == []
    assert window._capture._link_label.text() == tr("LFS InSim status: idle")
    assert f"background-color: {LED_IDLE_COLOR};" in window._capture._led.styleSheet()


def test_the_launcher_starts_the_link(monkeypatch, tmp_path):
    done: list[str] = []

    class Splash:
        def show(self) -> None:
            done.append("splash")

        def reveal(self, window) -> None:
            assert isinstance(window, Window)
            done.append("animation")

    class Window:
        def __init__(self, workspace: Path) -> None:
            done.append("built")

        def show(self) -> None:
            done.append("shown")

        def start_lfs_link(self) -> None:
            done.append("link started")

    class App:
        def processEvents(self) -> None:
            done.append("painted")

        def exec(self) -> int:
            done.append("running")
            return 0

    from lfs_telemetry import logging_setup
    from lfs_telemetry.studio import app as studio_app
    from lfs_telemetry.studio import main_window, startup_splash

    monkeypatch.setattr(startup_splash, "StartupSplash", Splash)
    monkeypatch.setattr(main_window, "MainWindow", Window)
    monkeypatch.setattr(studio_app, "create_app", lambda _argv: App())
    monkeypatch.setattr(logging_setup, "configure_logging", lambda *_a, **_k: tmp_path / "log")
    monkeypatch.setattr(logging_setup, "install_qt_message_handler", lambda: None)
    monkeypatch.setattr(launcher, "_hold_app_mutex", lambda: None)

    assert launcher.main([str(tmp_path)]) == 0
    assert done == ["splash", "painted", "built", "shown", "link started", "animation", "running"]


async def _until_the_bar_says(bar: CaptureBar, wanted: str) -> None:
    """Wait for the text beside the light, delivering what the link's thread queued."""
    deadline = time.monotonic() + WAIT_S
    while bar._link_label.text() != wanted:
        assert time.monotonic() < deadline, f"the bar says {bar._link_label.text()!r}"
        QCoreApplication.processEvents()
        await asyncio.sleep(0.01)


async def test_insim_closed_is_amber_with_the_command_and_no_lfs_is_grey(
    qapp, window_in, monkeypatch
):
    """From the look for the LFS window to the light, with that look replaced by a stub."""
    with socket.socket() as taken:
        taken.bind(("127.0.0.1", 0))
        port = int(taken.getsockname()[1])
    # Nobody listens there (and it is not the port of a real LFS).
    CaptureSettings(insim_port=port).save()
    lfs_is_running = True
    monkeypatch.setattr(lfs_link, "lfs_window_present", lambda: lfs_is_running)
    window = window_in()
    window.show()
    bar = window._capture
    # Windows takes two seconds to refuse a local connection: do not wait for it.
    window._lfs_link._connect_timeout_s = 0.3
    window._lfs_link._retry_s = 0.05

    window.start_lfs_link()
    assert bar._link_label.text() == tr("Looking for LFS\u2026")

    await _until_the_bar_says(
        bar, tr("LFS is running, but InSim is closed: type /insim {port} in LFS").format(port=port)
    )
    assert f"background-color: {LED_WAITING_COLOR};" in bar._led.styleSheet()

    lfs_is_running = False  # LFS is closed
    await _until_the_bar_says(bar, tr("LFS is not running"))
    assert f"background-color: {LED_IDLE_COLOR};" in bar._led.styleSheet()

    assert window.close()
    assert _monitor_threads() == []


async def test_the_window_follows_lfs_and_lets_go_when_it_closes(qapp, window_in):
    lfs = FakeInSim(
        answer_isi=lambda req_i: [is_ver(req_i=req_i, version=b"0.8D")],
        on_tiny={
            TINY["TINY_SST"]: lambda req_i: [is_sta(req_i=req_i, track=b"BL1", view_plid=1)],
            TINY["TINY_NPL"]: lambda req_i: [is_npl(1, req_i=req_i, cname=b"XFG")],
        },
    )
    async with lfs:
        CaptureSettings(insim_port=lfs.port).save()  # the fake LFS, never a real one
        window = window_in()
        window.show()
        bar = window._capture

        window.start_lfs_link()

        await _until_the_bar_says(bar, "LFS 0.8D · BL1 · XFG · " + tr("inside view"))
        assert f"background-color: {LED_OK_COLOR};" in bar._led.styleSheet()
        conn = await lfs.connection(0)

        assert window.close()

        assert not window._lfs_link.running and _monitor_threads() == []
        await asyncio.wait_for(conn.closed.wait(), WAIT_S)
