"""Analysis tabs and permanent shortcuts to the workbook and the two live views.

Each tab is a self-contained ``QWidget`` that subscribes to the shared
:class:`SignalBus`; switching tabs has no side effects on lap loading or
signal routing.

Only analysis topics occupy the local tab bar. All twelve widgets stay
in the same stack so switching workspaces preserves the selection, zoom,
unsaved edits and the state of the two independent live tools.
"""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QIcon, QPixmap
from PySide6.QtWidgets import (
    QButtonGroup,
    QFrame,
    QHBoxLayout,
    QPushButton,
    QTabBar,
    QTabWidget,
    QWidget,
)

from ...app.capture_runner import CaptureRunner
from ..i18n import tr
from ..models import LapLoader
from ..models.lap_set import LapSet
from ..signals import SignalBus
from .dampers_tab import DampersTab
from .live_tab import LiveTab
from .observer_tab import ObserverTab
from .question_page import QuestionPage
from .question_pages import PAGES
from .sectors_tab import SectorsTab
from .stint_tab import StintTab
from .workbook_tab import WorkbookTab

# Small, single-colour line drawings. The text is always present, including
# on installations without an SVG image handler.
_ANALYSIS = "M3 3v18h18 M6 15l4-6 4 3 6-9"
_CHANNELS = "M3 6h4m4 0h10M3 12h10m4 0h4M3 18h4m4 0h10 M7 4h4v4H7z M13 10h4v4h-4z M7 16h4v4H7z"
_OVERLAY = "M3 4h18v13H3z M8 21h8 M12 17v4 M6 8h5v4H6z M15 13h3"
_OBSERVER = "M2 12Q12 -3 22 12Q12 27 2 12z M15 12a3 3 0 1 1-6 0 3 3 0 1 1 6 0"


def _icon(path: str) -> QIcon:
    pixmap = QPixmap()
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" width="48" height="48" viewBox="0 0 24 24">'
        '<path fill="none" stroke="#bdd5e9" stroke-width="1.8" stroke-linejoin="round" '
        f'stroke-linecap="round" d="{path}"/></svg>'
    )
    return QIcon(pixmap) if pixmap.loadFromData(svg.encode(), "SVG") else QIcon()


