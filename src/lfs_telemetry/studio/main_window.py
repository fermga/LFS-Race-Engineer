"""Studio main window: dockable layout around the central tabs.

Layout philosophy mirrors MoTeC i2 / AIM RaceStudio:

* The lap list opens from the left. The map and elevation share the right.
  Pinning keeps the same browser and selection in a dock.
* Channels (the channel picker of the active workbook card) docks left.
* The capture bar is a fixed strip under the menu bar, above the docks and
  the tabs: the button that starts and stops a capture and the light of
  the link to LFS (:class:`CaptureBar`, fed by :class:`LfsLink`). The text
  of the capture goes to the Capture log dock, hidden until asked for.
* The central widget is :class:`CenterTabs`. Its workspace switcher
  lives on the capture bar, above the analysis tabs and the docks.
* Status bar shows the folder laps are saved in, which opens the folders of
  the workspace, the live cursor position in the current x-axis unit and
  transient messages from the signal bus.
"""

from __future__ import annotations

import contextlib
import json
import logging
from pathlib import Path

from PySide6.QtCore import QByteArray, QEvent, QSettings, Qt
from PySide6.QtGui import QAction, QKeyEvent, QKeySequence
from PySide6.QtWidgets import (
    QApplication,
    QDockWidget,
    QFileDialog,
    QLabel,
    QMainWindow,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QStatusBar,
    QStyle,
    QToolBar,
)

from ..app import crew_chief
from ..lfs_paths import KEY_LAST_WORKSPACE, settings_bool
from ..lfs_paths import settings as app_settings
from ..telemetry.lap_folders import raf_folder
from ..user_dirs import APP_NAME as APP
from . import i18n, theme
from .assistant import AssistantBridge
from .i18n import (
    LANGUAGE_NAMES,
    current_language,
    preferred_language,
    set_language,
    tr,
)
from .lfs_link import LfsLink
from .models import LapLoader
from .signals import SignalBus
from .widgets import (
    CaptureBar,
    CaptureLogPanel,
    CapturesDock,
    CenterTabs,
    ChannelsDock,
    TrackElevationDock,
    TrackMapDock,
)
from .widgets.assistant_bubble import RaceEngineer
from .widgets.capture_settings_dialog import CaptureSettings
from .widgets.lap_drawer import LapDrawer
from .widgets.personalization import PersonalizationMenu
from .widgets.studio_brand import install_brand, track_badge
from .workspace_state import WorkspaceState

LOG = logging.getLogger(__name__)

# Bump when the dock layout changes so users don't restore a stale
# (and possibly broken) geometry from a previous build.
_LAYOUT_VERSION = 7

# The laps selected in the captures panel, as a JSON list of absolute
# paths: what the next start selects again (see ``_restore_selection``).
KEY_SELECTED_LAPS = "session/selected_laps"
#: Whether the user wants the channel list while on the Workbook tab.
KEY_CHANNELS_PANEL = "window/channels_panel"


