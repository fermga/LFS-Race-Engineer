"""Central tab widget: the question pages, Dampers, Sectors, Stint, Workbook, Overlay, Observer.

Each tab is a self-contained ``QWidget`` that subscribes to the shared
:class:`SignalBus`; switching tabs has no side effects on lap loading or
signal routing.

The first tabs answer one question each (:mod:`.question_pages`): they
are what a driver opens. The Workbook tab (:class:`WorkbookTab`) is the
free canvas for whoever wants to choose the channels: it comes after
them. The Overlay and Observer tabs are not about recorded laps and stay
last: the first puts the live data over the game for the driver, the
second serves it as a web page for somebody who watches.
"""

from __future__ import annotations

from PySide6.QtWidgets import QTabWidget, QWidget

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
from .setup_page import SetupPage
from .stint_tab import StintTab
from .workbook_tab import WorkbookTab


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
        self.charts = WorkbookTab(loader, signals, self)
        self.stint = StintTab(loader, signals, self)
        self.sectors = SectorsTab(loader, signals, self)
        self.dampers = DampersTab(loader, signals, self)
        self.live = LiveTab(runner, signals, self)
        self.observer = ObserverTab(runner, signals, self)
        # The laps of the selection, loaded once for all the question pages.
        self.lap_set = LapSet(loader, signals, self)
        self.pages: dict[str, QuestionPage] = {}
        for spec in PAGES:
            page = QuestionPage(spec, self.lap_set, signals, self)
            self.pages[spec.key] = page
            self.addTab(page, tr(spec.title))
        # What to change in the set-up, from the same laps.
        self.setup = SetupPage(self.lap_set, signals, self)
        self.addTab(self.setup, tr("Set-up"))
        self.addTab(self.dampers, tr("Dampers"))
        self.addTab(self.sectors, tr("Sectors"))
        self.addTab(self.stint, tr("Stint"))
        self.addTab(self.charts, tr("Workbook"))
        self.addTab(self.live, tr("Overlay"))
        self.addTab(self.observer, tr("Observer"))
        self.setDocumentMode(True)
        self.setMovable(False)


__all__ = ["CenterTabs"]
