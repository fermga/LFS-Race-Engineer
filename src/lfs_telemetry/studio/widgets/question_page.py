"""A page that answers one question about the laps.

The workbook asks the user to know which channels to put side by side.
A question page starts from what a driver or an engineer wants to know
("are the tyres working inside their grip?") and lays out what answers
it: a row of figures first, then the graphs, each with one line on how
to read it. What goes on a page is data (:class:`PageSpec`); the pages
themselves are in :mod:`.question_pages`.

A page shows the delta to the reference lap once, at the top; every
graph under it zooms and moves with the others and with the delta, and
shares the crosshair of the rest of Studio through the bus. The four
wheels of a quantity are drawn as four small graphs placed like the
wheels of the car (:class:`~lfs_telemetry.studio.charts.wheel_grid.WheelGridChart`).

Nothing is built until the page is first shown: a tab nobody opens costs
nothing at start-up.
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from PySide6.QtCore import QPoint, Qt, QTimer
from PySide6.QtWidgets import (
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from ...telemetry import LapTelemetry
from ...telemetry.corners import corners_of
from ...telemetry.lap_kpis import Kpi
from ..charts import LapLegend, MultiChannelChart, XYScatterPanel, lap_display_name
from ..charts.wheel_grid import WheelGridChart
from ..i18n import tr
from ..models.captures_model import REFERENCE_MARK
from ..models.lap_set import LapSet
from ..signals import SignalBus
from ..theme import MUTED_COLOR, PANEL_COLOR, SECONDARY_TEXT_COLOR, TEXT_COLOR
from ._tiles import TileRow
from .corner_table import CornerTable

LOG = logging.getLogger(__name__)

GRAPH = "graph"
WHEELS = "wheels"
XY = "xy"
CORNERS = "corners"

#: Shown either side of a corner when the user asks to see it, in metres.
CORNER_MARGIN_M = 100.0

#: Height of the strip of the delta to the reference lap.
_DELTA_HEIGHT = 140
#: Least height of a section, by kind.
_MIN_HEIGHT = {GRAPH: 150, WHEELS: 300, XY: 360, CORNERS: 0}


@dataclass(frozen=True, slots=True)
class Section:
    """One graph of a page.

    ``channels`` are the columns of a ``GRAPH``, the family of a
    ``WHEELS`` grid (one name, the wheel written as ``*``) or the x and y
    columns of an ``XY`` cloud; a ``CORNERS`` table has none. ``title``
    and ``how`` are English texts
    marked for translation where the page is declared.
    """

    title: str
    how: str
    kind: str
    channels: tuple[str, ...]
    overlay: bool = True
    normalize: bool = False


@dataclass(frozen=True, slots=True)
class Tile:
    """One figure of a page: what it is called and how it is worked out.

    ``note`` gives the small print under the value (which wheel, which
    way) from the lap; without it the note is the value of the reference
    lap, when another lap is the one being read.
    """

    key: str
    title: str
    figure: Callable[[LapTelemetry], Kpi]
    note: Callable[[LapTelemetry], str] | None = None


@dataclass(frozen=True, slots=True)
class PageSpec:
    """What a page is called, the question it answers and what it shows."""

    key: str
    title: str
    question: str
    tiles: tuple[Tile, ...]
    sections: tuple[Section, ...]


class QuestionPage(QWidget):
    """The widget of one :class:`PageSpec`."""

    def __init__(
        self,
        spec: PageSpec,
        laps: LapSet,
        signals: SignalBus,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.spec = spec
        # The page asks the set for its laps whenever it brings itself up
        # to date (and keeps the set alive while it listens to it).
        self._lap_set = laps
        self._signals = signals
        self._laps: list[LapTelemetry] = []
        # The lap the figures describe, by name, so that it survives a lap
        # being added to or dropped from the selection.
        self._study: str | None = None
        self._built = False
        self._stale = True
        # Everything with an x-axis of the lap, the delta strip first.
        self._charts: list[MultiChannelChart | WheelGridChart] = []
        self._clouds: list[XYScatterPanel] = []
        self._tables: list[CornerTable] = []
        self._delta: MultiChannelChart | None = None

        outer = QVBoxLayout(self)
        outer.setContentsMargins(6, 6, 6, 6)
        outer.setSpacing(4)

        head = QHBoxLayout()
        head.setSpacing(8)
        question = QLabel(tr(spec.question), self)
        question.setStyleSheet(f"color: {TEXT_COLOR}; font-size: 11pt; font-weight: 600;")
        head.addWidget(question, 1)
        # Which lap the others are measured against, and whether the user
        # fixed it or it is just the first of the selection.
        self._reference_lbl = QLabel("", self)
        self._reference_lbl.setStyleSheet(f"color: {SECONDARY_TEXT_COLOR};")
        self._reference_lbl.setToolTip(
            tr(
                "The lap the others are compared with. To fix one for this car and "
                "track, right-click a lap in the Captures panel."
            )
        )
        head.addWidget(self._reference_lbl)
        head.addWidget(QLabel(tr("Lap:"), self))
        self._lap_combo = QComboBox(self)
        self._lap_combo.setMinimumWidth(160)
        self._lap_combo.setToolTip(tr("The lap the figures describe."))
        self._lap_combo.currentIndexChanged.connect(self._on_study_chosen)
        head.addWidget(self._lap_combo)
        head.addWidget(QLabel(tr("X-axis: "), self))
        self._axis_combo = QComboBox(self)
        self._axis_combo.addItem(tr("Distance"), "distance")
        self._axis_combo.addItem(tr("Time"), "time")
        self._axis_combo.setCurrentIndex(self._axis_combo.findData(signals.x_axis_kind()))
        self._axis_combo.currentIndexChanged.connect(self._on_axis_chosen)
        head.addWidget(self._axis_combo)
        self._reset_btn = QPushButton(tr("Reset zoom"), self)
        self._reset_btn.clicked.connect(self.reset_zoom)
        head.addWidget(self._reset_btn)
        outer.addLayout(head)

        self._tiles = TileRow(self)
        for tile in spec.tiles:
            self._tiles.add_tile(tile.key, tr(tile.title))
        outer.addWidget(self._tiles)

        self._legend = LapLegend(self)
        outer.addWidget(self._legend)

        # Filled when the page is first shown.
        self._body = QVBoxLayout()
        self._body.setContentsMargins(0, 0, 0, 0)
        self._body.setSpacing(4)
        outer.addLayout(self._body, 1)
        self._empty = QLabel(tr("Select a lap in the Captures panel."), self)
        self._empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._empty.setStyleSheet(f"color: {MUTED_COLOR}; padding: 24px;")
        self._body.addWidget(self._empty, 1)

        laps.changed.connect(self._on_laps_changed)
        signals.x_axis_changed.connect(self._on_axis_changed)
        signals.cursor_moved.connect(self._on_cursor_moved)
        signals.cursor_left.connect(self._on_cursor_left)

    # ------------------------------------------------------------------
    # What the page shows (read by the tests and by the exports)
    # ------------------------------------------------------------------

    def charts(self) -> list[MultiChannelChart | WheelGridChart]:
        """The graphs of the page that have an x-axis of the lap, top to bottom."""
        return [chart for chart in self._charts if chart is not self._delta]

    def delta_chart(self) -> MultiChannelChart | None:
        return self._delta

    def tile_texts(self) -> dict[str, tuple[str, str]]:
        """``{key: (value, note)}`` of the figures as shown."""
        return {
            tile.key: (
                self._tiles.tile(tile.key).value_text(),
                self._tiles.tile(tile.key).note_text(),
            )
            for tile in self.spec.tiles
        }

    def study_lap(self) -> LapTelemetry | None:
        """The lap the figures describe: the one chosen, else the first compared one."""
        if not self._laps:
            return None
        names = [lap_display_name(lap, index) for index, lap in enumerate(self._laps)]
        if self._study in names:
            return self._laps[names.index(self._study)]
        return self._laps[1] if len(self._laps) > 1 else self._laps[0]

    def reset_zoom(self) -> None:
        """Show the whole lap on every graph of the page."""
        for chart in self._charts:
            chart.reset_zoom()

    # ------------------------------------------------------------------
    # Building
    # ------------------------------------------------------------------

    def showEvent(self, event) -> None:
        super().showEvent(event)
        if not self._built:
            self._build()
        if self._stale:
            self._refresh()

    def _build(self) -> None:
        """Create the delta strip and the sections (once, at the first show)."""
        self._built = True
        kind = self._signals.x_axis_kind()

        # In a box of its own, whose margins make its plot as wide as
        # those of the graphs under it (see ``_fit_delta``).
        self._delta_box = QWidget(self)
        self._delta_row = QHBoxLayout(self._delta_box)
        self._delta_row.setContentsMargins(0, 0, 0, 0)
        delta = MultiChannelChart(self._delta_box)
        delta.set_x_title_visible(False)
        delta.set_axis_kind(kind)
        self._delta_row.addWidget(delta)
        self._delta_box.setFixedHeight(_DELTA_HEIGHT)
        self._delta_box.hide()
        self._delta = delta
        self._wire(delta)
        self._body.addWidget(self._delta_box)

        scroll = QScrollArea(self)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOn)
        host = QWidget(scroll)
        column = QVBoxLayout(host)
        column.setContentsMargins(0, 0, 0, 0)
        column.setSpacing(8)
        for section in self.spec.sections:
            column.addWidget(self._section_frame(section, host, kind))
        column.addStretch(1)
        scroll.setWidget(host)
        self._scroll = scroll
        self._body.addWidget(scroll, 1)
        scroll.hide()
        self._charts.insert(0, delta)

    def _section_frame(self, section: Section, parent: QWidget, kind: str) -> QFrame:
        frame = QFrame(parent)
        frame.setObjectName("questionSection")
        frame.setStyleSheet(
            f"#questionSection {{ background-color: {PANEL_COLOR}; border-radius: 3px; }}"
        )
        box = QVBoxLayout(frame)
        box.setContentsMargins(6, 4, 6, 4)
        box.setSpacing(2)
        caption = QHBoxLayout()
        caption.setSpacing(10)
        title = QLabel(tr(section.title), frame)
        title.setStyleSheet(f"color: {TEXT_COLOR}; font-weight: 600;")
        caption.addWidget(title)
        how = QLabel(tr(section.how), frame)
        how.setStyleSheet(f"color: {SECONDARY_TEXT_COLOR};")
        how.setWordWrap(True)
        caption.addWidget(how, 1)
        box.addLayout(caption)

        body: QWidget
        if section.kind == CORNERS:
            table = CornerTable(frame)
            table.corner_chosen.connect(self._show_corner)
            self._tables.append(table)
            box.addWidget(table)
            return frame
        if section.kind == WHEELS:
            grid = WheelGridChart(section.channels[0], frame)
            grid.set_axis_kind(kind)
            self._wire(grid)
            self._charts.append(grid)
            body = grid
        elif section.kind == XY:
            cloud = XYScatterPanel(frame)
            cloud.set_channels(list(section.channels))
            self._clouds.append(cloud)
            body = cloud
        else:
            chart = MultiChannelChart(frame)
            chart.set_delta_visible(False)
            chart.set_x_title_visible(False)
            chart.set_overlay_mode(section.overlay)
            chart.set_normalize(section.normalize)
            chart.set_channels(list(section.channels))
            chart.set_axis_kind(kind)
            self._wire(chart)
            self._charts.append(chart)
            body = chart
        body.setMinimumHeight(max(body.minimumHeight(), _MIN_HEIGHT[section.kind]))
        box.addWidget(body, 1)
        return frame

    def _wire(self, chart: MultiChannelChart | WheelGridChart) -> None:
        chart.cursor_moved.connect(self._signals.cursor_moved)
        chart.cursor_left.connect(self._on_chart_cursor_left)
        chart.x_range_changed.connect(
            lambda lo, hi, source=chart: self._on_zoomed(source, float(lo), float(hi))
        )
        chart.zoom_reset.connect(lambda source=chart: self._on_zoom_reset(source))

    # ------------------------------------------------------------------
    # Laps
    # ------------------------------------------------------------------

    def _on_laps_changed(self, _laps: list) -> None:
        self._stale = True
        if self.isVisible():
            self._refresh()

    def _refresh(self) -> None:
        """Bring the legend, the figures and the graphs in line with the laps."""
        self._stale = False
        laps = self._laps = self._lap_set.laps()
        self._legend.set_laps(laps)
        self._fill_lap_combo()
        self._update_reference_label()
        self._update_tiles()
        if not self._built:
            return
        has_laps = bool(laps)
        self._empty.setVisible(not has_laps)
        self._scroll.setVisible(has_laps)
        for panel in (*self._charts, *self._clouds):
            # One graph that fails does not blank the page.
            try:
                panel.set_laps(laps)
            except Exception:
                LOG.exception("a graph of page %r could not be updated", self.spec.key)
        self._shade_corners()
        self._fill_tables()
        self._show_delta()

    def _fill_lap_combo(self) -> None:
        names = [lap_display_name(lap, index) for index, lap in enumerate(self._laps)]
        study = self.study_lap()
        combo = self._lap_combo
        combo.blockSignals(True)
        try:
            combo.clear()
            combo.addItems(names)
            if study is not None:
                combo.setCurrentIndex(next(i for i, lap in enumerate(self._laps) if lap is study))
        finally:
            combo.blockSignals(False)
        combo.setEnabled(len(names) > 1)

    def reference_text(self) -> str:
        """What the header says of the reference lap ("" with fewer than two laps)."""
        return self._reference_lbl.text()

    def _update_reference_label(self) -> None:
        if len(self._laps) < 2:
            self._reference_lbl.setText("")
            return
        name = lap_display_name(self._laps[0], 0)
        fixed = self._signals.reference_lap()
        source = self._laps[0].source_path
        is_fixed = fixed is not None and source is not None and Path(source) == Path(fixed)
        text = tr("Reference: {lap}").format(lap=name)
        self._reference_lbl.setText(f"{REFERENCE_MARK} {text}" if is_fixed else text)

    def _on_study_chosen(self, index: int) -> None:
        if 0 <= index < len(self._laps):
            self._study = lap_display_name(self._laps[index], index)
            self._update_tiles()
            self._fill_tables()

    # ------------------------------------------------------------------
    # The corners of the track
    # ------------------------------------------------------------------

    def corner_tables(self) -> list[CornerTable]:
        """The tables of corners of the page (empty until it is first shown)."""
        return list(self._tables)

    def _shade_corners(self) -> None:
        """Shade and number the corners of the track on every graph of the page."""
        bands: list[tuple[float, float, str]] = []
        if self._laps:
            try:
                found = corners_of(self._laps[0])
            except Exception:
                LOG.exception("the corners of the track could not be worked out")
                found = []
            bands = [(corner.start_m, corner.end_m, str(corner.number)) for corner in found]
        for chart in self._charts:
            chart.set_bands(bands)

    def _fill_tables(self) -> None:
        if not self._tables:
            return
        lap = self.study_lap()
        reference = self._laps[0] if lap is not None and self._laps[0] is not lap else None
        for table in self._tables:
            try:
                table.set_laps(lap, reference)
            except Exception:
                LOG.exception("the table of corners of page %r could not be filled", self.spec.key)
                table.set_laps(None, None)

    def _show_corner(self, start_m: float, apex_m: float, end_m: float) -> None:
        """The user clicked a corner: every graph shows it, the cursor goes to its apex."""
        if self._signals.x_axis_kind() != "distance":
            return  # a corner is a place on the lap, not a time
        for chart in self._charts:
            chart.set_x_range(start_m - CORNER_MARGIN_M, end_m + CORNER_MARGIN_M)
        self._signals.cursor_moved.emit(float(apex_m))

    def _update_tiles(self) -> None:
        lap = self.study_lap()
        if lap is None:
            self._tiles.clear_values()
            return
        reference = self._laps[0] if self._laps[0] is not lap else None
        for tile in self.spec.tiles:
            try:
                figure = tile.figure(lap)
                note = tile.note(lap) if tile.note is not None else ""
                if not note and reference is not None:
                    against = tile.figure(reference)
                    if against.value is not None:
                        note = tr("ref {value}").format(value=against.text())
            except Exception:
                LOG.exception(
                    "figure %r of page %r could not be worked out", tile.key, self.spec.key
                )
                figure, note = Kpi(None), ""
            self._tiles.tile(tile.key).set_value(figure.text(""), note)

    # ------------------------------------------------------------------
    # One x-axis for the whole page
    # ------------------------------------------------------------------

    def _on_zoomed(self, source: object, lo: float, hi: float) -> None:
        for chart in self._charts:
            if chart is not source:
                chart.set_x_range(lo, hi)

    def _on_zoom_reset(self, source: object) -> None:
        for chart in self._charts:
            if chart is not source:
                chart.reset_zoom()

    def _on_axis_chosen(self, index: int) -> None:
        kind = self._axis_combo.itemData(index) or "distance"
        self._signals.set_x_axis_kind(kind)

    def _on_axis_changed(self, kind: str) -> None:
        self._axis_combo.blockSignals(True)
        try:
            self._axis_combo.setCurrentIndex(self._axis_combo.findData(kind))
        finally:
            self._axis_combo.blockSignals(False)
        for chart in self._charts:
            chart.set_axis_kind(kind)
        self._show_delta()

    def _show_delta(self) -> None:
        """Show the delta strip when there is a delta: two laps, by distance."""
        if self._delta is None:
            return
        self._delta_box.setVisible(bool(self._laps) and self._delta.has_delta())
        QTimer.singleShot(0, self, self._fit_delta)

    def _fit_delta(self) -> None:
        """Make the delta strip's plot as wide as the graphs under it.

        The graphs sit inside a frame, a margin and a scroll bar whose
        widths depend on the style: measured, not assumed, so that one
        crosshair is one straight line from the strip down the page.
        """
        graphs = [c for c in self.charts() if isinstance(c, MultiChannelChart) and c.isVisible()]
        if self._delta is None or not self._delta_box.isVisible() or not graphs:
            return
        reference = graphs[0]
        left = reference.mapTo(self, QPoint(0, 0)).x() - self._delta_box.x()
        right = self._delta_box.width() - left - reference.width()
        margins = self._delta_row.contentsMargins()
        if (margins.left(), margins.right()) != (max(left, 0), max(right, 0)):
            self._delta_row.setContentsMargins(max(left, 0), 0, max(right, 0), 0)

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        QTimer.singleShot(0, self, self._fit_delta)

    # ------------------------------------------------------------------
    # The crosshair
    # ------------------------------------------------------------------

    def _on_cursor_moved(self, x: float) -> None:
        if not self.isVisible():
            return  # a hidden page would only burn time: this comes at 60 Hz
        for chart in self._charts:
            if chart.isVisible():
                chart.set_cursor_x(x)

    def _on_cursor_left(self) -> None:
        for chart in self._charts:
            chart.hide_cursor()

    def _on_chart_cursor_left(self) -> None:
        """A graph says the pointer left it: only told on when it left them all."""
        if any(chart.underMouse() for chart in self._charts):
            return
        self._signals.cursor_left.emit()


__all__ = [
    "CORNERS",
    "GRAPH",
    "WHEELS",
    "XY",
    "PageSpec",
    "QuestionPage",
    "Section",
    "Tile",
]