class MainWindow(QMainWindow):
    """The Studio shell."""

    #: The laps selected now, and those of the last session still to be
    #: selected again (see ``_restore_selection``).
    _selected_laps: list[Path]
    _pending_selection: list[Path]

    def __init__(self, workspace_root: Path) -> None:
        super().__init__()
        theme.install_studio_skin()
        self.setWindowTitle(APP)
        self.resize(1500, 900)

        # ----- Domain objects --------------------------------------
        self._workspace = WorkspaceState(workspace_root)
        self._signals = SignalBus(self)
        self._loader = LapLoader(self._workspace, max_workers=2, parent=self)

        # ----- Docks -----------------------------------------------
        self._captures_dock = QDockWidget(tr("Captures"), self)
        self._captures_dock.setObjectName("CapturesDock")
        self._captures = CapturesDock(self._workspace, self._signals, self._captures_dock)
        self._lap_drawer = LapDrawer(self, self._captures_dock, self._captures)
        self._captures_dock.setAllowedAreas(
            Qt.DockWidgetArea.LeftDockWidgetArea | Qt.DockWidgetArea.RightDockWidgetArea,
        )
        self.addDockWidget(Qt.DockWidgetArea.LeftDockWidgetArea, self._captures_dock)

        # The channel list belongs to the Workbook tab: it picks the
        # channels of the active card there, and nothing on the other
        # tabs. It is on screen only while that tab is (see
        # ``_sync_channels_dock``), which gives the other tabs its width.
        self._channels_dock = QDockWidget(tr("Channels"), self)
        self._channels_dock.setObjectName("ChannelsDock")
        self._channels = ChannelsDock(self._signals, self._channels_dock)
        self._channels_dock.setWidget(self._channels)
        self._channels_dock.setAllowedAreas(
            Qt.DockWidgetArea.LeftDockWidgetArea | Qt.DockWidgetArea.RightDockWidgetArea,
        )
        self.addDockWidget(Qt.DockWidgetArea.LeftDockWidgetArea, self._channels_dock)

        # Track-map dock (bottom; consumes cursor_moved).
        self._track_dock = QDockWidget(tr("Track map"), self)
        self._track_dock.setObjectName("TrackMapDock")
        self._track_map = TrackMapDock(self._loader, self._signals, self._track_dock)
        self._track_dock.setWidget(self._track_map)
        self._track_dock.setAllowedAreas(
            Qt.DockWidgetArea.LeftDockWidgetArea
            | Qt.DockWidgetArea.RightDockWidgetArea
            | Qt.DockWidgetArea.BottomDockWidgetArea,
        )
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, self._track_dock)

        # Track-elevation dock (tabbed with the top-down map so the two
        # 3D-related views share the same screen real-estate).
        self._elev_dock = QDockWidget(tr("Elevation"), self)
        self._elev_dock.setObjectName("TrackElevationDock")
        self._track_elev = TrackElevationDock(self._loader, self._signals, self._elev_dock)
        self._elev_dock.setWidget(self._track_elev)
        self._elev_dock.setAllowedAreas(
            Qt.DockWidgetArea.LeftDockWidgetArea
            | Qt.DockWidgetArea.RightDockWidgetArea
            | Qt.DockWidgetArea.BottomDockWidgetArea,
        )
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, self._elev_dock)
        self.tabifyDockWidget(self._track_dock, self._elev_dock)
        self._track_dock.raise_()

        # Capture log dock: what the capture prints. Hidden until the
        # user asks for it in the View menu.
        self._log_dock = QDockWidget(tr("Capture log"), self)
        self._log_dock.setObjectName("CaptureLogDock")
        self._capture_log = CaptureLogPanel(self._log_dock)
        self._log_dock.setWidget(self._capture_log)
        self._log_dock.setAllowedAreas(
            Qt.DockWidgetArea.LeftDockWidgetArea
            | Qt.DockWidgetArea.RightDockWidgetArea
            | Qt.DockWidgetArea.BottomDockWidgetArea,
        )
        self.addDockWidget(Qt.DockWidgetArea.BottomDockWidgetArea, self._log_dock)
        self._log_dock.hide()
        self._log_dock.visibilityChanged.connect(self._on_log_dock_visibility)

        # Capture bar: a fixed strip under the menu bar, above the docks
        # and the tabs, so the capture and the link to LFS are on show
        # whatever tab is open. A toolbar is what a main window puts there.
        self._capture = CaptureBar(
            self._workspace.workspace,
            self._signals,
            self,
            log=self._capture_log,
        )
        self._capture_toolbar = QToolBar(tr("Capture"), self)
        self._capture_toolbar.setObjectName("CaptureBar")
        self._capture_toolbar.setMovable(False)
        self._capture_toolbar.setFloatable(False)
        self._capture_toolbar.setAllowedAreas(Qt.ToolBarArea.TopToolBarArea)
        # Always on show: not offered in the menu of bars and panels that
        # a right click on a title bar opens.
        self._capture_toolbar.toggleViewAction().setVisible(False)
        self._capture_toolbar.addWidget(self._capture)
        self.addToolBar(Qt.ToolBarArea.TopToolBarArea, self._capture_toolbar)

        # Studio's own look at LFS, for the light of the capture bar. It
        # opens no connection until ``start_lfs_link``.
        self._lfs_link = LfsLink(
            self,
            host=self._capture.settings.insim_host,
            port=self._capture.settings.insim_port,
        )
        self._lfs_link.state_changed.connect(self._capture.set_link_state)
        self._capture.settings_changed.connect(self._on_capture_settings_changed)

        # Central area: the analysis tabs and the overlay (see CenterTabs).
        self._center = CenterTabs(
            self._loader,
            self._signals,
            self._capture.runner,
            self,
        )
        self._center.setMinimumWidth(480)
        for page in self._center.pages.values():
            page.study_changed.connect(self._track_map.follow_study)
            self._track_map.study_changed.connect(page.follow_study)
            page.corner_focused.connect(self._track_map.focus_corner)
            page.corner_reset.connect(self._track_map.fit_track)
        self._capture.add_lap_selector(self._lap_drawer.handle)
        self._capture.add_navigation(self._center.navigation)
        self._sync_crew_chief()
        self._charts = self._center.charts  # backwards-compat alias
        self._charts.attach_channels(self._channels)
        self.setCentralWidget(self._center)

        # What the user's own assistant is told of the window. It says
        # nothing until ``start_lfs_link``, nor without one connected.
        self._assistant = AssistantBridge(
            self._workspace,
            self._signals,
            self._captures,
            self._center,
            self._capture.runner,
            self,
        )
        self._engineer = RaceEngineer(self, self._assistant)
        # Its button lies over the corner of the log: the lines end before it.
        self._capture_log.setViewportMargins(0, 0, self._engineer.room.width(), 0)

        # The race dashboard (``widgets/race_dashboard_dock.py``) is not
        # in the window for now, by decision of the owner: the overlay
        # shows the same data over the game. The widget and its tests stay.

        # Whether the user wants the channel list while on the Workbook
        # tab (it can be closed there, and asked for again in View).
        self._channels_wanted = settings_bool(
            self._settings().value(KEY_CHANNELS_PANEL, True), True
        )
        self._syncing_channels = False
        self._center.currentChanged.connect(self._sync_channels_dock)
        self._channels_dock.visibilityChanged.connect(self._on_channels_visibility)

        # Constrain dock widths so the central chart area never gets
        # squeezed to nothing on first show — Qt's default dock layout
        # gives docks their sizeHint, which can starve a wide tree view.
        self._captures_dock.setMinimumWidth(220)
        self._channels_dock.setMinimumWidth(240)
        self.resizeDocks(
            [self._track_dock, self._channels_dock],
            [345, 320],
            Qt.Orientation.Horizontal,
        )
        self._track_dock.setMinimumHeight(220)
        self._track_dock.setMinimumWidth(220)

        # ----- Menus + actions ------------------------------------
        self._build_actions()

        # ----- Status bar -----------------------------------------
        self._status = QStatusBar(self)
        self.setStatusBar(self._status)
        self._lap_progress = QProgressBar(self)
        self._lap_progress.setFixedSize(168, self.fontMetrics().height())
        self._lap_progress.setAccessibleName(tr("Laps"))
        self._lap_progress.setFormat(tr("Laps") + "  %v / %m")
        self._lap_progress.hide()
        self._status.addPermanentWidget(self._lap_progress)
        self._center.lap_set.progress.connect(self._show_lap_progress)
        self._cursor_label = QLabel("", self)
        self._cursor_label.setMinimumWidth(220)
        self._status.addPermanentWidget(self._cursor_label)
        self._folders_button = QPushButton(self)
        self._folders_button.setIcon(
            self.style().standardIcon(QStyle.StandardPixmap.SP_DirOpenIcon)
        )
        self._folders_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self._folders_button.clicked.connect(self._action_lap_folders)
        self._status.addPermanentWidget(self._folders_button)
        # The corner is for the engineer's button. The window is resized by its frame.
        self._status.setSizeGripEnabled(False)
        self._status.addPermanentWidget(self._engineer.room)
        self._show_workspace()
        self._signals.cursor_moved.connect(self._on_cursor_moved)
        self._signals.cursor_left.connect(lambda: self._cursor_label.setText(""))
        self._signals.status_message.connect(self._status.showMessage)
        # The signal bus owns the x-axis kind. The Telemetry tab restored
        # the saved one before anything listened: announce it now that
        # every dock and tab does.
        self._signals.set_x_axis_kind(self._charts.axis_kind(), announce=True)
        # Streaming per-lap captures: when the capture subprocess writes
        # a new lap CSV mid-session, refresh the captures dock so the
        # user sees it appear without manual F5.
        self._signals.capture_lap_streamed.connect(self._captures.refresh)
        # Select the laps of the previous session again (the workbook tab
        # restores its own workbook, worksheet and x-axis).
        self._restore_selection()

        # Restore window geometry / dock state if available.
        self._restore_state()
        self._lap_drawer.restore()

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------

    def _set_full_screen(self, enabled: bool) -> None:
        # Keep the maximized bit and normal geometry for the return trip.
        state = self.windowState()
        flag = Qt.WindowState.WindowFullScreen
        self.setWindowState(state | flag if enabled else state & ~flag)

    def changeEvent(self, event: QEvent) -> None:
        super().changeEvent(event)
        if event.type() == QEvent.Type.WindowStateChange and hasattr(self, "_full_screen"):
            self._full_screen.setChecked(self.isFullScreen())
        # Back from another program, which may have been its installer.
        if event.type() == QEvent.Type.ActivationChange and hasattr(self, "_center"):
            self._sync_crew_chief()

    def keyPressEvent(self, event: QKeyEvent) -> None:
        # Let menus, dialogs and the lap drawer handle Escape first.
        if (
            self.isFullScreen()
            and event.key() == Qt.Key.Key_Escape
            and event.modifiers() == Qt.KeyboardModifier.NoModifier
            and not event.isAutoRepeat()
        ):
            self._set_full_screen(False)
            event.accept()
            return
        super().keyPressEvent(event)

    def start_lfs_link(self) -> None:
        """Start looking for LFS (the light of the capture bar) and telling the assistant.

        Not part of building the window: the launcher calls it once the
        window is on screen. A window built by a test, or by the
        self-test of the build, opens no connection to anything.
        """
        self._lfs_link.start()
        self._assistant.start()
        settings = self._capture.settings
        self._center.observer.set_insim_target(settings.insim_host, settings.insim_port)

    def _on_capture_settings_changed(self, settings: CaptureSettings) -> None:
        # The link looks where the capture will connect.
        self._lfs_link.set_target(settings.insim_host, settings.insim_port)
        self._center.observer.set_insim_target(settings.insim_host, settings.insim_port)
        self._sync_crew_chief()

    def _sync_crew_chief(self) -> None:
        """Its tab is there while captures are shared with a Crew Chief that is on this PC."""
        settings = self._capture.settings
        exe = crew_chief.find(settings.crew_chief_exe) if settings.share_crew_chief else None
        self._center.link_crew_chief(exe)

    def _on_log_dock_visibility(self, visible: bool) -> None:
        # Qt (seen with 6.12) leaves behind the tab bar it first made for a
        # group of tabbed panels: an unused copy, still on show, that stays
        # where the bottom edge of the window was. The status bar used to
        # cover it; a panel that opens at the bottom would show it drawn
        # across its corner. Stacked above its siblings, the panel covers it.
        if visible:
            self._log_dock.raise_()

    def closeEvent(self, event) -> None:
        # Offer to save unsaved workbook edits before we tear anything
        # down. ``flush_on_close`` returns False when the user cancels
        # *or* when they chose Save and the save did not happen (name
        # prompt dismissed, write error). Either way the close must be
        # refused here: an accepted event closes the window, loses the
        # edits and skips the shutdown below, leaving the capture
        # subprocess alive.
        if not self._charts.flush_on_close(event):
            event.ignore()
            return
        self._lap_drawer.dismiss()
        self._save_state()
        # Stop any in-progress capture so its CLI subprocess doesn't
        # outlive the Studio window (it holds the OutSim/OutGauge/InSim
        # UDP ports and keeps writing CSVs otherwise).
        with contextlib.suppress(Exception):
            if self._capture.runner.running:
                self._capture.runner.stop()
        self._capture.shutdown()
        self._assistant.stop()
        # The connection to LFS of the capture bar's light, and its thread.
        self._lfs_link.stop()
        # The captures dock reads old captures on a worker thread.
        self._captures.shutdown()
        self._loader.shutdown()
        # Widgets inside the window get no close event of their own (Qt only
        # sends it to the window being closed): stop their timers and
        # background work here.
        self._track_map.shutdown()
        self._track_elev.shutdown()
        self._center.live.shutdown()
        self._center.observer.shutdown()
        self._center.crew_chief.shutdown()
        # Frameless overlay modules are independent top-level windows
        # (no parent), so closing the main window doesn't propagate to
        # them and Qt keeps the process alive with the overlay frozen
        # on screen. Explicitly close every other top-level widget so
        # the app shuts down cleanly.
        if QApplication.instance() is not None:
            for w in list(QApplication.topLevelWidgets()):
                if w is not self and not w.isHidden():
                    w.close()
        super().closeEvent(event)

    # ------------------------------------------------------------------
    # Menus
    # ------------------------------------------------------------------

    def _build_actions(self) -> None:
        menubar = self.menuBar()
        install_brand(menubar)
        file_menu = menubar.addMenu(tr("&File"))

        open_act = QAction(tr("Open Workspace\u2026"), self)
        open_act.setShortcut(QKeySequence.StandardKey.Open)
        open_act.triggered.connect(self._action_open_workspace)
        self._captures.open_folder_requested.connect(open_act.trigger)
        file_menu.addAction(open_act)

        folders_act = QAction(tr("Lap folders…"), self)
        folders_act.setStatusTip(
            tr("See the folders laps are saved in, create others and move laps between them.")
        )
        folders_act.triggered.connect(self._action_lap_folders)
        self._captures.folders_requested.connect(self._action_lap_folders)
        file_menu.addAction(folders_act)

        # The captures dock owns the refresh action and its F5 shortcut;
        # a second action on the same key would make the shortcut ambiguous
        # and Qt would trigger neither.
        file_menu.addAction(self._captures.refresh_action)

        clear_cache_act = QAction(tr("Clear Lap Cache"), self)
        clear_cache_act.triggered.connect(self._action_clear_cache)
        file_menu.addAction(clear_cache_act)

        file_menu.addSeparator()

        raf_act = QAction(tr("Import RAF\u2026"), self)
        raf_act.setStatusTip(
            tr(
                "Convert an LFS RAF (Replay Analyser File) into per-lap "
                "CSVs inside the current workspace, ready for comparison.",
            ),
        )
        raf_act.triggered.connect(self._action_import_raf)
        file_menu.addAction(raf_act)

        file_menu.addSeparator()
        quit_act = QAction(tr("&Quit"), self)
        # Spelled out: the standard "Quit" key has no binding on Windows,
        # so the documented Ctrl+Q did nothing there.
        quit_act.setShortcut(QKeySequence("Ctrl+Q"))
        quit_act.triggered.connect(self.close)
        file_menu.addAction(quit_act)

        view_menu = menubar.addMenu(tr("&View"))
        self._full_screen = view_menu.addAction(tr("Full screen"))
        self._full_screen.setCheckable(True)
        self._full_screen.setShortcut(QKeySequence("F11"))
        self._full_screen.setAutoRepeat(False)
        self._full_screen.triggered.connect(self._set_full_screen)
        view_menu.addSeparator()
        view_menu.addAction(self._lap_drawer.open_action)
        view_menu.addAction(self._captures_dock.toggleViewAction())
        view_menu.addAction(self._channels_dock.toggleViewAction())
        view_menu.addAction(self._track_dock.toggleViewAction())
        view_menu.addAction(self._elev_dock.toggleViewAction())
        view_menu.addAction(self._log_dock.toggleViewAction())
        view_menu.addAction(self._engineer.show_action)
        view_menu.addSeparator()
        reset_act = QAction(tr("Reset Layout"), self)
        reset_act.triggered.connect(self._action_reset_layout)
        view_menu.addAction(reset_act)
        view_menu.addSeparator()
        lang_menu = view_menu.addMenu(tr("&Language"))
        self._lang_actions: dict[str, QAction] = {}
        current = preferred_language()
        for code, label in LANGUAGE_NAMES.items():
            act = QAction(label, self)
            act.setCheckable(True)
            act.setChecked(code == current)
            act.triggered.connect(
                lambda _checked, c=code: self._action_set_language(c),
            )
            lang_menu.addAction(act)
            self._lang_actions[code] = act

        self._personalization = PersonalizationMenu(menubar, track_badge(self))
        menubar.addMenu(self._personalization)

        configure_lfs_act = QAction(tr("Configure LFS\u2026"), self)
        configure_lfs_act.setStatusTip(
            tr("Set up OutSim, OutGauge and InSim automatically or follow the manual steps."),
        )
        configure_lfs_act.triggered.connect(self._action_configure_lfs)
        menubar.addAction(configure_lfs_act)

        help_menu = menubar.addMenu(tr("&Help"))
        help_menu.addAction(self._engineer.ask_action)
        help_menu.addSeparator()
        guide_act = QAction(tr("Channel guide\u2026"), self)
        guide_act.setShortcut("F1")
        guide_act.setStatusTip(
            tr(
                "Open the telemetry guide: what each channel measures "
                "and how to read it, in plain language.",
            ),
        )
        guide_act.triggered.connect(self._action_channel_guide)
        help_menu.addAction(guide_act)
        manual_act = QAction(tr("User manual\u2026"), self)
        manual_act.setShortcut("Shift+F1")
        manual_act.triggered.connect(self._action_user_manual)
        help_menu.addAction(manual_act)
        help_menu.addSeparator()
        about_act = QAction(tr("About"), self)
        about_act.triggered.connect(self._action_about)
        help_menu.addAction(about_act)

    # ------------------------------------------------------------------
    # Actions
    # ------------------------------------------------------------------

    def _action_open_workspace(self) -> None:
        path = QFileDialog.getExistingDirectory(
            QApplication.activeModalWidget() or self,
            tr("Choose workspace folder"),
            str(self._workspace.workspace),
        )
        if not path:
            return
        self.set_workspace(Path(path))

    def _action_lap_folders(self) -> None:
        from .widgets.lap_folders_dialog import LapFoldersDialog

        dlg = LapFoldersDialog(self._captures, self._signals, self)
        dlg.change_requested.connect(self._action_open_workspace)
        if dlg.exec():
            self._captures.show_folder(dlg.folder())
            self._lap_drawer.open_search()
        dlg.deleteLater()

    def _show_workspace(self) -> None:
        """Where laps are saved, always in sight. The whole path is in the tip."""
        path = str(self._workspace.workspace)
        button = self._folders_button
        shown = button.fontMetrics().elidedText(path, Qt.TextElideMode.ElideMiddle, 340)
        button.setText(tr("Workspace: {path}").format(path=shown).replace("&", "&&"))
        button.setToolTip(
            tr(
                "Laps are saved here, in folders by circuit, car and stint. Click to see "
                "the folders, move laps or choose another place."
            )
            + "\n"
            + path
        )

    def _action_clear_cache(self) -> None:
        from ..telemetry import lap_cache

        freed_mb = lap_cache.total_bytes() / (1024 * 1024)
        removed = lap_cache.clear()
        self._workspace.clear_cache()
        self._status.showMessage(
            tr("Lap cache cleared: {n} files, {mb:.0f} MB freed.").format(n=removed, mb=freed_mb),
            6000,
        )

    def _action_import_raf(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self,
            tr("Import RAF replay-analyser file"),
            str(self._workspace.workspace),
            tr("LFS RAF files (*.raf);;All files (*)"),
        )
        if not path:
            return
        raf_path = Path(path)
        try:
            out_dir = raf_folder(self._workspace.workspace, raf_path)
        except (OSError, ValueError):
            out_dir = self._workspace.workspace  # the import will say what is wrong with it
        # The conversion runs on a worker thread behind a progress dialog (a
        # 1 kHz lap takes a while); the job reports the outcome to the user
        # itself.
        from .widgets.raf_import_dialog import RafImportJob

        job = RafImportJob(raf_path, out_dir, self)
        job.imported.connect(lambda _paths: self._captures.refresh())
        job.start()

    def _action_reset_layout(self) -> None:
        self._lap_drawer.set_pinned(False)
        self.removeDockWidget(self._captures_dock)
        self.removeDockWidget(self._channels_dock)
        self.removeDockWidget(self._track_dock)
        self.removeDockWidget(self._elev_dock)
        self.removeDockWidget(self._log_dock)
        self.addDockWidget(Qt.DockWidgetArea.LeftDockWidgetArea, self._captures_dock)
        self.addDockWidget(Qt.DockWidgetArea.LeftDockWidgetArea, self._channels_dock)
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, self._track_dock)
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, self._elev_dock)
        self.tabifyDockWidget(self._track_dock, self._elev_dock)
        self._track_dock.raise_()
        self._captures_dock.hide()
        self._track_dock.show()
        self._elev_dock.show()
        # The capture log goes back under everything, and out of sight.
        self.addDockWidget(Qt.DockWidgetArea.BottomDockWidgetArea, self._log_dock)
        self._log_dock.hide()
        self._channels_wanted = True
        self._settings().setValue(KEY_CHANNELS_PANEL, True)
        self._sync_channels_dock()
        self.resizeDocks(
            [self._track_dock, self._channels_dock],
            [345, 320],
            Qt.Orientation.Horizontal,
        )

    def _action_about(self) -> None:
        from .widgets.about_dialog import AboutDialog

        dlg = AboutDialog(self, insim_port=self._capture.ports()["insim"])
        dlg.exec()
        dlg.deleteLater()

    def _action_configure_lfs(self) -> None:
        from .widgets.lfs_config_dialog import LfsConfigDialog

        dlg = LfsConfigDialog(self, capturing=lambda: self._capture.runner.running)
        dlg.update_settings(self._capture.settings)
        self._capture.settings_changed.connect(dlg.update_settings)
        dlg.settings_requested.connect(lambda: self._capture.open_settings(parent=dlg))
        dlg.set_link_state(self._lfs_link.state)
        self._lfs_link.state_changed.connect(dlg.set_link_state)
        dlg.exec()
        dlg.deleteLater()  # a child of the window would otherwise live as long as it

    def _action_set_language(self, code: str) -> None:
        """Save the language and offer to restart.

        The window is not retranslated in place: its texts were fixed
        when it was built, and a half-translated window is worse than
        waiting for the restart (``i18n.current_language`` keeps
        answering the language on screen until then).
        """
        set_language(code)
        for c, act in self._lang_actions.items():
            act.setChecked(c == code)
        if code == current_language():
            return  # back to the language on screen: nothing to restart
        answer = QMessageBox.question(
            self,
            tr("Language"),
            tr(
                "Language: {language}. The change takes effect the next time the "
                "application starts; until then the interface stays as it is."
                "\n\nRestart now?",
            ).format(language=LANGUAGE_NAMES[code]),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        # Closing goes through closeEvent, so an unsaved workbook is
        # offered for saving and a running capture is stopped; if the
        # user cancels that, the window stays and nothing is restarted.
        if answer == QMessageBox.StandardButton.Yes and self.close():
            i18n.restart_application()

    def _action_channel_guide(self) -> None:
        from .widgets.help_dialog import HelpDialog

        dlg = HelpDialog(self)
        dlg.exec()
        dlg.deleteLater()

    def _action_user_manual(self) -> None:
        from .widgets.manual_dialog import ManualDialog

        dlg = ManualDialog(self)
        dlg.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        dlg.show()

    # ------------------------------------------------------------------
    # Public
    # ------------------------------------------------------------------

    def set_workspace(self, path: Path) -> None:
        if path == self._workspace.workspace:
            self._captures.refresh()
            return
        self._workspace.workspace = path
        self._pending_selection = []
        self._workspace.clear_cache()
        self._captures.refresh()
        self._signals.workspace_changed.emit(path)
        self.setWindowTitle(f"{APP} — {path}")
        self._show_workspace()
        # Remember it: the next start opens the same folder.
        self._settings().setValue(KEY_LAST_WORKSPACE, str(path))

    def open_capture(self, path: Path) -> bool:
        """Select *path* in the captures list (used when a CSV is opened
        from the command line or by file association). Return whether the
        file was selected or is awaiting identification by the catalog."""
        # An explicit request wins over the selection of the last session.
        self._pending_selection = []
        path = Path(path)
        if self._captures.select_paths([path]):
            return True
        if self._captures.is_pending(path):
            self._pending_selection = [path]
            return True
        return False

    # ------------------------------------------------------------------
    # Cursor / axis
    # ------------------------------------------------------------------

    def _on_cursor_moved(self, x: float) -> None:
        unit = "m" if self._signals.x_axis_kind() == "distance" else "s"
        self._cursor_label.setText(f"x = {x:,.2f} {unit}")

    # ------------------------------------------------------------------
    # State persistence
    # ------------------------------------------------------------------

    def _settings(self) -> QSettings:
        return app_settings()

    def _save_state(self) -> None:
        s = self._settings()
        s.setValue("layoutVersion", _LAYOUT_VERSION)
        s.setValue("geometry", self.saveGeometry())
        s.setValue("windowState", self.saveState())
        s.setValue(KEY_LAST_WORKSPACE, str(self._workspace.workspace))
        # A click just before closing may still be waiting for its timer.
        # Save it without starting new loads while the window is closing.
        visible = self._captures.selected_paths()
        if visible == self._selected_laps and self._pending_selection:
            visible = self._pending_selection
        self._selected_laps = visible
        self._save_selection()

    # ------------------------------------------------------------------
    # The channel list goes with the Workbook tab
    # ------------------------------------------------------------------

    def _on_workbook_tab(self) -> bool:
        return self._center.currentWidget() is self._center.charts

    def _sync_channels_dock(self, *_args) -> None:
        """Show the channel list on the Workbook tab (if the user wants it), hide it elsewhere."""
        wanted = self._on_workbook_tab() and self._channels_wanted
        self._syncing_channels = True
        try:
            self._channels_dock.setVisible(wanted)
        finally:
            self._syncing_channels = False
        # Asking for it in the View menu only makes sense where it is used.
        self._channels_dock.toggleViewAction().setEnabled(self._on_workbook_tab())

    def _on_channels_visibility(self, visible: bool) -> None:
        """The user closed the list on the Workbook tab, or asked for it again: remember it."""
        if self._syncing_channels or not self._on_workbook_tab():
            return
        if not self.isVisible() or self.isMinimized():
            return  # the window going away is not the user closing the panel
        if visible != self._channels_wanted:
            self._channels_wanted = bool(visible)
            self._settings().setValue(KEY_CHANNELS_PANEL, self._channels_wanted)

    def _restore_state(self) -> None:
        s = self._settings()
        version = s.value("layoutVersion", 0, int)
        if version not in (6, _LAYOUT_VERSION):
            # Layout schema changed; ignore stale geometry/state.
            self._sync_channels_dock()
            return
        geom = s.value("geometry")
        state = s.value("windowState")
        if isinstance(geom, QByteArray) and not geom.isEmpty():
            self.restoreGeometry(geom)
        if isinstance(state, QByteArray) and not state.isEmpty():
            if version == _LAYOUT_VERSION:
                self.restoreState(state)
            else:
                # Qt can crash when moving and re-tabbing the map after restoring
                # the split docks of layout 6. Keep the new layout intact and
                # read only the capture log preference on an unshown window.
                probe = QMainWindow()
                log = QDockWidget(probe)
                log.setObjectName(self._log_dock.objectName())
                probe.addDockWidget(Qt.DockWidgetArea.BottomDockWidgetArea, log)
                log.hide()
                if probe.restoreState(state):
                    self._log_dock.setVisible(not log.isHidden())
        # Whatever the saved state says of it, the capture bar is on show.
        self._capture_toolbar.show()
        # ...and the channel list goes by the tab, not by how it was left.
        self._sync_channels_dock()

    # ------------------------------------------------------------------
    # Session: the laps selected
    # ------------------------------------------------------------------
    #
    # The workspace folder is remembered under ``KEY_LAST_WORKSPACE`` and
    # the workbook, its worksheet and the x-axis by the workbook tab. The
    # channel selection is the channel list of each workbook card, so it
    # comes back with the workbook. What is left is which laps were open.

    def _in_workspace(self, path: Path) -> bool:
        try:
            return path.resolve().is_relative_to(self._workspace.workspace.resolve())
        except (OSError, ValueError):
            return False

    def _saved_selection(self) -> list[Path]:
        """The laps selected when the window last closed.

        Only those that are still files of this workspace: a lap deleted
        since, or one of another folder, is not something to wait for.
        """
        raw = self._settings().value(KEY_SELECTED_LAPS, "", type=str)
        try:
            names = json.loads(str(raw)) if raw else []
        except ValueError:
            LOG.warning("the saved lap selection is not readable: %r", raw)
            return []
        if not isinstance(names, list):
            return []
        paths = [Path(name) for name in names if isinstance(name, str) and name]
        return [path for path in paths if self._in_workspace(path) and path.is_file()]

    def _save_selection(self) -> None:
        names = [str(path) for path in self._selected_laps]
        self._settings().setValue(KEY_SELECTED_LAPS, json.dumps(names))

    def _restore_selection(self) -> None:
        """Select the laps of the previous session and keep track from now on.

        The saved laps are selected now. If the captures panel does not
        list all of them yet (its list is still being filled), they are
        selected again after indexing or a refresh. Stop as soon as the user
        selects something, opens a capture or changes workspace.
        """
        self._selected_laps = []
        self._pending_selection = self._saved_selection()
        self._restoring_selection = False
        self._signals.laps_selected.connect(self._on_laps_selected)
        self._signals.captures_refreshed.connect(self._on_captures_refreshed)
        self._captures.indexing_finished.connect(self._on_captures_refreshed)
        self._signals.workspace_changed.connect(self._on_workspace_changed)
        if self._select_pending() >= len(self._pending_selection):
            self._pending_selection = []  # all there: nothing left to wait for

    def _select_pending(self) -> int:
        """Select the laps still to restore; return how many were found."""
        if not self._pending_selection:
            return 0
        self._restoring_selection = True
        try:
            return self._captures.select_paths(self._pending_selection)
        finally:
            self._restoring_selection = False

    def _on_captures_refreshed(self) -> None:
        if not self._pending_selection:
            return
        # Honour a recent click even if its debounce timer has not fired.
        self._captures.flush_selection()
        found = self._select_pending()
        if found >= len(self._pending_selection) or not self._captures.is_indexing():
            self._pending_selection = []

    def _show_lap_progress(self, remaining: int, total: int) -> None:
        if not remaining or not self._center.lap_set.grouped:
            self._lap_progress.hide()
            return
        self._lap_progress.setRange(0, total)
        self._lap_progress.setValue(total - remaining)
        self._lap_progress.show()

    def _on_laps_selected(self, paths: list[Path]) -> None:
        self._selected_laps = [Path(path) for path in paths]
        if self._restoring_selection:
            return  # our own doing: the saved selection is what it was
        self._pending_selection = []
        self._save_selection()

    def _on_workspace_changed(self, _path: Path) -> None:
        # The laps of the previous folder are not in this one.
        self._pending_selection = []
        self._selected_laps = []
        self._save_selection()


__all__ = ["KEY_SELECTED_LAPS", "MainWindow"]