class CenterTabs(QTabWidget):
    """The analysis tabs and the overlay tab in a single central widget.

    ``runner`` is the capture runner of the capture bar: the Overlay tab
    reads the live snapshot of the capture it runs.
    """

    def __init__(
        self,
        loader: LapLoader,
        signals: SignalBus,
        runner: CaptureRunner,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        # A fixed reference belongs to comparisons, never to the stint totals.
        self.lap_set = LapSet(loader, signals, self)
        stint_laps = LapSet(loader, signals, self, compare=False)
        self.charts = WorkbookTab(loader, signals, self, selection=self.lap_set)
        self.stint = StintTab(loader, signals, self, selection=stint_laps)
        self.sectors = SectorsTab(loader, signals, self, selection=stint_laps)
        self.dampers = DampersTab(loader, signals, self)
        self.live = LiveTab(runner, signals, self)
        self.observer = ObserverTab(runner, signals, self)
        self.observer.set_radar_config(*self.live.radar_config())
        self.live.radar_config_changed.connect(self.observer.set_radar_config)
        self.live.spectator_camera.toggled.connect(self.observer.set_camera_overlay)
        self.observer.camera_closed.connect(self.live.spectator_camera.setChecked)
        self.pages: dict[str, QuestionPage] = {}
        for spec in PAGES:
            page = QuestionPage(spec, self.lap_set, signals, self)
            page.study_changed.connect(self._sync_study)
            page.corner_changed.connect(self._sync_corner)
            self.pages[spec.key] = page
            self.addTab(page, tr(spec.title))
            if spec.key == "summary":
                self.addTab(self.sectors, tr("Sectors"))
                self.addTab(self.stint, tr("Stint"))
        self.addTab(self.dampers, tr("Dampers"))
        self.addTab(self.charts, tr("Telemetry channels"))
        self.addTab(self.live, tr("Overlay"))
        self.addTab(self.observer, tr("Observer"))
        self.setDocumentMode(True)
        self.setMovable(False)
        self._last_topic = self.currentIndex()
        self._topic_count = self.indexOf(self.charts)
        # A hidden tab is still selectable through setCurrentWidget. Keeping
        # the indices also preserves callers that restore a page by index.
        for index in range(self._topic_count, self.count()):
            self.setTabVisible(index, False)
        self.tabBar().setExpanding(True)
        self.tabBar().setDrawBase(False)
        # Timing, driving and chassis. Keep every topic a single click away.
        for key in ("brakes", "tyres"):
            divider = QFrame(self.tabBar())
            divider.setFixedSize(1, 17)
            divider.setStyleSheet("background: #526579; border: 0;")
            divider.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
            index = self.indexOf(self.pages[key])
            self.tabBar().setTabButton(index, QTabBar.ButtonPosition.LeftSide, divider)
        self.tabBar().setStyleSheet("""
            QTabBar::tab {
                background: #161d25; color: #b6c2ce;
                border: 0; border-bottom: 3px solid #293440;
                padding: 8px 8px 7px; font-weight: 600;
            }
            QTabBar::tab:hover { color: white; background: #212d3a; }
            QTabBar::tab:selected {
                color: #a5deff; background: #183044; border-bottom-color: #52baff;
            }
        """)
        self.navigation = QWidget(self)
        self.navigation.setStyleSheet("""
            QPushButton {
                padding: 8px 12px; color: #c4cfda; font-weight: 600;
                border: 1px solid #344352; border-radius: 5px; background: #202a35;
            }
            QPushButton[secondary="true"] {
                background: transparent; color: #a4b1bf; border-color: transparent;
                font-weight: 400; padding: 8px 6px;
            }
            QPushButton:hover { background: #2b3b4c; color: white; }
            QPushButton:checked { color: #d6f1ff; background: #183e5c; border-color: #52baff; }
            QPushButton:focus { border-color: white; }
        """)
        row = QHBoxLayout(self.navigation)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(5)
        self._modes = QButtonGroup(self)
        for index, icon in (
            (0, _ANALYSIS),
            (self.indexOf(self.live), _OVERLAY),
            (self.indexOf(self.observer), _OBSERVER),
            (self.indexOf(self.charts), _CHANNELS),
        ):
            if index in (self.indexOf(self.live), self.indexOf(self.charts)):
                divider = QFrame(self.navigation)
                divider.setFixedSize(1, 24)
                divider.setStyleSheet("background: #465566;")
                row.addSpacing(6)
                row.addWidget(divider)
                row.addSpacing(6)
            title = self.tabText(index) if index else tr("Analysis")
            button = QPushButton(_icon(icon), title, self.navigation)
            if index == self.indexOf(self.charts):
                button.setProperty("secondary", True)
            button.setCheckable(True)
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            self._modes.addButton(button, index)
            row.addWidget(button)
        self._modes.idClicked.connect(self._switch_mode)
        self.currentChanged.connect(self._sync_mode)
        self._sync_mode(self.currentIndex())

    def _sync_study(self, study) -> None:
        for page in self.pages.values():
            page.follow_study(study)

    def _sync_corner(self, focus) -> None:
        for page in self.pages.values():
            if page is not self.sender():
                page.follow_corner(focus)

    def _switch_mode(self, index: int) -> None:
        self.setCurrentIndex(index if index else self._last_topic)

    def _sync_mode(self, index: int) -> None:
        in_analysis = index < self._topic_count
        if in_analysis:
            self._last_topic = index
        self.tabBar().setVisible(in_analysis)
        self._modes.button(0 if in_analysis else index).setChecked(True)


__all__ = ["CenterTabs"]
