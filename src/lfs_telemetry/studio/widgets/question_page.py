"""An analysis page for the selected laps.

The tab names the subject. The page starts with the lap and axis controls,
then shows a row of figures and graphs with a line on how to read each.
The page definitions are :class:`PageSpec` instances in :mod:`.question_pages`.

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

from PySide6.QtCore import QRect, QSignalBlocker, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QIcon, QPixmap
from PySide6.QtWidgets import (
    QButtonGroup,
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMenu,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from ...telemetry import LapTelemetry
from ...telemetry.corner_report import corner_values
from ...telemetry.corners import Corner, corners_of
from ...telemetry.lap_kpis import Kpi
from .. import theme
from ..charts import LapLegend, MultiChannelChart, XYScatterPanel, lap_display_names
from ..charts.lap_arrays import LapArrayCache
from ..charts.wheel_grid import WheelGridChart
from ..i18n import tr
from ..models.captures_model import REFERENCE_MARK
from ..models.lap_set import LapSet
from ..signals import SignalBus
from ..theme import trace_color
from ._analysis_values import LapReading, comparison, reading_sample
from ._chart_export import add_chart_exports, add_table_exports
from ._corner_metrics import corner_change, corner_labels
from ._delta_strip import DeltaStrip
from ._format import signed
from ._info_button import InfoButton
from ._metric_help import metric_help
from ._section_marker import SectionMarker
from ._tiles import TileRow
from ._type import tabular_font
from .capture_bar import ElidedLabel
from .corner_table import CornerTable

LOG = logging.getLogger(__name__)

GRAPH = "graph"
WHEELS = "wheels"
XY = "xy"
CORNERS = "corners"

#: Shown either side of a corner when the user asks to see it, in metres.
CORNER_MARGIN_M = 100.0

#: Height of the strip of the delta to the reference lap.
_DELTA_HEIGHT = 118
#: Least height of a section, by kind.
_MIN_HEIGHT = {GRAPH: 150, WHEELS: 300, XY: 360, CORNERS: 0}


def _show_cursor_value(label: QLabel, text: str) -> None:
    """Keep the header layout steady as values change. Grow for extra digits."""
    if label.text() == text:
        return
    label.setText(text)
    needed = label.sizeHint().expandedTo(label.minimumSize())
    if needed != label.maximumSize():
        label.setFixedSize(needed)


def _release_cursor_value(label: QLabel) -> None:
    label.setMinimumSize(0, 0)
    label.setMaximumSize(16_777_215, 16_777_215)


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
class ChartGroup:
    """A shortcut to related sections, in the same order as the full page."""

    title: str
    sections: tuple[int, ...]


@dataclass(frozen=True, slots=True)
class PageSpec:
    """The tab title and the figures and sections shown on the page."""

    key: str
    title: str
    tiles: tuple[Tile, ...]
    sections: tuple[Section, ...]
    groups: tuple[ChartGroup, ...] = ()


class _ChartReading(QLabel):
    """Give longer cursor readings their own row before a user enters the chart."""

    def __init__(self, frame: QFrame, stack: QVBoxLayout, heading: QHBoxLayout):
        super().__init__(frame)
        self._stack = stack
        self._heading = heading
        self._slot = heading.count()
        self._below = False

    def fit(self, width: int, channels: tuple[str, ...], comparing: bool) -> None:
        # Keep room for signs, units and the second lap. Do not query or
        # rescan telemetry on resize, or move plots as the numbers change.
        metrics = self.fontMetrics()
        sample = reading_sample(channels, comparing)
        span = metrics.horizontalAdvance(sample)
        available = max(1, width - 18)
        below = span + self._heading.minimumSize().width() + 12 > available
        if below != self._below:
            self._below = below
            if below:
                self._heading.removeWidget(self)
                self._heading.insertStretch(self._slot, 1)
                self._stack.insertWidget(1, self)
            else:
                self._stack.removeWidget(self)
                self._heading.takeAt(self._slot)
                self._heading.insertWidget(self._slot, self, 1)
        self.setWordWrap(below and span > available)
        # Rich text rounds each line independently. Reserve its leading and
        # fractional pixels up front, including extra wraps on narrow screens.
        height = max(metrics.lineSpacing(), metrics.height()) + 2
        if self.wordWrap():
            bounds = metrics.boundingRect(
                QRect(0, 0, available, 16_777_215), int(Qt.TextFlag.TextWordWrap), sample
            )
            height = max(2 * height, bounds.height() + 4)
        self.setMinimumHeight(height)


class QuestionPage(QWidget):
    """The widget of one :class:`PageSpec`."""

    study_changed = Signal(object)
    corner_focused = Signal(float, float)
    corner_reset = Signal()
    corner_changed = Signal(object)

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
        # A file keeps its identity when another lap with the same name is
        # added or dropped. Only laps created in memory rely on their slot.
        self._study: Path | int | None = None
        self._built = False
        self._study_dirty = False
        self._stale = True
        # Everything with an x-axis of the lap, the delta strip first.
        self._charts: list[MultiChannelChart | WheelGridChart] = []
        self._clouds: list[XYScatterPanel] = []
        self._tables: list[CornerTable] = []
        self._delta: MultiChannelChart | None = None
        self._samples = LapArrayCache()
        self._readings: list[tuple[_ChartReading, tuple[str, ...]]] = []
        self._cursor: float | None = None
        self._frames: list[QFrame] = []
        self._corners: list[Corner] = []
        self._focused_corner: tuple[float, float, float] | None = None
        self._corner_pending = False

        outer = QVBoxLayout(self)
        outer.setContentsMargins(6, 6, 6, 6)
        outer.setSpacing(4)

        self._head = QHBoxLayout()
        self._head.setSpacing(5)
        head = QHBoxLayout()
        head.setSpacing(8)
        self._head.addLayout(head, 1)
        self._jump = QPushButton(tr("Go to chart"), self)
        self._jump.setMenu(QMenu(self._jump))
        self._jump.setEnabled(False)
        head.addWidget(self._jump)
        # Which lap the others are measured against, and whether the user
        # fixed it or it is just the first of the selection.
        self._reference_lbl = ElidedLabel(parent=self)
        theme.set_style(self._reference_lbl, "color: @blue; font-weight: 600;")
        self._reference_lbl.setTextFormat(Qt.TextFormat.PlainText)
        self._reference_lbl.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self._reference_lbl.set_hint(
            tr(
                "The lap the others are compared with. To fix one for this car and "
                "track, right-click a lap in the Captures panel."
            )
        )
        head.addWidget(self._reference_lbl, 1)
        head = self._tools = QHBoxLayout()
        head.setSpacing(8)
        self._head.addLayout(head, 1)
        head.addWidget(QLabel(tr("Lap:"), self))
        self._lap_combo = QComboBox(self)
        self._lap_combo.setMinimumWidth(150)
        self._lap_combo.setMaximumWidth(260)
        self._lap_combo.setSizeAdjustPolicy(
            QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon
        )
        self._lap_combo.setToolTip(tr("The lap the figures describe."))
        self._lap_combo.currentIndexChanged.connect(self._on_study_chosen)
        head.addWidget(self._lap_combo, 1)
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
        outer.addLayout(self._head)

        self._tiles = TileRow(self)
        for tile in spec.tiles:
            self._tiles.add_tile(tile.key, tr(tile.title), metric_help(tile.title))
        outer.addWidget(self._tiles)
        self._corner_tiles = TileRow(self)
        self._corner_tiles.hide()
        self._corner_labels = corner_labels(spec.key)
        outer.addWidget(self._corner_tiles)

        self._legend = LapLegend(self)
        legend_row = QHBoxLayout()
        legend_row.addWidget(self._legend, 1)
        self._position = QLabel(self)
        self._position.setFont(tabular_font(self._position.font()))
        theme.set_style(self._position, "color: @accent; font-weight: 600; font-size: 10pt;")
        legend_row.addWidget(self._position)
        self._delta_actions = QWidget(self)
        self._delta_actions.hide()
        legend_row.addWidget(self._delta_actions)
        outer.addLayout(legend_row)

        # Filled when the page is first shown.
        self._body = QVBoxLayout()
        self._body.setContentsMargins(0, 0, 0, 0)
        self._body.setSpacing(4)
        outer.addLayout(self._body, 1)
        self._empty = QLabel(tr("Select a lap in the Captures panel."), self)
        self._empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
        theme.set_style(self._empty, "color: @soft; padding: 24px;")
        self._body.addWidget(self._empty, 1)

        theme.on_skin_change(self._apply_skin)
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
        for index, lap in enumerate(self._laps):
            if (lap.source_path or index) == self._study:
                return lap
        return self._laps[1] if len(self._laps) > 1 else self._laps[0]

    def study_path(self) -> Path | None:
        """The file of :meth:`study_lap`, also before the page is shown or its laps are read."""
        paths = [path for path in self._lap_set.paths if path not in self._lap_set.failed]
        chosen = [path for path in paths if path == self._study]
        return next(iter(chosen or paths[1:] or paths), None)

    def reset_zoom(self) -> None:
        """Show the whole lap on every graph of the page."""
        self._clear_corner()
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
        elif self._study_dirty:
            self._show_study()
        self._study_dirty = False
        if self._corner_pending:
            self._apply_corner()

    def _build(self) -> None:
        """Create the delta strip and the sections (once, at the first show)."""
        self._built = True
        for key, (title, help_text) in self._corner_labels.items():
            self._corner_tiles.add_tile(key, title, help_text)
        kind = self._signals.x_axis_kind()

        self._delta_box = DeltaStrip(self, height=_DELTA_HEIGHT, axis_kind=kind)
        self._delta = delta = self._delta_box.chart
        actions = QHBoxLayout(self._delta_actions)
        actions.setContentsMargins(0, 0, 0, 0)
        self._delta_value = QLabel(self._delta_actions)
        self._delta_value.setFont(tabular_font(self._delta_value.font()))
        theme.set_style(self._delta_value, "color: @ink; font-weight: 700; font-size:10pt;")
        actions.addWidget(self._delta_value)
        self._reset_delta_value()
        actions.addWidget(
            InfoButton(
                tr("Δt vs ref [s]"),
                tr(
                    "At this distance, a positive value means time lost to the reference lap. A negative value means time gained."
                ),
            )
        )
        add_table_exports(
            actions,
            tr("Δt vs ref [s]"),
            delta,
            delta.visible_delta_frame,
            self._lap_set.laps,
            with_reference=True,
        )
        self._wire(delta)
        self._build_filters()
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
            frame = self._section_frame(section, host, kind)
            self._frames.append(frame)
            column.addWidget(frame, 1)
            action = self._jump.menu().addAction(tr(section.title))
            action.triggered.connect(lambda _checked=False, target=frame: self._jump_to(target))
        scroll.setWidget(host)
        self._scroll = scroll
        self._body.addWidget(scroll, 1)
        scroll.hide()
        self._charts.insert(0, delta)

    def _build_filters(self) -> None:
        self._filters = QWidget(self)
        theme.set_style(
            self._filters,
            """
            QPushButton {
                padding: 4px 9px; color: @soft; background: @panel;
                border: 1px solid @line; border-radius: 4px; font-weight: 500;
            }
            QPushButton:checked { color: @hit; background: @active; border-color: @accent; }
            QPushButton:hover { background: @strip; color: @ink; }
            QPushButton:disabled { color: @soft; }
            QPushButton:focus { border-color: @accent; }
        """,
        )
        self._filter_layout = QHBoxLayout(self._filters)
        self._filter_layout.setContentsMargins(0, 0, 0, 0)
        self._filter_layout.setSpacing(4)
        row = self._group_row = QHBoxLayout()
        row.setSpacing(4)
        self._filter_layout.addLayout(row, 1)
        self._groups = QButtonGroup(self)
        labels = [tr("All charts"), *(tr(group.title) for group in self.spec.groups)]
        for index, label in enumerate(labels):
            button = QPushButton(label, self._filters)
            button.setCheckable(True)
            button.setChecked(index == 0)
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            self._groups.addButton(button, index)
            row.addWidget(button)
        self._groups.idClicked.connect(self._select_group)
        row.addStretch(1)
        row = self._zoom_row = QHBoxLayout()
        row.setSpacing(4)
        row.addStretch(1)
        self._filter_layout.addLayout(row)
        self._delta_btn = QPushButton(tr("Δ time"), self._filters)
        self._delta_btn.setToolTip(tr("Show or hide the time difference graph."))
        self._delta_btn.setCheckable(True)
        self._delta_btn.setChecked(True)
        self._delta_btn.toggled.connect(self._show_delta)
        row.addWidget(self._delta_btn)
        self._previous = QPushButton("‹", self._filters)
        self._next = QPushButton("›", self._filters)
        self._corner_pick = QComboBox(self._filters)
        self._corner_pick.setPlaceholderText(tr("Manual zoom"))
        self._corner_pick.currentIndexChanged.connect(self._pick_corner)
        self._corner_pick.setMinimumWidth(132)
        for arrow, label, step in (
            (self._previous, tr("Previous corner"), -1),
            (self._next, tr("Next corner"), 1),
        ):
            arrow.setAccessibleName(label)
            arrow.setToolTip(label)
            arrow.setFixedWidth(28)
            arrow.clicked.connect(
                lambda _checked=False, offset=step: self._corner_pick.setCurrentIndex(
                    max(0, self._corner_pick.currentIndex()) + offset
                )
            )
        row.addWidget(self._previous)
        row.addWidget(self._corner_pick)
        row.addWidget(self._next)
        self._body.addWidget(self._filters)
        self._filters.hide()

    def _select_group(self, index: int) -> None:
        """Only change visibility. Keep the same plots, lap selection, zoom and exports."""
        selected = self.spec.groups[index - 1].sections if index else range(len(self._frames))
        for i, frame in enumerate(self._frames):
            frame.setVisible(i in selected)
        self._scroll.verticalScrollBar().setValue(0)
        self._update_corner_tiles()
        self._show_delta()

    def _has_lap_axis(self) -> bool:
        return any(
            not frame.isHidden() and section.kind != XY
            for frame, section in zip(self._frames, self.spec.sections, strict=True)
        )

    def _jump_to(self, frame: QFrame) -> None:
        if frame.isHidden():
            self._groups.button(0).click()
        host = self._scroll.widget()
        layout = host.layout() if host else None
        if layout is not None:
            layout.activate()
        self._scroll.verticalScrollBar().setValue(frame.y())

    def _section_frame(self, section: Section, parent: QWidget, kind: str) -> QFrame:
        frame = QFrame(parent)
        frame.setObjectName("questionSection")
        box = QVBoxLayout(frame)
        box.setContentsMargins(6, 4, 6, 4)
        box.setSpacing(2)
        caption = QHBoxLayout()
        caption.setSpacing(8)
        caption.addWidget(SectionMarker(len(self._frames) + 1, frame))
        title = QLabel(tr(section.title), frame)
        title.setObjectName("sectionHeading")
        title.setWordWrap(False)
        box.addLayout(caption)

        body: MultiChannelChart | WheelGridChart | XYScatterPanel
        if section.kind == CORNERS:
            table = CornerTable(frame)
            caption.addWidget(title)
            caption.addWidget(InfoButton(title.text(), table.explanation, table.example))
            how = QLabel(tr(section.how), frame)
            theme.set_style(how, "color: @soft;")
            how.setWordWrap(True)
            caption.addWidget(how, 1)
            table.corner_chosen.connect(self._show_corner)
            self._tables.append(table)
            box.addWidget(table)
            return frame
        if section.kind == WHEELS:
            grid = WheelGridChart(section.channels[0], frame, analysis=True)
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
            chart = MultiChannelChart(frame, analysis=True)
            chart.set_delta_visible(False)
            chart.set_x_title_visible(False)
            chart.set_overlay_mode(section.overlay)
            chart.set_normalize(section.normalize)
            chart.set_channels(list(section.channels))
            chart.set_axis_kind(kind)
            self._wire(chart)
            self._charts.append(chart)
            body = chart
        caption.addWidget(title)
        caption.addWidget(InfoButton(title.text(), tr(section.how)))
        if isinstance(body, MultiChannelChart | WheelGridChart):
            reading = _ChartReading(frame, box, caption)
            reading.setTextFormat(Qt.TextFormat.RichText)
            theme.set_style(reading, "color: @ink; font-size: 10pt; font-weight: 600;")
            reading.setAlignment(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignRight)
            reading.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
            reading.setFont(tabular_font(reading.font()))
            caption.addWidget(reading, 1)
            channels = (
                tuple(body.columns()) if isinstance(body, WheelGridChart) else section.channels
            )
            self._readings.append((reading, channels))
        else:
            caption.addStretch(1)
        add_chart_exports(caption, title.text(), body, self._lap_set, self._signals)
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

    def _on_laps_changed(self, laps: list) -> None:
        if self._focused_corner is not None:
            self.follow_corner(None)
        self._stale = True
        if self.isVisible():
            self._refresh()
        elif self._laps and not {id(lap) for lap in self._laps}.issubset(map(id, laps)):
            # A hidden page may not be visited again. Release old data now
            # so the workspace's LRU remains the only cache of closed laps.
            # Keep the widgets, zoom and study choice for the next show.
            self._laps = []
            self._samples.clear()
            for panel in (*self._charts, *self._clouds):
                panel.set_laps([])

    def _refresh(self) -> None:
        """Bring the legend, the figures and the graphs in line with the laps."""
        self._stale = False
        self._samples.clear()
        self._clear_readings()
        laps = self._laps = self._lap_set.laps()
        self._fill_lap_combo()
        self._update_reference_label()
        if not self._built:
            self._show_study()
            return
        has_laps = bool(laps)
        self._jump.setEnabled(has_laps)
        self._empty.setVisible(not has_laps)
        self._scroll.setVisible(has_laps)
        self._filters.setVisible(has_laps and bool(self.spec.groups))
        for panel in (*self._charts, *self._clouds):
            # One graph that fails does not blank the page.
            try:
                panel.set_laps(laps)
            except Exception:
                LOG.exception("a graph of page %r could not be updated", self.spec.key)
        self._shade_corners()
        self._show_study()
        self._show_delta()

    def _apply_skin(self) -> None:
        QTimer.singleShot(0, self, self._fit_delta)
        for index in range(self._lap_combo.count()):
            marker = QPixmap(10, 10)
            marker.fill(QColor(trace_color(index)))
            self._lap_combo.setItemIcon(index, QIcon(marker))
        if self._cursor is not None:
            self._on_cursor_moved(self._cursor)

    def _fill_lap_combo(self) -> None:
        names = lap_display_names(self._laps)
        combo = self._lap_combo
        with QSignalBlocker(combo):
            combo.clear()
            for index, name in enumerate(names):
                marker = QPixmap(10, 10)
                marker.fill(QColor(trace_color(index)))
                combo.addItem(QIcon(marker), f"L{index + 1} · {name}" if len(names) > 3 else name)
        combo.setEnabled(len(names) > 1)

    def _show_study(self) -> None:
        """Keep all readings in sync without rebuilding the list on a focus change."""
        study = self.study_lap()
        if study is not None:
            index = next(i for i, lap in enumerate(self._laps) if lap is study)
            with QSignalBlocker(self._lap_combo):
                self._lap_combo.setCurrentIndex(index)
        self._sync_legend()
        self._update_tiles()
        self._fill_tables()
        if self._cursor is not None:
            self._read_cursor(self._cursor)

    def _sync_legend(self) -> None:
        shared = len(self._laps) > 1 and any(
            (chart.chart("FL") if isinstance(chart, WheelGridChart) else chart).has_lap_lines()
            for chart in self.charts()
            if chart.isVisible()
        )
        multi_delta = len(self._laps) > 2 and self._delta is not None and self._delta.isVisible()
        self._legend.set_laps(
            self._laps, focus=self._lap_combo.currentIndex(), styles=shared or multi_delta
        )

    def reference_text(self) -> str:
        """What the header says of the reference lap ("" with fewer than two laps)."""
        return self._reference_lbl.text()

    def _update_reference_label(self) -> None:
        if len(self._laps) < 2:
            self._reference_lbl.setText("")
            return
        name = self._lap_combo.itemText(0)
        fixed = self._signals.reference_lap()
        source = self._laps[0].source_path
        is_fixed = fixed is not None and source is not None and Path(source) == Path(fixed)
        text = tr("Reference: {lap}").format(lap=name)
        self._reference_lbl.setText(f"{REFERENCE_MARK} {text}" if is_fixed else text)

    def _on_study_chosen(self, index: int) -> None:
        if 0 <= index < len(self._laps):
            self._study = self._laps[index].source_path or index
            self._show_study()
            self.study_changed.emit(self._study)

    def follow_study(self, study: Path | int | None) -> None:
        """Retain the same selected lap across topics without building hidden plots."""
        if self._study == study:
            return
        self._study = study
        if self.isVisible():
            self._show_study()
        else:
            self._study_dirty = True

    # ------------------------------------------------------------------
    # The corners of the track
    # ------------------------------------------------------------------

    def corner_tables(self) -> list[CornerTable]:
        """The tables of corners of the page (empty until it is first shown)."""
        return list(self._tables)

    def _shade_corners(self) -> None:
        """Shade and number the corners of the track on every graph of the page."""
        bands: list[tuple[float, float, str]] = []
        self._corners = []
        if self._laps:
            try:
                found = corners_of(self._laps[0])
            except Exception:
                LOG.exception("the corners of the track could not be worked out")
                found = []
            self._corners = found
            bands = [(corner.start_m, corner.end_m, str(corner.number)) for corner in found]
        self._corner_pick.blockSignals(True)
        self._corner_pick.clear()
        self._corner_pick.addItem(tr("Whole lap"))
        for corner in self._corners:
            self._corner_pick.addItem(tr("Corner {n}").format(n=corner.number))
        self._corner_pick.blockSignals(False)
        self._set_corner_index(0)
        for chart in self._charts:
            chart.set_bands(bands)

    def _fill_tables(self) -> None:
        if not self._tables:
            return
        lap = self.study_lap()
        reference = self._laps[0] if lap is not None and self._laps[0] is not lap else None
        for table in self._tables:
            try:
                # On custom layouts each driven line can yield a different apex.
                table.set_laps(lap, reference, corners=self._corners)
            except Exception:
                LOG.exception("the table of corners of page %r could not be filled", self.spec.key)
                table.set_laps(None, None)

    def _show_corner(self, start_m: float, apex_m: float, end_m: float) -> None:
        """The user clicked a corner: every graph shows it, the cursor goes to its apex."""
        if self._signals.x_axis_kind() != "distance":
            return  # a corner is a place on the lap, not a time
        self.follow_corner((start_m, apex_m, end_m))
        self.corner_changed.emit(self._focused_corner)
        self.corner_focused.emit(start_m, end_m)
        self._signals.cursor_moved.emit(float(apex_m))

    def _set_corner_index(self, index: int) -> None:
        self._corner_pick.blockSignals(True)
        self._corner_pick.setCurrentIndex(index)
        self._corner_pick.blockSignals(False)
        self._previous.setEnabled(index > 1)
        self._next.setEnabled(index < len(self._corners))

    def corner_number(self) -> int | None:
        """The corner of the track the page is zoomed on, if it is on one."""
        if not self._built or self._focused_corner is None:
            return None
        index = self._corner_pick.currentIndex() - 1
        return self._corners[index].number if 0 <= index < len(self._corners) else None

    def open_corner(self, number: int) -> bool:
        """Zoom on a corner by its number, as a click on it does. ``False`` if it is not there."""
        for index, corner in enumerate(self._corners, 1):
            if corner.number == number:
                self._pick_corner(index)
                return self.corner_number() == number
        return False

    def _pick_corner(self, index: int) -> None:
        if index == 0:
            self.reset_zoom()
        elif 0 < index <= len(self._corners):
            corner = self._corners[index - 1]
            self._show_corner(corner.start_m, corner.apex_m, corner.end_m)

    def follow_corner(self, focus: tuple[float, float, float] | None) -> None:
        """Apply a shared corner on demand, leaving unopened pages unbuilt."""
        self._focused_corner = focus
        self._corner_pending = True
        if self.isVisible() and self._built:
            self._apply_corner()

    def _apply_corner(self) -> None:
        self._corner_pending = False
        if self._focused_corner is None:
            self.reset_zoom()
            return
        start_m, apex_m, end_m = self._focused_corner
        index = next((i for i, c in enumerate(self._corners, 1) if c.apex_m == apex_m), -1)
        self._set_corner_index(index)
        for chart in self._charts:
            chart.set_x_range(start_m - CORNER_MARGIN_M, end_m + CORNER_MARGIN_M)
        self._update_corner_tiles()

    def _clear_corner(self, *, manual: bool = False) -> None:
        self._tiles.show()
        self._corner_tiles.hide()
        if self._built:
            self._set_corner_index(-1 if manual else 0)
        if self._focused_corner is not None:
            self._focused_corner = None
            self.corner_changed.emit(None)
            if not manual and self.isVisible():
                self.corner_reset.emit()

    def _update_tiles(self) -> None:
        self._update_corner_tiles()
        lap = self.study_lap()
        if lap is None:
            self._tiles.clear_values()
            return
        reference = self._laps[0] if self._laps[0] is not lap else None
        for tile in self.spec.tiles:
            change = ""
            context = ""
            try:
                figure = tile.figure(lap)
                note = tile.note(lap) if tile.note is not None else ""
                if reference is not None:
                    against = tile.figure(reference)
                    if against.value is not None:
                        context = note
                        note = tr("ref {value}").format(value=against.text())
                        if tile.key == "hottest" and tile.note:
                            note = f"{note} {tile.note(reference)}"
                        change = comparison(figure, against)
            except Exception:
                LOG.exception(
                    "figure %r of page %r could not be worked out", tile.key, self.spec.key
                )
                figure, note = Kpi(None), ""
            self._tiles.tile(tile.key).set_value(
                figure.text(""), note, change=change, timed=tile.key == "lap", context=context
            )

    def _update_corner_tiles(self) -> None:
        """A corner limits the figures as well as the zoom, except on the full-lap G-G view."""
        if not self._built or not self._corner_labels:
            return
        index = self._corner_pick.currentIndex() - 1
        lap = self.study_lap()
        scoped = (
            self._focused_corner is not None
            and 0 <= index < len(self._corners)
            and self._has_lap_axis()
        )
        self._tiles.setVisible(not scoped)
        self._corner_tiles.setVisible(scoped)
        if not scoped or lap is None:
            return

        def figures(source: LapTelemetry) -> dict[str, Kpi]:
            try:
                return corner_values(self.spec.key, source, self._corners, index)
            except (TypeError, ValueError, IndexError, KeyError):
                LOG.exception("Could not read corner %s for %s", index, self.spec.key)
                return {}

        values = figures(lap)
        ref = figures(self._laps[0]) if lap is not self._laps[0] else {}
        for key in self._corner_labels:
            value = values.get(key, Kpi(None))
            other = ref.get(key, Kpi(None))
            note = tr("ref {value}").format(value=other.text()) if other.text("") else ""
            self._corner_tiles.tile(key).set_value(
                value.text(""), note, change=corner_change(key, value, other), timed=key == "time"
            )

    # ------------------------------------------------------------------
    # One x-axis for the whole page
    # ------------------------------------------------------------------

    def _on_zoomed(self, source: object, lo: float, hi: float) -> None:
        self._clear_corner(manual=True)
        for chart in self._charts:
            if chart is not source:
                chart.set_x_range(lo, hi)

    def _on_zoom_reset(self, source: object) -> None:
        self._clear_corner()
        for chart in self._charts:
            if chart is not source:
                chart.reset_zoom()

    def _on_axis_chosen(self, index: int) -> None:
        kind = self._axis_combo.itemData(index) or "distance"
        self._signals.set_x_axis_kind(kind)

    def _on_axis_changed(self, kind: str) -> None:
        self._clear_readings()
        self._clear_corner()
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
        has_axis = self._has_lap_axis()
        self._position.setVisible(has_axis)
        corners = has_axis and bool(self._corners) and self._signals.x_axis_kind() == "distance"
        for control in (self._corner_pick, self._previous, self._next):
            control.setVisible(corners)
        available = has_axis and self._delta.has_delta()
        self._delta_btn.setVisible(available)
        self._delta_box.setVisible(available and self._delta_btn.isChecked())
        self._delta_actions.setVisible(not self._delta_box.isHidden())
        self._sync_legend()
        # A filter change or a restored delta strip can reveal a chart
        # while the shared cursor is stationary (e.g. at a chosen apex).
        if self._cursor is not None:
            self._on_cursor_moved(self._cursor)
        QTimer.singleShot(0, self, self._fit_delta)

    def _fit_delta(self) -> None:
        """Give the controls their room, and the delta strip the width of the graphs under it."""
        self._fit_controls()
        graphs = [c for c in self.charts() if isinstance(c, MultiChannelChart) and c.isVisible()]
        if self._delta is not None and self._delta_box.isVisible() and graphs:
            self._delta_box.line_up_with(graphs[0])

    def _fit_controls(self) -> None:
        """Reserve room once per layout change, independently of cursor motion."""
        width = self.contentsRect().width() - 12
        direction = QHBoxLayout.Direction
        room = width - self._jump.sizeHint().width() - self._tools.sizeHint().width() - 16
        split = room < min(270, self._reference_lbl.sizeHint().width())
        self._head.setDirection(direction.TopToBottom if split else direction.LeftToRight)
        if not self._built:
            return
        need = self._group_row.sizeHint().width() + self._zoom_row.sizeHint().width() + 6
        self._filter_layout.setDirection(
            direction.TopToBottom if need > width else direction.LeftToRight
        )
        comparing = len(self._laps) > 1
        for label, channels in self._readings:
            label.fit(self._scroll.viewport().width(), channels, comparing)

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
        self._read_cursor(x)

    def _reset_delta_value(self) -> None:
        self._delta_value.setText(tr("Δ ref [s]"))

    def _clear_readings(self) -> None:
        self._cursor = None
        self._position.clear()
        _release_cursor_value(self._position)
        for label, _ in self._readings:
            label.clear()
        if self._built:
            self._reset_delta_value()
            _release_cursor_value(self._delta_value)

    def _read_cursor(self, x: float) -> None:
        lap = self.study_lap()
        if lap is None or not self._built:
            return
        self._cursor = x
        if not self._position.isVisible():
            return  # the full-lap scatter view has no lap axis
        kind = self._signals.x_axis_kind()
        _show_cursor_value(self._position, f"{x:.0f} m" if kind == "distance" else f"{x:.2f} s")
        current = LapReading(self._samples, lap, kind, x)
        reference = None
        if lap is not self._laps[0]:
            reference = LapReading(self._samples, self._laps[0], kind, x)
        for label, columns in self._readings:
            if label.isVisible():
                label.setText(current.section(columns, reference))
        if self._delta is not None and self._delta_box.isVisible():
            index = self._lap_combo.currentIndex()
            dt = self._delta.delta_at(index, x)
            if dt is None:
                _show_cursor_value(self._delta_value, tr("Δ ref [s]"))
            else:
                dt = round(dt, 3) or 0.0
                skin = theme.current_skin()
                colour = skin.good if dt < 0 else skin.bad if dt > 0 else skin.ink
                _show_cursor_value(
                    self._delta_value, f'Δ <span style="color:{colour}">{signed(dt, 3)} s</span>'
                )

    def _on_cursor_left(self) -> None:
        if self._cursor is not None:
            self._clear_readings()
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
    "ChartGroup",
    "PageSpec",
    "QuestionPage",
    "Section",
    "Tile",
]
