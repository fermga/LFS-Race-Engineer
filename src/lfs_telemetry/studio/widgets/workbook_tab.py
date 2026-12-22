"""MoTeC-inspired Telemetry tab built on the workbook data model.

A *workbook* contains one or more *worksheets*; each worksheet is a
vertical stack of *component cards*. Each card renders one slice of
telemetry (graph, bar, XY scatter) and owns its own channel list, so the
user can lay out multiple synchronized views per worksheet à la MoTeC i2.

* `graph` components are rendered with :class:`MultiChannelChart`
  (overlay/normalize, cursor sync, delta-vs-reference).
* `bar` components render one group of bars per channel, one bar per
  lap — useful for per-wheel comparisons like tyre temps or vertical
  loads. A bar is the lap mean of the channel or, when the component
  has the `at_cursor` option, its value where the cursor is.
* `xy` components plot one channel against another, one cloud per lap
  (the G-G diagram).
* The :class:`ChannelsDock` is the channel picker of the *active* card
  (the one whose header was last clicked, always on the visible
  worksheet). The two directions are separate: a card becoming active
  is *shown* in the dock, which emits nothing; only a change the user
  makes in the dock comes back and edits the card. Loading a lap never
  edits a card.
* Cards can be reordered within a worksheet via up/down arrows on the
  header, worksheets by dragging their tab. Splitter sizes persist per
  (workbook, worksheet) so the user's manual height tweaks survive
  across launches.
* The active workbook + worksheet index persist across launches. A
  workbook is identified by where it comes from (its *origin*): a
  built-in template or a file in the user's workbooks folder. "Save"
  writes back to that file; "Save as…" asks for a name, never silently
  replaces another workbook and never takes the name of a template.
* One card failing to draw (a damaged workbook, an odd capture) is
  reported on that card and does not stop the others.
* Edits are local: adding, removing, moving or retyping a component
  touches that card only, and adding or closing a worksheet that page
  only. Every other card keeps its widgets and its zoom. The pages are
  rebuilt as a whole only when another workbook is opened.

* Below the toolbar a strip names the loaded laps with their colours
  (the first is the reference lap) and holds the view actions: "Link X"
  keeps every graph of a worksheet on the same x-range, "Reset zoom"
  (or a double click on a graph) shows the whole lap again, and "Export
  PNG…" / "Export CSV…" save the active card as an image or its visible
  data as a table.
* A worksheet is renamed by double-clicking its tab or from its context
  menu. The Save menu holds file actions, including Delete.

Component types the model knows but nothing draws yet (histogram,
gauge, trackmap, report) show a placeholder and keep their type when
edited.
"""

from __future__ import annotations

import contextlib
import logging
import math
import os
from collections.abc import Callable, Sequence
from dataclasses import replace
from functools import partial
from pathlib import Path

import numpy as np
import pandas as pd
import pyqtgraph as pg
from PySide6.QtCore import QPoint, QSettings, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QAction
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMenu,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSplitter,
    QStyle,
    QTabWidget,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from ...lfs_paths import settings as app_settings
from ...lfs_paths import settings_int
from ...telemetry import LapTelemetry, channel_info
from ...telemetry.channels import CHANNELS
from ...telemetry.display import axis_range, display_for
from .. import export
from ..charts import LapLegend, MultiChannelChart, XYScatterPanel, lap_display_names
from ..charts.names import channels_summary, short_label, shown_unit
from ..i18n import channel_group, channel_label, tr
from ..models import LapLoader
from ..signals import SignalBus
from ..theme import MUTED_COLOR, PANEL_COLOR, STATUS_ERROR_COLOR, TEXT_COLOR, trace_color
from ..workbooks import (
    MAX_CHANNELS_PER_COMPONENT,
    Component,
    Workbook,
    WorkbookError,
    Worksheet,
    builtin_template,
    builtin_template_names,
    builtin_view_title,
    default_workbook,
    delete_user_workbook,
    is_builtin_template_name,
    list_user_workbooks,
    load_workbook,
    save_user_workbook,
    user_workbook_path,
    workbook_filename,
)
from ._channel_readout import ChannelReadout
from ._chart_export import style_export_button
from ._info_button import InfoButton
from .capture_bar import ElidedLabel
from .channels_dock import ChannelsDock, channel_search_key

LOG = logging.getLogger(__name__)


# QSettings keys --------------------------------------------------------
# Origin of the last workbook: "builtin:<template name>" or
# "user:<file name>" (relative to the user's workbooks folder, so the
# setting survives that folder being moved). Versions up to 0.5.2 stored
# the display name instead; see ``_load_persisted_or_default``.
_SETTINGS_WORKBOOK = "workbooktab/workbook"
_SETTINGS_WS_INDEX = "workbooktab/worksheet_index"  # last worksheet idx
_SETTINGS_VIEW_LAYOUT = "workbooktab/view_layout"  # absent before the specialist tabs
_SETTINGS_AXIS = "workbooktab/axis_kind"  # "distance" | "time"
_SETTINGS_LINK_X = "workbooktab/link_x"  # graphs of a worksheet share the x-range
# Per-(workbook, worksheet) splitter sizes live under
# ``workbooktab/sizes/<origin>/<sheet_idx>`` as a comma-joined list
# of integers so QSettings doesn't have to round-trip lists.
_SETTINGS_SIZES_PREFIX = "workbooktab/sizes"

# Settings group of the old ChartsDock; only ever removed.
_SETTINGS_OLD_CHARTS_DOCK = "chartsdock"

_BUILTIN_PREFIX = "builtin:"
_USER_PREFIX = "user:"

# Old one-tab templates are now topics within the standard view. Explicit
# user files always take precedence over a legacy, unqualified name.
_LEGACY_TAB = {
    "Driver Inputs": 0,
    "Tyres": 1,
    "Suspension": 2,
    "Brakes": 0,
    "Chassis / Aero": 4,
    "Engine": 5,
}

# Hard cap on channels per component — the same constant ChannelsDock
# enforces, so a hand-edited component doesn't blow past what the chart
# stack can handle.
_MAX_CHANNELS_PER_COMPONENT = MAX_CHANNELS_PER_COMPONENT

# Step of a table exported "compact": one row every this many metres.
_COMPACT_STEP_M = 5.0

# Height of the strip that shows the delta to the reference lap, once,
# above the worksheets.
_DELTA_STRIP_HEIGHT = 150
# What a card puts between its edge and its plots (frame + margin): the
# strip leaves the same, so its plot area lines up with theirs.
_CARD_INSET = 3

# Component types the Studio draws and the editor can switch between.
_EDITABLE_TYPES: tuple[str, ...] = ("graph", "bar", "xy")


def _builtin_key(name: str) -> str:
    return f"{_BUILTIN_PREFIX}{name}"


def _user_key(path: str | Path) -> str:
    return f"{_USER_PREFIX}{Path(path).name}"


def _as_bool(value: object, default: bool) -> bool:
    """A QSettings value as a bool (an INI file gives back text)."""
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        text = value.strip().lower()
        if text in ("1", "true", "yes", "on"):
            return True
        if text in ("0", "false", "no", "off"):
            return False
    return default


def _same_file(a: Path, b: Path) -> bool:
    """True if ``a`` and ``b`` name the same file (case rules of the OS)."""
    try:
        return os.path.samefile(a, b)
    except OSError:
        return os.path.normcase(os.path.abspath(a)) == os.path.normcase(os.path.abspath(b))


# ---------------------------------------------------------------------------
# Component editor dialog
# ---------------------------------------------------------------------------


class _ComponentEditorDialog(QDialog):
    """Modal editor for one :class:`Component`.

    Lets the user rename the card, change its type (graph, bar, XY
    scatter), toggle graph-only options and pick channels from the
    numeric columns of the loaded laps (or, with no lap loaded, from the
    channel registry).

    The dialog mutates nothing; callers read ``title``, ``type``,
    ``channels`` and ``options`` from it on accept and apply them to the
    live :class:`Component`. A component of a type the Studio cannot
    draw keeps that type unless the user picks another one.
    """

    def __init__(
        self,
        component: Component,
        available_columns: list[str],
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle(tr("Edit chart"))
        self.setModal(True)
        self.setStyleSheet("""
            QLineEdit:focus, QComboBox:focus { border-color: #52baff; }
            QListWidget { border: 1px solid #293440; border-radius: 4px; }
            QListWidget::item { padding: 4px; }
            QListWidget::item:hover { background: #212d3a; }
            QListWidget::item:selected { background: #183e5c; color: #d6f1ff; }
            QPushButton:default:enabled { color: #d6f1ff; background: #183e5c; border-color: #52baff; }
            QPushButton:disabled { color: #82909d; background: #161d25; }
        """)
        self._available = list(available_columns)
        self._original = component

        self._form = form = QFormLayout()

        self._title_edit = QLineEdit(component.title, self)
        form.addRow(tr("Title"), self._title_edit)

        self._type_combo = QComboBox(self)
        self._type_combo.addItem(tr("Graph"), "graph")
        self._type_combo.addItem(tr("Bar"), "bar")
        self._type_combo.addItem(tr("XY scatter"), "xy")
        if component.type not in _EDITABLE_TYPES:
            # A type nothing draws yet. List it, so that accepting the
            # dialog keeps the component what it is.
            self._type_combo.addItem(component.type, component.type)
        self._type_combo.setCurrentIndex(max(0, self._type_combo.findData(component.type)))
        self._type_combo.currentIndexChanged.connect(self._on_type_changed)
        form.addRow(tr("Type"), self._type_combo)

        # Graph-only options
        self._chk_overlay = QCheckBox(tr("Overlay traces"), self)
        self._chk_overlay.setChecked(bool(component.options.get("overlay", True)))
        self._chk_normalize = QCheckBox(tr("Normalize traces (0–1)"), self)
        self._chk_normalize.setChecked(bool(component.options.get("normalize", False)))
        self._graph_options = QHBoxLayout()
        self._graph_options.addWidget(self._chk_overlay)
        self._graph_options.addWidget(self._chk_normalize)
        self._graph_options.addStretch()
        form.addRow("", self._graph_options)

        current = list(component.channels)
        columns = list(dict.fromkeys(current + self._available))

        # XY-only: one channel per axis. An XY component holds exactly
        # two channels, the horizontal one first.
        self._x_combo = QComboBox(self)
        self._y_combo = QComboBox(self)
        for combo in (self._x_combo, self._y_combo):
            combo.setSizeAdjustPolicy(
                QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon
            )
        form.addRow(tr("X channel"), self._x_combo)
        form.addRow(tr("Y channel"), self._y_combo)

        self._search = QLineEdit(self)
        self._search.setPlaceholderText(tr("Name, ID or unit…"))
        self._search.setClearButtonEnabled(True)
        self._selected_only = QCheckBox(tr("Selected"), self)
        self._cap_label = QLabel(self)

        # A filter is only a view. An XY assignment never disturbs the
        # ordered check marks used when switching back to a graph or bars.
        self._channels_list = QListWidget(self)
        self._channels_list.setSelectionMode(QListWidget.SelectionMode.NoSelection)
        self._xy_list = QListWidget(self)
        for view in (self._channels_list, self._xy_list):
            view.setAlternatingRowColors(True)
            view.setUniformItemSizes(True)
        self._keys = []
        for col in columns:
            label = self._channel_label(col)
            info = channel_info(col)
            fields = (label, info.label, info.units, info.group, channel_group(info.group))
            self._keys.append(channel_search_key(" ".join(fields)))
            if col not in self._available:
                label += "  ·  " + tr("Unavailable in these laps")
            for combo in (self._x_combo, self._y_combo):
                combo.addItem(label, col)
            item = QListWidgetItem(label)
            item.setData(Qt.ItemDataRole.UserRole, col)
            item.setToolTip(label)
            if col not in self._available:
                item.setForeground(Qt.GlobalColor.gray)
            self._xy_list.addItem(item.clone())
            item.setCheckState(Qt.CheckState.Checked if col in current else Qt.CheckState.Unchecked)
            self._channels_list.addItem(item)
        if columns:
            self._y_combo.setCurrentIndex(min(1, len(columns) - 1))
        self._empty = QLabel(tr("No matching channels"), self)
        self._empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._empty.setStyleSheet("color: #a4b1bf; background: #161b21;")

        layout = QVBoxLayout(self)
        layout.addLayout(form)
        search_row = QHBoxLayout()
        search_row.addWidget(self._search, 1)
        search_row.addWidget(self._selected_only)
        layout.addLayout(search_row)
        layout.addWidget(self._channels_list, 1)
        layout.addWidget(self._xy_list, 1)
        layout.addWidget(self._empty, 1)

        actions = QHBoxLayout()
        actions.addWidget(self._cap_label)
        self._assign_x = QPushButton(tr("Assign to X"), self)
        self._assign_y = QPushButton(tr("Assign to Y"), self)
        for button in (self._assign_x, self._assign_y):
            button.setAutoDefault(False)
            actions.addWidget(button)
        self._assign_x.clicked.connect(
            lambda: self._x_combo.setCurrentIndex(self._xy_list.currentRow())
        )
        self._assign_y.clicked.connect(
            lambda: self._y_combo.setCurrentIndex(self._xy_list.currentRow())
        )
        actions.addStretch()
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel,
            parent=self,
        )
        self._ok = buttons.button(QDialogButtonBox.StandardButton.Ok)
        buttons.accepted.connect(self._maybe_accept)
        buttons.rejected.connect(self.reject)
        actions.addWidget(buttons)
        layout.addLayout(actions)

        self._search.textChanged.connect(self._filter_channels)
        self._selected_only.toggled.connect(self._filter_channels)
        self._channels_list.itemChanged.connect(self._update_cap_label)
        self.resize(540, 510)
        self._on_type_changed()

    # ------------------------------------------------------------------

    @staticmethod
    def _channel_label(col: str) -> str:
        label = channel_label(col)
        unit = display_for(col).unit
        units = f" [{unit}]" if unit else ""
        key = f"  ·  {col}" if label != col else ""
        return f"{label}{units}{key}"

    def _on_type_changed(self) -> None:
        kind = self.type
        is_graph = kind == "graph"
        is_xy = kind == "xy"
        self._form.setRowVisible(self._graph_options, is_graph)
        self._form.setRowVisible(self._x_combo, is_xy)
        self._form.setRowVisible(self._y_combo, is_xy)
        self._selected_only.setVisible(not is_xy)
        self._cap_label.setVisible(not is_xy)
        self._assign_x.setVisible(is_xy)
        self._assign_y.setVisible(is_xy)
        self._update_cap_label()

    def _filter_channels(self) -> None:
        xy = self.type == "xy"
        view = self._xy_list if xy else self._channels_list
        tokens = channel_search_key(self._search.text()).split()
        checked = not xy and self._selected_only.isChecked()
        first = -1
        for row, key in enumerate(self._keys):
            item = view.item(row)
            visible = (not checked or item.checkState() == Qt.CheckState.Checked) and all(
                token in key for token in tokens
            )
            item.setHidden(not visible)
            if visible and first < 0:
                first = row
        self._channels_list.setVisible(not xy and first >= 0)
        self._xy_list.setVisible(xy and first >= 0)
        self._empty.setVisible(first < 0)
        if xy:
            self._xy_list.setCurrentRow(first)
            self._assign_x.setEnabled(first >= 0)
            self._assign_y.setEnabled(first >= 0)

    def _checked_columns(self) -> list[str]:
        cols: list[str] = []
        for i in range(self._channels_list.count()):
            item = self._channels_list.item(i)
            if item.checkState() == Qt.CheckState.Checked:
                cols.append(item.data(Qt.ItemDataRole.UserRole))
        return cols

    def _update_cap_label(self, *_args) -> None:
        self._filter_channels()
        if self.type == "xy":
            self._ok.setEnabled(len(self.channels) == 2)
            return
        n = len(self._checked_columns())
        self._ok.setEnabled(n <= _MAX_CHANNELS_PER_COMPONENT)
        if n > _MAX_CHANNELS_PER_COMPONENT:
            self._cap_label.setText(
                tr("{n} / {max} selected — over the limit.").format(
                    n=n, max=_MAX_CHANNELS_PER_COMPONENT
                )
            )
            self._cap_label.setStyleSheet("color: #e07a7a;")
        else:
            self._cap_label.setText(
                tr("{n} / {max} selected.").format(n=n, max=_MAX_CHANNELS_PER_COMPONENT)
            )
            self._cap_label.setStyleSheet("color: #a5deff; font-weight: 600;")

    def _maybe_accept(self) -> None:
        if self.type == "xy":
            if len(self.channels) != 2:
                QMessageBox.warning(
                    self,
                    tr("XY scatter"),
                    tr("An XY scatter needs one channel for each axis."),
                )
                return
        elif len(self._checked_columns()) > _MAX_CHANNELS_PER_COMPONENT:
            QMessageBox.warning(
                self,
                tr("Too many channels"),
                tr("Choose up to {n} channels per chart.").format(
                    n=_MAX_CHANNELS_PER_COMPONENT,
                ),
            )
            return
        self.accept()

    # ---- public accessors --------------------------------------------

    @property
    def title(self) -> str:
        return self._title_edit.text().strip() or self._original.title

    @property
    def type(self) -> str:
        return self._type_combo.currentData()

    @property
    def channels(self) -> list[str]:
        if self.type == "xy":
            pair = (self._x_combo.currentData(), self._y_combo.currentData())
            return [c for c in pair if isinstance(c, str) and c]
        return self._checked_columns()

    @property
    def options(self) -> dict:
        opts = dict(self._original.options)
        if self.type == "graph":
            opts["overlay"] = self._chk_overlay.isChecked()
            opts["normalize"] = self._chk_normalize.isChecked()
        elif self.type == "xy":
            channels = self.channels
            if len(channels) == 2:
                opts["x"], opts["y"] = channels
        return opts


# ---------------------------------------------------------------------------
# Bar panel (one group per channel, one bar per lap)
# ---------------------------------------------------------------------------


class _BarPanel(QWidget):
    """Grouped bars: one group per channel along x, one bar per lap in it.

    What a bar stands for is the component's ``at_cursor`` option:

    * on (the "snapshot" cards of the templates): the channel's value
      where the cursor is, lap by lap. The cursor is the one of the
      graphs and of the track map: it reaches this panel over the bus of
      the workbook tab it sits in, and it stays where it was last put.
      Until there is a cursor the bars are the lap means.
    * off or absent (a card made with "+ Add"): the channel's mean over
      the lap.

    The y-axis label says which of the two is drawn ("value at 1234 m",
    "lap mean") and the unit: the component's ``units`` option, else the
    unit the channels are shown in (:mod:`telemetry.display`: kN, °C,
    per cent). The axis follows the rule of the channels and is the same
    in both modes; a quantity whose axis does not start at zero (a
    temperature) has its bars rise from the bottom of the axis.

    Useful for per-wheel comparisons (tyre temperatures, vertical loads)
    where stacked line traces are hard to read at a glance.
    """

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        from ..charts import LapArrayCache

        self._laps: list[LapTelemetry] = []
        self._channels: list[str] = []
        self._cache = LapArrayCache()
        # ``None``: as the owning component's ``at_cursor`` option says.
        self._at_cursor: bool | None = None
        # Where the cursor was last put and the axis kind it was given in.
        self._cursor: tuple[float, str] | None = None
        self._bars: list[pg.BarGraphItem] = []
        # Where the bars rise from, in the unit shown (see ``_rebuild``).
        self._base: float = 0.0
        # A cursor move that arrived while the panel was not on screen.
        self._stale = False

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self._plot = pg.PlotWidget(self, enableMenu=False)
        self._plot.setMinimumHeight(165)
        self._plot.setBackground(PANEL_COLOR)
        self._plot.showGrid(x=False, y=True, alpha=0.25)
        self._plot.getPlotItem().getAxis("left").setTextPen(TEXT_COLOR)
        self._plot.getPlotItem().getAxis("bottom").setTextPen(TEXT_COLOR)
        layout.addWidget(self._plot)

        tab = self._owner_tab()
        if tab is not None:
            tab._signals.cursor_moved.connect(self.set_cursor_x)
            tab._signals.x_axis_changed.connect(self._on_axis_kind_changed)

    # ---- what the panel is told ----------------------------------------

    def set_laps(self, laps: list[LapTelemetry]) -> None:
        if len(laps) == len(self._laps) and all(
            a is b for a, b in zip(laps, self._laps, strict=True)
        ):
            return  # the same laps: the bars are already right
        kept = {id(lap) for lap in laps}
        for lap in self._laps:
            if id(lap) not in kept:
                self._cache.drop_lap(lap)
        self._laps = list(laps)
        self._cursor = None
        self._rebuild()

    def set_channels(self, channels: list[str]) -> None:
        if list(channels) == self._channels:
            return
        self._channels = list(channels)
        self._rebuild()

    def set_at_cursor(self, enabled: bool | None) -> None:
        """Force the mode; ``None`` goes back to the component's option."""
        self._at_cursor = enabled
        self._rebuild()

    def set_cursor_x(self, x: float) -> None:
        """The cursor moved to ``x``, in the unit of the tab's x-axis."""
        self._cursor = (float(x), self._axis_kind())
        if not self.follows_cursor():
            return
        if self.isVisible():
            self._update_bars()
        else:
            self._stale = True  # another worksheet is on screen: draw when shown

    def _on_axis_kind_changed(self, _kind: str) -> None:
        # A cursor in metres means nothing once the axis is in seconds.
        if self._cursor is not None and self._cursor[1] != _kind:
            self._cursor = None
        # Redrawn once every listener has seen the change, the tab
        # included: the kind in force is read from the tab.
        QTimer.singleShot(0, self, self._update_bars)

    def showEvent(self, event) -> None:
        super().showEvent(event)
        if self._stale:
            self._update_bars()

    # ---- what the panel shows ------------------------------------------

    def follows_cursor(self) -> bool:
        """True when the bars are meant to show the value at the cursor."""
        if self._at_cursor is not None:
            return self._at_cursor
        return bool(self._options().get("at_cursor", False))

    def bar_cursor(self) -> tuple[float, str] | None:
        """``(x, axis kind)`` the bars are read at, or ``None`` for lap means.

        ``None`` in mean mode, before any cursor exists, and after the
        x-axis changed kind (a position in metres says nothing in seconds).
        """
        if not self.follows_cursor() or self._cursor is None:
            return None
        return self._cursor if self._cursor[1] == self._axis_kind() else None

    def axis_label(self) -> str:
        """The y-axis label: what the bars are, and in which unit."""
        cursor = self.bar_cursor()
        if cursor is None:
            text = tr("lap mean")
        else:
            x, kind = cursor
            where = f"{x:.0f} m" if kind == "distance" else f"{x:.2f} s"
            text = tr("value at {where}").format(where=where)
        unit = self._unit()
        return f"{text} [{unit}]" if unit else text

    def bar_values(self) -> list[list[float]]:
        """The value each bar shows, in the unit of the axis: one list per lap."""
        return [
            [float(bars.opts["y0"]) + float(h) for h in bars.opts["height"]] for bars in self._bars
        ]

    def frame(self) -> pd.DataFrame:
        """The bars as a table: one row per lap, one column per channel.

        The values are the ones drawn: lap means, or the values at the
        cursor, in which case a ``distance_m`` / ``time_s`` column says
        where. Empty when there are no channels or no laps.
        """
        channels = list(dict.fromkeys(self._channels))
        cursor = self.bar_cursor()
        where: dict[str, float] = {}
        if cursor is not None:
            where = {"distance_m" if cursor[1] == "distance" else "time_s": cursor[0]}
        names = lap_display_names(self._laps)
        rows = [
            {
                "lap": names[index],
                **where,
                **{ch: self._value(lap, ch, cursor) for ch in channels},
            }
            for index, lap in enumerate(self._laps if channels else [])
        ]
        return pd.DataFrame(rows, columns=["lap", *where, *channels])

    # ------------------------------------------------------------------

    def _owner_tab(self) -> WorkbookTab | None:
        """The workbook tab this panel sits in (``None`` outside one)."""
        widget = self.parentWidget()
        while widget is not None and not isinstance(widget, WorkbookTab):
            widget = widget.parentWidget()
        return widget

    def _options(self) -> dict:
        """The options of the component this panel draws ({} outside a card)."""
        widget = self.parentWidget()
        while widget is not None and not isinstance(widget, _ComponentCard):
            widget = widget.parentWidget()
        return widget.component.options if widget is not None else {}

    def _axis_kind(self) -> str:
        tab = self._owner_tab()
        return tab.axis_kind() if tab is not None else "distance"

    def _unit(self) -> str:
        """The unit of the bars: the component's, else the channels' common one."""
        declared = self._options().get("units")
        if isinstance(declared, str) and declared:
            return declared
        return shown_unit(self._channels)

    @staticmethod
    def _lap_mean(lap: LapTelemetry, ch: str) -> float:
        """Mean of a channel over the lap; NaN if there is nothing to average."""
        df = lap.enriched
        if ch not in df.columns:
            return math.nan
        try:
            arr = df[ch].to_numpy(dtype=float)
        except (TypeError, ValueError):
            return math.nan  # a text column has no mean
        if not np.isfinite(arr).any():
            return math.nan
        return float(np.nanmean(arr))

    def _value_at(self, lap: LapTelemetry, ch: str, x: float, kind: str) -> float:
        """The channel's value at the sample nearest to ``x``; NaN outside the lap."""
        try:
            ys = self._cache.y(lap, ch)
        except (KeyError, TypeError):
            return math.nan  # the lap lacks the channel, or it is text
        index = self._cache.nearest(lap, kind, x)
        return math.nan if index is None else float(ys[index])

    def _value(self, lap: LapTelemetry, ch: str, cursor: tuple[float, str] | None) -> float:
        if cursor is None:
            return self._lap_mean(lap, ch)
        return self._value_at(lap, ch, cursor[0], cursor[1])

    def _shown(self, ch: str, value: float) -> float:
        """``value`` of channel ``ch`` in the unit the bars are drawn in."""
        if not math.isfinite(value):
            return math.nan
        return float(display_for(ch).shown(value))

    def _short_label(self, ch: str) -> str:
        return short_label(ch, self._channels)

    def _value_range(self) -> tuple[float, float] | None:
        """The range of the y-axis, in the unit shown: the rule of the channels.

        Worked out over the whole laps, so the axis is the same whether
        the bars are lap means or follow the cursor, and does not jump
        as the cursor moves.
        """
        series = []
        for lap in self._laps:
            for ch in self._channels:
                try:
                    series.append((ch, self._cache.y(lap, ch)))
                except (KeyError, TypeError):
                    continue
        return axis_range(series)

    def _rebuild(self) -> None:
        """Lay the bars out again: the laps, the channels or the mode changed."""
        plot = self._plot
        plot.clear()
        self._bars = []
        if not self._laps or not self._channels:
            return
        bar_width = 0.8 / len(self._laps)
        for lap_idx, name in enumerate(lap_display_names(self._laps)):
            bars = pg.BarGraphItem(
                x=np.zeros(0),
                height=np.zeros(0),
                width=bar_width * 0.9,
                brush=pg.mkBrush(trace_color(lap_idx)),
                pen=pg.mkPen("#202830", width=1),
                name=name,
            )
            plot.addItem(bars)
            self._bars.append(bars)
        # X-axis ticks: one per channel, labelled with its name.
        ticks = [(i, self._short_label(ch)) for i, ch in enumerate(self._channels)]
        plot.getPlotItem().getAxis("bottom").setTicks([ticks])
        plot.setToolTip(
            tr("The bars follow the cursor of the graphs: move it over a graph.")
            if self.follows_cursor()
            else ""
        )
        view = plot.getViewBox()
        span = self._value_range()
        # A bar shows a value by its length: it starts at zero when zero
        # is on the axis and at the bottom of the axis when it is not.
        self._base = span[0] if span is not None and span[0] > 0.0 else 0.0
        if span is not None and span[1] < 0.0:
            self._base = span[1]
        self._update_bars()
        if span is not None:
            view.setXRange(-0.5, len(self._channels) - 0.5, padding=0)
            view.setYRange(span[0], span[1], padding=0.03)
        else:
            view.autoRange()

    def _update_bars(self) -> None:
        """Give every bar its height for the current mode and cursor."""
        self._stale = False
        cursor = self.bar_cursor()
        n_laps = len(self._bars)
        bar_width = 0.8 / max(n_laps, 1)
        for lap_idx, (lap, bars) in enumerate(zip(self._laps, self._bars, strict=True)):
            offset = (lap_idx - (n_laps - 1) / 2.0) * bar_width
            values = [self._shown(ch, self._value(lap, ch, cursor)) for ch in self._channels]
            # A channel without a value here gets no bar, not a zero.
            shown = [(i + offset, v) for i, v in enumerate(values) if math.isfinite(v)]
            bars.setOpts(
                x=np.array([x for x, _v in shown], dtype=float),
                y0=self._base,
                height=np.array([v - self._base for _x, v in shown], dtype=float),
            )
        self._plot.setLabel("left", self.axis_label(), color=TEXT_COLOR)


# ---------------------------------------------------------------------------
# Component card
# ---------------------------------------------------------------------------


class _ComponentCard(QFrame):
    """One renderable telemetry component (graph, bar, XY scatter).

    A card is the unit of MoTeC-style composition: it has its own
    title bar (title, options, move/edit/close buttons) and a body
    widget chosen by ``component.type``.
    """

    # Emitted when the user clicks anywhere in the header so the parent
    # worksheet can flag this card as active and route the global
    # channel picker to it.
    activated = Signal(object)  # self
    # User requested to remove this component from the worksheet.
    remove_requested = Signal(object)  # self
    # User toggled overlay/normalize via the per-card header.
    options_changed = Signal(object)  # self
    # User pressed the up/down arrow on the header. Payload: (self, delta)
    # where delta is -1 (move up) or +1 (move down).
    move_requested = Signal(object, int)
    # User pressed the ✎ edit button — parent opens the editor dialog.
    edit_requested = Signal(object)  # self

    def __init__(
        self,
        component: Component,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.component = component
        self._active = False
        self._error: str | None = None
        self._chart: MultiChannelChart | None = None
        self._bar: _BarPanel | None = None
        self._xy: XYScatterPanel | None = None

        self.setFrameShape(QFrame.Shape.StyledPanel)
        self.setObjectName("componentCard")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(2, 2, 2, 2)
        layout.setSpacing(2)

        self._header = self._build_header()
        self._apply_active_style()
        layout.addWidget(self._header)

        self._body = self._build_body()
        layout.addWidget(self._body, 1)
        self._empty_hint = QLabel(self)
        self._empty_hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._empty_hint.setWordWrap(True)
        self._empty_hint.setStyleSheet("color: #a5deff; background: #131e28; padding: 14px;")
        self._empty_hint.setMinimumHeight(98)
        self._empty_hint.mousePressEvent = self._header_clicked  # type: ignore[method-assign]
        layout.addWidget(self._empty_hint, 1)
        self._sync_empty_hint()

    def _sync_empty_hint(self) -> None:
        kind = self.component.type
        need = 2 if kind == "xy" else 1
        empty = kind in _EDITABLE_TYPES and len(self.component.channels) < need
        self._empty_hint.setVisible(empty)
        self._body.setVisible(not empty)
        if empty:
            self._empty_hint.setText(
                tr("Select X first, then Y in Channels.")
                if kind == "xy"
                else tr("Tick channels in the side panel or use the pencil to choose them.")
            )

    # ---- header -------------------------------------------------------

    def _build_header(self) -> QWidget:
        hdr = QFrame(self)
        hdr.setObjectName("componentHeader")
        h = QHBoxLayout(hdr)
        h.setContentsMargins(6, 2, 4, 2)
        h.setSpacing(6)

        self._title_lbl = ElidedLabel(self.component.title, hdr)
        self._title_lbl.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
        self._title_lbl.setMinimumWidth(54)
        self._title_lbl.setStyleSheet(f"color: {TEXT_COLOR}; font-weight: 600;")
        h.addWidget(self._title_lbl)

        # Shown only while the card's last update failed; the tooltip
        # carries the reason.
        self._error_lbl = QLabel("⚠", hdr)
        self._error_lbl.setStyleSheet(f"color: {STATUS_ERROR_COLOR}; font-weight: 700;")
        self._error_lbl.hide()
        h.addWidget(self._error_lbl)

        self._channels_lbl = ElidedLabel("", hdr)
        self._channels_lbl.setStyleSheet("color: #a4b1bf;")
        self._channels_lbl.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
        self._refresh_channels_label()
        h.addWidget(self._channels_lbl, 1)

        # Per-component overlay / normalize options live on the header
        # (graph components only — other types ignore them).
        self._chk_overlay: QCheckBox | None = None
        self._chk_normalize: QCheckBox | None = None
        if self.component.type == "graph":
            self._chk_overlay = QCheckBox(tr("Overlaid"), hdr)
            self._chk_overlay.setChecked(bool(self.component.options.get("overlay", True)))
            self._chk_overlay.toggled.connect(self._on_overlay_toggled)
            h.addWidget(self._chk_overlay)

            self._chk_overlay.setToolTip(tr("Group channels with matching units on one axis."))
            self._chk_normalize = QCheckBox(tr("Norm."), hdr)
            self._chk_normalize.setToolTip(tr("Normalize traces (0–1)"))
            self._chk_normalize.setChecked(bool(self.component.options.get("normalize", False)))
            self._chk_normalize.toggled.connect(self._on_normalize_toggled)
            h.addWidget(self._chk_normalize)
        elif self.component.type == "bar":
            cursor = QCheckBox(tr("At cursor"), hdr)
            cursor.setChecked(bool(self.component.options.get("at_cursor", False)))
            cursor.setToolTip(tr("Use the last cursor sample instead of the lap mean."))
            cursor.toggled.connect(self._on_bar_toggled)
            h.addWidget(cursor)

        close_btn = QToolButton(hdr)
        close_btn.setText("×")
        close_btn.setToolTip(tr("Remove chart"))
        close_btn.clicked.connect(lambda: self.remove_requested.emit(self))

        up_btn = QToolButton(hdr)
        up_btn.setText("▲")
        up_btn.setToolTip(tr("Move chart up"))
        up_btn.clicked.connect(lambda: self.move_requested.emit(self, -1))
        h.addWidget(up_btn)

        down_btn = QToolButton(hdr)
        down_btn.setText("▼")
        down_btn.setToolTip(tr("Move chart down"))
        down_btn.clicked.connect(lambda: self.move_requested.emit(self, +1))
        h.addWidget(down_btn)

        edit_btn = QToolButton(hdr)
        edit_btn.setText("✎")
        edit_btn.setToolTip(tr("Edit chart…"))
        edit_btn.clicked.connect(lambda: self.edit_requested.emit(self))
        h.addWidget(edit_btn)

        h.addWidget(close_btn)
        for button in (up_btn, down_btn, edit_btn, close_btn):
            button.setAccessibleName(button.toolTip())
            button.setFixedSize(24, 24)
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.setStyleSheet("""
                QToolButton { background: transparent; padding: 0; color: #b7c9d8;
                    border: 1px solid transparent; }
                QToolButton:hover, QToolButton:focus { background: #28465c;
                    color: white; border-color: #6296b8; }
            """)

        # Clicking anywhere in the header (except controls) activates.
        # The handler of this one frame: Qt calls the instance attribute.
        hdr.mousePressEvent = self._header_clicked  # type: ignore[method-assign]
        return hdr

    def _header_clicked(self, _event) -> None:
        self.activated.emit(self)

    # ---- body ---------------------------------------------------------

    def _build_body(self) -> QWidget:
        kind = self.component.type
        if kind == "graph":
            chart = MultiChannelChart(self, channel_headings=True)
            # The delta to the reference lap is shown once, above the
            # worksheets, not in every card.
            chart.set_delta_visible(False)
            # What the x-axis is, is chosen and written in the toolbar.
            chart.set_x_title_visible(False)
            chart.set_channels(list(self.component.channels))
            chart.set_overlay_mode(bool(self.component.options.get("overlay", True)))
            chart.set_normalize(bool(self.component.options.get("normalize", False)))
            # A click on the plot selects the card, like one on its header.
            chart.clicked.connect(lambda: self.activated.emit(self))
            self._chart = chart
            return chart
        if kind == "bar":
            bar = _BarPanel(self)
            bar.set_channels(list(self.component.channels))
            bar._plot.scene().sigMouseClicked.connect(self._header_clicked)
            self._bar = bar
            return bar
        if kind == "xy":
            xy = XYScatterPanel(self)
            xy.set_channels(list(self.component.channels))
            xy._plot.scene().sigMouseClicked.connect(self._header_clicked)
            self._xy = xy
            return xy
        # Types the model knows but nothing draws yet (gauge,
        # histogram, trackmap, report).
        ph = QLabel(
            tr("This version cannot display charts of type ‘{kind}’.").format(kind=kind),
            self,
        )
        ph.setAlignment(Qt.AlignmentFlag.AlignCenter)
        ph.setStyleSheet(
            f"color: {MUTED_COLOR}; padding: 18px; "
            f"background-color: {PANEL_COLOR}; border-radius: 3px;"
        )
        return ph

    # ---- public api ---------------------------------------------------

    def set_active(self, active: bool) -> None:
        if active == self._active:
            return
        self._active = active
        self._apply_active_style()

    def is_active(self) -> bool:
        return self._active

    def set_laps(self, laps: list[LapTelemetry]) -> None:
        if self._chart is not None:
            self._chart.set_laps(laps)
        if self._bar is not None:
            self._bar.set_laps(laps)
        if self._xy is not None:
            self._xy.set_laps(laps)

    def set_axis_kind(self, kind: str) -> None:
        if self._chart is not None:
            self._chart.set_axis_kind(kind)

    def set_cursor_x(self, x: float) -> None:
        if self._chart is not None:
            self._chart.set_cursor_x(x)

    def hide_cursor(self) -> None:
        if self._chart is not None:
            self._chart.hide_cursor()

    def set_channels(self, channels: list[str]) -> None:
        # Update the model first so it persists.
        changed = channels != self.component.channels
        self.component.channels = list(channels)
        options = self.component.options
        if self._bar is not None and "units" in options and changed:
            # A template's unit describes its original set of channels.
            options["units"] = shown_unit(channels)
        if self._xy is not None:
            for i, key in enumerate(("x", "y")):
                if i < len(channels):
                    options[key] = channels[i]
                else:
                    options.pop(key, None)
        self._refresh_channels_label()
        self._sync_empty_hint()
        if self._chart is not None:
            self._chart.set_channels(list(channels))
        if self._bar is not None:
            self._bar.set_channels(list(channels))
        if self._xy is not None:
            self._xy.set_channels(list(channels))

    def set_title(self, title: str) -> None:
        self.component.title = title
        self._title_lbl.setText(title)
        self._refresh_channels_label()

    def sync_options(self) -> None:
        """Bring the header check boxes and the chart in line with the model.

        Called after something other than the check boxes changed
        ``component.options`` (the editor dialog).
        """
        overlay = bool(self.component.options.get("overlay", True))
        normalize = bool(self.component.options.get("normalize", False))
        for box, value in ((self._chk_overlay, overlay), (self._chk_normalize, normalize)):
            if box is not None and box.isChecked() != value:
                box.blockSignals(True)
                box.setChecked(value)
                box.blockSignals(False)
        if self._chart is not None:
            self._chart.set_overlay_mode(overlay)
            self._chart.set_normalize(normalize)

    def set_error(self, message: str | None) -> None:
        """Show (or clear) the "this card failed to update" marker."""
        self._error = message or None
        if self._error is None:
            self._error_lbl.hide()
            self._error_lbl.setToolTip("")
        else:
            self._error_lbl.setToolTip(
                tr("Could not update this chart ({error}).").format(error=self._error)
            )
            self._error_lbl.show()

    def error(self) -> str | None:
        return self._error

    def chart(self) -> MultiChannelChart | None:
        return self._chart

    def xy_panel(self) -> XYScatterPanel | None:
        return self._xy

    def export_frame(self) -> pd.DataFrame:
        """The data this card shows, as a table in the stored units.

        A graph gives the samples inside its visible x-range, a bar card
        the values of its bars, an XY card its points. Empty if the card
        draws nothing.
        """
        if self._chart is not None:
            return self._chart.visible_frame()
        if self._bar is not None:
            return self._bar.frame()
        if self._xy is not None:
            return self._xy.frame()
        return pd.DataFrame()

    def export_content(self) -> str:
        """One sentence on what :meth:`export_frame` holds, for its heading."""
        if self._chart is not None:
            return tr("every sample of the stretch in view, one row per sample and lap")
        if self._bar is not None:
            cursor = self._bar.bar_cursor()
            if cursor is None:
                return tr("the mean of each channel over the lap, one row per lap")
            where = f"{cursor[0]:.0f} m" if cursor[1] == "distance" else f"{cursor[0]:.2f} s"
            return tr("the value of each channel at {where}, one row per lap").format(where=where)
        if self._xy is not None:
            return tr("every sample of the laps as a point, one row per sample and lap")
        return ""

    def export_window(self) -> tuple[float, float] | None:
        """The stretch of the x-axis a graph shows (``None``: the whole lap)."""
        chart = self._chart
        if chart is None or chart.x_is_auto():
            return None
        return chart.x_range()

    def export_part(self) -> export.Part:
        """This card for a picture: its title, what it draws and its plots."""
        return export.Part(
            caption=self.component.title,
            pixmap=self._body.grab(),
            hint=self._channels_lbl.text(),
        )

    # ---- helpers ------------------------------------------------------

    def _apply_active_style(self) -> None:
        border = "#52baff" if self._active else "#2b3641"
        fill = "#183044" if self._active else PANEL_COLOR
        self.setStyleSheet(f"#componentCard {{ border: 1px solid {border}; border-radius: 3px; }}")
        self._header.setStyleSheet(
            f"#componentHeader {{ background: {fill}; border-radius: 2px; }}"
        )

    def _refresh_channels_label(self) -> None:
        chans = self.component.channels
        summary = channels_summary(chans)
        self._channels_lbl.setText("" if summary == self.component.title else summary)
        # The column names, for whoever looks for them in a CSV.
        self._channels_lbl.set_hint(", ".join(chans))

    def _on_bar_toggled(self, checked: bool) -> None:
        self.component.options["at_cursor"] = checked
        if self._bar is not None:
            self._bar.set_at_cursor(None)
        self.options_changed.emit(self)

    def _on_overlay_toggled(self, checked: bool) -> None:
        self.component.options["overlay"] = bool(checked)
        if self._chart is not None:
            self._chart.set_overlay_mode(bool(checked))
        self.options_changed.emit(self)

    def _on_normalize_toggled(self, checked: bool) -> None:
        self.component.options["normalize"] = bool(checked)
        if self._chart is not None:
            self._chart.set_normalize(bool(checked))
        self.options_changed.emit(self)


# ---------------------------------------------------------------------------
# Worksheet page
# ---------------------------------------------------------------------------


class _WorksheetPage(QScrollArea):
    """One worksheet tab: a scroll area around a splitter of cards.

    The page carries its :class:`Worksheet`. The tab therefore never
    translates a tab index into a position in the model: whatever the
    user does to the tab bar, the page still knows which worksheet it
    shows.
    """

    def __init__(
        self,
        worksheet: Worksheet,
        cards: list[_ComponentCard],
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.worksheet = worksheet
        self.cards: list[_ComponentCard] = list(cards)
        self.setWidgetResizable(True)
        self.setFrameShape(QFrame.Shape.NoFrame)
        # Always there, so the plots are as wide whether the cards fit
        # the page or not and line up with the delta strip above.
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOn)

        host = QWidget(self)
        vbox = QVBoxLayout(host)
        vbox.setContentsMargins(0, 0, 0, 0)
        vbox.setSpacing(0)

        self.splitter = QSplitter(Qt.Orientation.Vertical, host)
        self.splitter.setChildrenCollapsible(False)
        self.splitter.setHandleWidth(4)
        vbox.addWidget(self.splitter)

        self._placeholder: QLabel | None = None
        for card in self.cards:
            self.splitter.addWidget(card)
        if not self.cards:
            self._show_placeholder()

        self.setWidget(host)

    # Each of these changes one card and leaves the other widgets of the
    # page (and of every other page) exactly as they are.

    def _show_placeholder(self) -> None:
        placeholder = QLabel(
            tr("Use “+ Add” to place a chart on this tab."),
            self.splitter,
        )
        placeholder.setAlignment(Qt.AlignmentFlag.AlignCenter)
        placeholder.setStyleSheet(f"color: {MUTED_COLOR}; padding: 24px;")
        self.splitter.addWidget(placeholder)
        self._placeholder = placeholder

    def _index_of(self, card: _ComponentCard) -> int:
        for index, candidate in enumerate(self.cards):
            if candidate is card:
                return index
        raise ValueError("card is not on this worksheet")

    def add_card(self, card: _ComponentCard) -> None:
        """Append ``card`` below the existing ones."""
        if self._placeholder is not None:
            self._placeholder.setParent(None)
            self._placeholder.deleteLater()
            self._placeholder = None
        self.cards.append(card)
        self.splitter.addWidget(card)

    def remove_card(self, card: _ComponentCard) -> None:
        self.cards.pop(self._index_of(card))
        card.setParent(None)
        card.deleteLater()
        if not self.cards:
            self._show_placeholder()

    def move_card(self, card: _ComponentCard, new_index: int) -> None:
        self.cards.insert(new_index, self.cards.pop(self._index_of(card)))
        self.splitter.insertWidget(new_index, card)

    def replace_card(self, old: _ComponentCard, new: _ComponentCard) -> None:
        """Put ``new`` where ``old`` is, with the same height."""
        self.cards[self._index_of(old)] = new
        self.splitter.replaceWidget(self.splitter.indexOf(old), new)
        old.setParent(None)
        old.deleteLater()


# ---------------------------------------------------------------------------
# Workbook tab
# ---------------------------------------------------------------------------


class _ExportButton(QToolButton):
    """Keep the format and the menu arrow visible even between two open docks."""

    def __init__(self, label: str, extension: str, parent: QWidget) -> None:
        super().__init__(parent)
        self.extension = extension
        self.setText(label)
        self.setAccessibleName(label)
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
        self.setPopupMode(QToolButton.ToolButtonPopupMode.MenuButtonPopup)
        style_export_button(self)

    def minimumSizeHint(self) -> QSize:
        # Preserve Qt's allowance for the split menu, frame and padding.
        hint = self.sizeHint()
        if self.text() != self.extension:
            hint.setWidth(hint.width() - self.extra_label_width())
        return hint

    def extra_label_width(self) -> int:
        measure = self.fontMetrics().size
        flag = Qt.TextFlag.TextShowMnemonic
        return measure(flag, self.accessibleName()).width() - measure(flag, self.extension).width()


class WorkbookTab(QWidget):
    """The MoTeC-style Telemetry tab.

    Owns lap loading, the active :class:`Workbook` and one
    :class:`_WorksheetPage` per worksheet. Forwards cursor sync across
    every card and routes the :class:`ChannelsDock` selection to the
    *active* card.
    """

    def __init__(
        self,
        loader: LapLoader,
        signals: SignalBus,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._loader = loader
        self._signals = signals

        # Active workbook and where it comes from ("builtin:<name>" or
        # "user:<file name>"): the origin decides whether Save overwrites
        # a file or has to ask for a name first.
        self._legacy_tab: int | None = None
        self._workbook, self._origin, startup_problem = self._load_persisted_or_default()
        # ``True`` when the in-memory workbook diverges from the on
        # disk version (or has no on-disk version yet).
        self._dirty: bool = False
        self._active_card: _ComponentCard | None = None
        # True while the active card's channels are being shown in the
        # channels dock, so nothing that answers on the bus during that
        # push can be mistaken for an edit by the user.
        self._pushing_to_dock: bool = False
        self._dock: ChannelsDock | None = None
        self._readout: ChannelReadout | None = None
        # Lap state.
        self._requested_paths: list[Path] = []
        self._loaded_laps: dict[Path, LapTelemetry] = {}
        self._axis_kind: str = self._restore_axis_kind()
        # Graphs of a worksheet zoom and pan together (a view preference).
        self._link_x: bool = _as_bool(self._settings().value(_SETTINGS_LINK_X, True), True)
        self._purge_legacy_size_keys()
        # Overlay / Normalize of the single-chart dock this tab replaced.
        # Nothing reads them any more (they are per card now).
        self._settings().remove(_SETTINGS_OLD_CHARTS_DOCK)

        # ---- top toolbar ---------------------------------------------
        # Keep the working controls in view between the two docks. Rare
        # file actions live on Save and the selector already lists templates.
        toolbar = QWidget(self)
        tools = QHBoxLayout(toolbar)
        tools.setContentsMargins(0, 0, 0, 0)
        tools.setSpacing(6)
        self._wb_combo = QComboBox(toolbar)
        self._wb_combo.setAccessibleName(tr("View"))
        self._wb_combo.setSizeAdjustPolicy(
            QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon
        )
        self._wb_combo.setMinimumContentsLength(10)
        self._wb_combo.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
        self._wb_combo.setMinimumWidth(108)
        self._reload_workbook_combo()
        self._wb_combo.currentIndexChanged.connect(self._on_workbook_changed)
        tools.addWidget(self._wb_combo, 1)

        self._save_btn = QToolButton(toolbar)
        self._save_btn.setPopupMode(QToolButton.ToolButtonPopupMode.MenuButtonPopup)
        self._save_btn.setToolTip(
            tr("Save all tabs and charts in this view. The lap files stay separate.")
        )
        self._save_btn.clicked.connect(lambda: self._save_workbook(prompt_name=False))
        files = QMenu(self._save_btn)
        files.setToolTipsVisible(True)
        save_as = files.addAction(tr("Save as…"))
        save_as.setToolTip(tr("Save this view under another name."))
        save_as.triggered.connect(self._save_workbook_as)
        files.addSeparator()
        self._delete_action = files.addAction(tr("Delete"))
        self._delete_action.setToolTip(
            tr("Delete this saved view. Built-in views cannot be deleted.")
        )
        self._delete_action.triggered.connect(self._delete_workbook)
        self._save_btn.setMenu(files)
        tools.addWidget(self._save_btn)

        self._add_btn = QPushButton(tr("+ Add"), toolbar)
        self._add_btn.setStyleSheet("""
            QPushButton { color: #a5deff; background: #193449; border: 1px solid #3c789d;
                font-weight: 600; padding: 5px 20px 5px 10px; }
            QPushButton:hover, QPushButton:focus { background: #225074; color: white; }
        """)
        add = QMenu(self._add_btn)
        for label, kind in ((tr("Graph"), "graph"), (tr("Bar"), "bar"), (tr("XY scatter"), "xy")):
            add.addAction(label).triggered.connect(
                lambda _checked=False, k=kind: self._add_component(k)
            )
        add.addSeparator()
        add.addAction(tr("Tab")).triggered.connect(self._add_worksheet)
        self._add_btn.setMenu(add)
        tools.addWidget(self._add_btn)

        self._solo_page: _WorksheetPage | None = None
        self._solo_sizes: list[int] = []
        self._solo_btn = QPushButton(tr("Solo chart"), toolbar)
        self._solo_btn.setCheckable(True)
        self._solo_btn.setToolTip(tr("Enlarge the active chart. Press again to restore the tab."))
        self._solo_btn.setStyleSheet("""
            QPushButton { padding: 5px 7px; }
            QPushButton:checked { color: #a5deff; background: #183044; border-color: #52baff; }
        """)
        self._solo_btn.toggled.connect(self._toggle_solo)
        tools.addWidget(self._solo_btn)

        self._axis_combo = QComboBox(toolbar)
        self._axis_combo.setAccessibleName(tr("X-axis: ").strip())
        self._axis_combo.addItem(tr("Distance"), "distance")
        self._axis_combo.addItem(tr("Time"), "time")
        self._axis_combo.setCurrentIndex(0 if self._axis_kind == "distance" else 1)
        self._axis_combo.currentIndexChanged.connect(self._on_axis_changed)
        tools.addWidget(self._axis_combo)
        tools.addWidget(
            InfoButton(
                tr("Telemetry channels"),
                tr(
                    "Start with the six tabs or choose Blank view. Select a chart to change its "
                    "channels on the right. The blue outline marks the active chart for export. "
                    "Use + Add for another chart or tab. Save keeps all tabs and charts "
                    "together so you can reuse them with other laps."
                ),
            )
        )

        # ---- view strip: lap legend + view / export actions -------------
        self._view_strip = QWidget(self)
        view_row = QHBoxLayout(self._view_strip)
        view_row.setContentsMargins(4, 0, 0, 0)
        view_row.setSpacing(6)
        self._caption = QLabel(tr("No laps selected"), self._view_strip)
        self._caption.setStyleSheet("color: #a4b1bf;")
        self._caption.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
        view_row.addWidget(self._caption, 1)
        self._legend = LapLegend(self._view_strip)
        self._legend.hide()
        self._legend.setMinimumWidth(76)
        view_row.addWidget(self._legend, 1)

        self._delta_btn = QToolButton(self._view_strip)
        self._delta_btn.setText(tr("Δ time"))
        self._delta_btn.setToolTip(tr("Show or hide the time difference against L1."))
        self._delta_btn.setAccessibleName(self._delta_btn.toolTip())
        self._delta_btn.setCheckable(True)
        self._delta_btn.setChecked(True)
        self._delta_btn.setStyleSheet("""
            QToolButton { padding: 4px 6px; border: 1px solid #35495a; }
            QToolButton:checked { color: #a5deff; background: #183044; border-color: #438db8; }
            QToolButton:focus, QToolButton:hover { border-color: white; }
        """)
        self._delta_btn.hide()
        self._delta_btn.toggled.connect(self._sync_delta_strip)
        view_row.addWidget(self._delta_btn)

        self._link_chk = QCheckBox(tr("Link X"), self._view_strip)
        self._link_chk.setToolTip(tr("Zoom and pan all graphs on this tab together."))
        self._link_chk.setChecked(self._link_x)
        self._link_chk.toggled.connect(self._on_link_toggled)
        view_row.addWidget(self._link_chk)

        self._reset_zoom_btn = QPushButton(tr("Reset zoom"), self._view_strip)
        self._reset_zoom_btn.setToolTip(
            tr(
                "Show the whole lap on all graphs in this tab. Double-click a graph to "
                "reset its zoom."
            )
        )
        self._reset_zoom_btn.clicked.connect(self._reset_zoom)
        view_row.addWidget(self._reset_zoom_btn)

        # The button exports the active component; its arrow offers the
        # whole worksheet and, for tables, a row every few metres.
        self._export_png_btn = _ExportButton(tr("Export PNG\u2026"), "PNG", self._view_strip)
        self._export_png_btn.setToolTip(
            tr("Save an image of the active chart with the car, track, laps and lap times.")
        )
        self._export_png_btn.clicked.connect(self._action_export_png)
        png_menu = QMenu(self._export_png_btn)
        png_menu.addAction(tr("Active chart…"), self._action_export_png)
        png_menu.addAction(tr("Whole tab…"), self._action_export_worksheet_png)
        self._export_png_btn.setMenu(png_menu)
        view_row.addWidget(self._export_png_btn)

        self._export_csv_btn = _ExportButton(tr("Export CSV\u2026"), "CSV", self._view_strip)
        self._export_csv_btn.setToolTip(
            tr(
                "Save the active chart as a table with lap names, units and column details. "
                "Line graphs include each visible sample."
            )
        )
        self._export_csv_btn.clicked.connect(self._action_export_csv)
        csv_menu = QMenu(self._export_csv_btn)
        csv_menu.addAction(tr("Active chart · all visible samples…"), self._action_export_csv)
        step = f"{_COMPACT_STEP_M:g}"
        csv_menu.addAction(
            tr("Active chart · one row every {step} m…").format(step=step),
            lambda: self._action_export_compact(whole_worksheet=False),
        )
        csv_menu.addAction(
            tr("Whole tab · one row every {step} m…").format(step=step),
            lambda: self._action_export_compact(whole_worksheet=True),
        )
        self._export_csv_btn.setMenu(csv_menu)
        view_row.addWidget(self._export_csv_btn)

        # ---- notice strip ----------------------------------------------
        # Something the user has to know and that must not vanish with a
        # status-bar timeout (a saved workbook that could not be opened).
        self._notice = QFrame(self)
        self._notice.setObjectName("workbookNotice")
        self._notice.setStyleSheet(
            f"#workbookNotice {{ border: 1px solid {STATUS_ERROR_COLOR}; border-radius: 3px; }}"
        )
        notice_row = QHBoxLayout(self._notice)
        notice_row.setContentsMargins(8, 4, 4, 4)
        self._notice_lbl = QLabel("", self._notice)
        self._notice_lbl.setWordWrap(True)
        self._notice_lbl.setTextFormat(Qt.TextFormat.PlainText)
        notice_row.addWidget(self._notice_lbl, 1)
        notice_close = QToolButton(self._notice)
        notice_close.setText("×")
        notice_close.clicked.connect(self._hide_notice)
        notice_row.addWidget(notice_close)
        self._notice.hide()

        # ---- worksheet tabs ------------------------------------------
        # A QTabWidget keeps things simple; each tab is a
        # ``_WorksheetPage``.
        self._ws_tabs = QTabWidget(self)
        self._ws_tabs.setDocumentMode(True)
        self._ws_tabs.setMovable(True)
        self._ws_tabs.setTabsClosable(True)
        self._ws_tabs.tabCloseRequested.connect(self._on_close_worksheet)
        self._ws_tabs.currentChanged.connect(self._on_worksheet_changed)
        tab_bar = self._ws_tabs.tabBar()
        tab_bar.setDrawBase(False)
        tab_bar.setStyleSheet("""
            QTabBar::tab { background: #161d25; color: #b6c2ce; padding: 5px 7px;
                border-bottom: 2px solid #293440; }
            QTabBar::tab:hover { color: white; background: #212d3a; }
            QTabBar::tab:selected { color: #a5deff; background: #183044;
                border-bottom-color: #52baff; font-weight: 600; }
        """)
        tab_bar.tabMoved.connect(self._on_worksheet_moved)
        # Rename: double click on the tab, or its context menu.
        tab_bar.setToolTip(tr("Double-click a tab to rename it. Drag to reorder."))
        self._ws_tabs.tabBarDoubleClicked.connect(self._rename_worksheet)
        tab_bar.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        tab_bar.customContextMenuRequested.connect(self._on_tab_bar_menu)

        # ---- delta strip ---------------------------------------------
        # The time gained or lost against the reference lap is the same
        # whatever worksheet is on screen: one strip above them all, in
        # step with their zoom and their cursor.
        self._delta_strip = QWidget(self)
        strip_row = QHBoxLayout(self._delta_strip)
        self._delta_strip_row = strip_row
        scroll_bar = QApplication.style().pixelMetric(QStyle.PixelMetric.PM_ScrollBarExtent)
        strip_row.setContentsMargins(_CARD_INSET, 0, _CARD_INSET + scroll_bar, 0)
        self._delta_chart = MultiChannelChart(self._delta_strip, analysis=True)
        self._delta_chart.set_x_title_visible(False)
        self._delta_chart.set_axis_kind(self._axis_kind)
        strip_row.addWidget(self._delta_chart)
        self._delta_strip.setFixedHeight(_DELTA_STRIP_HEIGHT)
        self._delta_strip.hide()
        self._delta_chart.cursor_moved.connect(self._signals.cursor_moved)
        self._delta_chart.cursor_left.connect(self._on_chart_cursor_left)
        self._delta_chart.x_range_changed.connect(self._on_delta_zoomed)
        self._delta_chart.zoom_reset.connect(self._on_delta_zoom_reset)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(3)
        layout.addWidget(toolbar)
        layout.addWidget(self._view_strip)
        layout.addWidget(self._notice)
        layout.addWidget(self._delta_strip)
        layout.addWidget(self._ws_tabs, 1)

        # Build the pages, on the worksheet last used.
        self._rebuild_worksheet_tabs(select=self._restore_worksheet_index())
        self._refresh_dirty_indicator()
        if self._legacy_tab is not None:
            self._persist_active_workbook()
        if startup_problem:
            self._show_notice(startup_problem)

        # ---- signal wiring -------------------------------------------
        # The selection with the reference lap in front (see the bus).
        signals.laps_compared.connect(self._on_laps_selected)
        signals.channels_changed.connect(self._on_channels_changed)
        loader.lap_loaded.connect(self._on_lap_loaded)
        loader.lap_failed.connect(self._on_lap_failed)
        signals.cursor_moved.connect(self._on_external_cursor)
        signals.cursor_left.connect(self._on_external_cursor_left)
        # Another widget may set the axis kind (the track-map playback
        # switches everything to distance): follow it.
        signals.x_axis_changed.connect(self._on_external_axis_kind)

    # ------------------------------------------------------------------
    # Pages
    # ------------------------------------------------------------------

    def _pages(self) -> list[_WorksheetPage]:
        """The worksheet pages in tab order (the order on screen)."""
        widgets = (self._ws_tabs.widget(i) for i in range(self._ws_tabs.count()))
        return [page for page in widgets if isinstance(page, _WorksheetPage)]

    def _page_at(self, index: int) -> _WorksheetPage | None:
        page = self._ws_tabs.widget(index) if 0 <= index < self._ws_tabs.count() else None
        return page if isinstance(page, _WorksheetPage) else None

    def _current_page(self) -> _WorksheetPage | None:
        return self._page_at(self._ws_tabs.currentIndex())

    def _page_of(self, card: _ComponentCard) -> _WorksheetPage | None:
        for page in self._pages():
            if any(c is card for c in page.cards):
                return page
        return None

    def _all_cards(self) -> list[_ComponentCard]:
        return [card for page in self._pages() for card in page.cards]

    @property
    def _worksheet_widgets(self) -> dict[int, tuple[QSplitter, list[_ComponentCard]]]:
        """Tab index -> (splitter, cards), in tab order. A read-only view."""
        return {i: (page.splitter, page.cards) for i, page in enumerate(self._pages())}

    # ------------------------------------------------------------------
    # Persistence helpers
    # ------------------------------------------------------------------

    def _settings(self) -> QSettings:
        return app_settings()

    def _restore_axis_kind(self) -> str:
        val = self._settings().value(_SETTINGS_AXIS, "distance")
        return "time" if str(val) == "time" else "distance"

    def _restore_worksheet_index(self) -> int:
        settings = self._settings()
        legacy_layout = not settings.contains(_SETTINGS_VIEW_LAYOUT)
        if legacy_layout:
            settings.setValue(_SETTINGS_VIEW_LAYOUT, 1)
        if self._legacy_tab is not None:
            return self._legacy_tab
        index = settings_int(settings.value(_SETTINGS_WS_INDEX, 0), 0)
        # The old default's fourth tab was Brakes. In the new layout the
        # same index means Steering, so only remap the first time.
        if legacy_layout and self._origin == _builtin_key("Default") and index == 3:
            return _LEGACY_TAB["Brakes"]
        return index

    @staticmethod
    def _find_user_file(filename: str) -> Path | None:
        """The user workbook stored as ``filename``, if it is there.

        Falls back to a case-insensitive match: Windows treats
        ``Mine.json`` and ``mine.json`` as one file.
        """
        files = list_user_workbooks()
        for path in files:
            if path.name == filename:
                return path
        folded = filename.casefold()
        for path in files:
            if path.name.casefold() == folded:
                return path
        return None

    @staticmethod
    def _find_legacy_user_file(name: str) -> Path | None:
        """The file a setting of version 0.5.2 or earlier meant by ``name``.

        Those versions stored ``Workbook.name`` and derived the file
        name from it with a lossy replacement, so "Suspensión" was saved
        as ``Suspensi_n.json`` and never found again. Look at the file
        names first, then inside the files.
        """
        files = list_user_workbooks()
        for path in files:
            if path.stem == name or path.name == name:
                return path
        for path in files:
            with contextlib.suppress(WorkbookError):
                if load_workbook(path).name == name:
                    return path
        return None

    @staticmethod
    def _load_user_file(path: Path) -> Workbook:
        """Load a user workbook. Its display name is the file's stem."""
        workbook = load_workbook(path)
        workbook.name = path.stem
        return workbook

    def _load_persisted_or_default(self) -> tuple[Workbook, str, str | None]:
        """Return ``(workbook, origin, problem)`` for the last session.

        ``problem`` is a message for the user when the workbook saved
        last time is there but cannot be opened. The Default template is
        shown in that case; the file and the setting pointing at it are
        left as they are, so nothing is lost and the next start says so
        again until the user picks or repairs a workbook.
        """
        stored = str(self._settings().value(_SETTINGS_WORKBOOK, "") or "")
        path: Path | None = None
        if stored.startswith(_BUILTIN_PREFIX):
            name = stored[len(_BUILTIN_PREFIX) :]
            if name in builtin_template_names():
                return builtin_template(name), stored, None
        elif stored.startswith(_USER_PREFIX):
            path = self._find_user_file(stored[len(_USER_PREFIX) :])
        elif stored:
            path = self._find_legacy_user_file(stored)
            if path is None and stored in builtin_template_names():
                return builtin_template(stored), _builtin_key(stored), None
        if path is None:
            self._legacy_tab = _LEGACY_TAB.get(stored.removeprefix(_BUILTIN_PREFIX))
            return default_workbook(), _builtin_key("Default"), None
        try:
            return self._load_user_file(path), _user_key(path), None
        except Exception as exc:
            LOG.warning("could not open the saved workbook %s: %s", path, exc)
            problem = tr(
                "Could not open ‘{file}’ ({err}). The file is unchanged. Showing the standard view."
            ).format(file=path.name, err=exc)
            return default_workbook(), _builtin_key("Default"), problem

    def _persist_active_workbook(self) -> None:
        self._settings().setValue(_SETTINGS_WORKBOOK, self._origin)

    def _origin_path(self) -> Path | None:
        """The file of the active workbook, or ``None`` for a template."""
        if not self._origin.startswith(_USER_PREFIX):
            return None
        filename = self._origin[len(_USER_PREFIX) :]
        return self._find_user_file(filename) or user_workbook_path(Path(filename).stem)

    def _show_notice(self, text: str) -> None:
        self._notice_lbl.setText(text)
        self._notice.show()

    def _hide_notice(self) -> None:
        self._notice.hide()
        self._notice_lbl.setText("")

    # ------------------------------------------------------------------
    # Dirty / unsaved-changes tracking
    # ------------------------------------------------------------------

    def _mark_dirty(self) -> None:
        if self._dirty:
            return
        self._dirty = True
        self._refresh_dirty_indicator()

    def _mark_clean(self) -> None:
        self._dirty = False
        self._refresh_dirty_indicator()

    def _refresh_dirty_indicator(self) -> None:
        # Save button: append a bullet when there are unsaved changes.
        base = tr("Save")
        self._save_btn.setText(f"{base} •" if self._dirty else base)
        # Only a workbook that lives in a file can be deleted.
        self._delete_action.setEnabled(self._origin.startswith(_USER_PREFIX))
        self._wb_combo.setToolTip(self._workbook.name)

    def _confirm_discard_if_dirty(self) -> bool:
        """Prompt the user before discarding unsaved workbook edits.

        Returns ``True`` when it is safe to proceed (saved or
        explicitly discarded), ``False`` when the user cancelled.
        """
        if not self._dirty:
            return True
        resp = QMessageBox.question(
            self,
            tr("Unsaved view"),
            tr("Save changes to ‘{n}’ before switching views?").format(n=self._workbook.name),
            QMessageBox.StandardButton.Save
            | QMessageBox.StandardButton.Discard
            | QMessageBox.StandardButton.Cancel,
        )
        if resp == QMessageBox.StandardButton.Cancel:
            return False
        if resp == QMessageBox.StandardButton.Save:
            return self._save_workbook(prompt_name=False)
        # Discard.
        return True

    def _ask_save_target(self) -> Path | None:
        """Ask for a workbook name and return the file to write, or ``None``.

        Keeps asking until the name is usable or the user gives up: the
        name of a built-in template is refused, and a name that belongs
        to another saved workbook needs an explicit "replace it".
        """
        current = self._origin_path()
        if current is not None:
            suggestion = self._workbook.name
        else:
            suggestion = tr("{n} (copy)").format(n=self._workbook.name)
        while True:
            text, ok = QInputDialog.getText(
                self,
                tr("Save view"),
                tr("View name"),
                text=suggestion,
            )
            name = text.strip()
            if not ok or not name:
                return None
            suggestion = name
            if is_builtin_template_name(name):
                QMessageBox.warning(
                    self,
                    tr("Save view"),
                    tr("‘{n}’ is reserved for a built-in view. Choose another name.").format(
                        n=name
                    ),
                )
                continue
            target = user_workbook_path(name)
            if target.exists() and (current is None or not _same_file(target, current)):
                resp = QMessageBox.question(
                    self,
                    tr("Save view"),
                    tr("A view named ‘{n}’ already exists. Replace it?").format(n=target.stem),
                )
                if resp != QMessageBox.StandardButton.Yes:
                    continue
            return target

    def _save_workbook(self, *, prompt_name: bool) -> bool:
        """Persist the active workbook to disk.

        A workbook that lives in a user file is written back to that
        file. A built-in template (or ``prompt_name``, the "Save as…"
        button) asks for a name first. Returns ``True`` when the file
        was written; on any other outcome nothing changes, not even the
        workbook's name.
        """
        path = None if prompt_name else self._origin_path()
        if path is None:
            path = self._ask_save_target()
            if path is None:
                return False
        previous_name = self._workbook.name
        # The display name of a saved workbook is its file's stem.
        self._workbook.name = path.stem
        try:
            save_user_workbook(self._workbook, path)
        except Exception as exc:
            self._workbook.name = previous_name
            QMessageBox.warning(
                self,
                tr("Save view"),
                tr("Failed to save: {err}").format(err=exc),
            )
            return False
        previous_origin = self._origin
        self._origin = _user_key(self._find_user_file(path.name) or path)
        if self._origin != previous_origin:
            # Same cards on screen, new identity: the heights go with it.
            self._copy_persisted_sizes(previous_origin, self._origin)
        self._hide_notice()
        self._mark_clean()
        self._signals.status_message.emit(
            tr("Saved view ‘{n}’.").format(n=self._workbook.name),
            4000,
        )
        self._reload_workbook_combo()
        self._persist_active_workbook()
        return True

    def _delete_workbook(self) -> None:
        """Delete the active saved workbook (after asking) and show Default."""
        path = self._origin_path()
        if path is None:
            return  # a template: nothing on disk
        name = self._workbook.name
        resp = QMessageBox.question(
            self,
            tr("Delete view"),
            tr("Delete the saved view ‘{n}’? This cannot be undone.").format(n=name),
        )
        if resp != QMessageBox.StandardButton.Yes:
            return
        try:
            delete_user_workbook(path)
        except Exception as exc:
            QMessageBox.warning(
                self,
                tr("Delete view"),
                tr("Could not delete the view ({err}).").format(err=exc),
            )
            return
        # Its stored splitter heights go with it.
        self._settings().remove(self._sizes_group(self._origin))
        self._activate_workbook(default_workbook(), _builtin_key("Default"))
        self._reload_workbook_combo()
        self._signals.status_message.emit(tr("Deleted view ‘{n}’.").format(n=name), 4000)

    def flush_on_close(self, event=None) -> bool:
        """Offer to save unsaved changes when the main window closes.

        Called from :meth:`MainWindow.closeEvent`. Returns ``True``
        when shutdown should proceed; ``False`` when the user chose
        Cancel (in which case the caller should ``event.ignore()``).
        """
        if not self._dirty:
            return True
        resp = QMessageBox.question(
            self,
            tr("Unsaved view"),
            tr("Save changes to ‘{n}’ before closing?").format(n=self._workbook.name),
            QMessageBox.StandardButton.Save
            | QMessageBox.StandardButton.Discard
            | QMessageBox.StandardButton.Cancel,
        )
        if resp == QMessageBox.StandardButton.Cancel:
            if event is not None:
                event.ignore()
            return False
        if resp == QMessageBox.StandardButton.Save:
            return self._save_workbook(prompt_name=False)
        return True

    # ------------------------------------------------------------------
    # Worksheet / component construction
    # ------------------------------------------------------------------

    def _rebuild_worksheet_tabs(self, select: int | None = None) -> None:
        """Rebuild every page from the model and show worksheet ``select``."""
        self._solo_btn.setChecked(False)
        tabs = self._ws_tabs
        tabs.blockSignals(True)
        try:
            while tabs.count():
                w = tabs.widget(0)
                tabs.removeTab(0)
                if w is not None:
                    w.deleteLater()
            self._active_card = None

            if not self._workbook.worksheets:
                # Ensure at least one empty worksheet exists so users have
                # somewhere to drop a component.
                self._workbook.worksheets.append(Worksheet(title=tr("Tab 1")))

            for idx, ws in enumerate(self._workbook.worksheets):
                tabs.addTab(self._build_worksheet_page(ws, sizes_index=idx), ws.title)
            if select is not None and 0 <= select < tabs.count():
                tabs.setCurrentIndex(select)
        finally:
            tabs.blockSignals(False)
        # The tab signals were blocked, so nothing has recorded the
        # worksheet on screen or chosen an active card on it yet.
        self._on_worksheet_changed(tabs.currentIndex())

    def _build_worksheet_page(
        self, ws: Worksheet, *, sizes_index: int | None = None
    ) -> _WorksheetPage:
        """Build the page of ``ws``; ``sizes_index`` restores stored heights."""
        cards = [self._make_card(comp) for comp in ws.components]
        page = _WorksheetPage(ws, cards)
        if cards and sizes_index is not None:
            page.splitter.setSizes(self._restore_splitter_sizes(sizes_index, len(cards)))
        # Persist splitter sizes whenever the user drags a handle. The
        # index is looked up at that moment: the tab may have moved.
        page.splitter.splitterMoved.connect(
            lambda _pos, _handle, p=page: self._persist_splitter_sizes(
                self._ws_tabs.indexOf(p), p.splitter.sizes()
            )
        )
        return page

    def _make_card(self, comp: Component) -> _ComponentCard:
        card = _ComponentCard(comp, parent=self)
        card.activated.connect(self._on_card_activated)
        card.remove_requested.connect(self._on_card_remove)
        card.move_requested.connect(self._on_card_move)
        card.edit_requested.connect(self._on_card_edit)
        card.options_changed.connect(self._on_card_options_changed)
        # Push current lap / axis state so newly-created cards render
        # immediately even mid-session.
        card.set_axis_kind(self._axis_kind)
        laps = self._ordered_loaded_laps()
        if laps:
            self._update_card(card, lambda: card.set_laps(laps))
        chart = card.chart()
        if chart is not None:
            chart.cursor_moved.connect(self._signals.cursor_moved)
            chart.cursor_left.connect(self._on_chart_cursor_left)
            chart.x_range_changed.connect(
                lambda lo, hi, c=card: self._on_card_zoomed(c, float(lo), float(hi))
            )
            chart.zoom_reset.connect(lambda c=card: self._on_card_zoom_reset(c))
        return card

    def _update_card(self, card: _ComponentCard, update: Callable[[], None]) -> bool:
        """Run ``update`` on ``card``; a failure stays on that card.

        The error is logged, shown on the card and announced once in the
        status bar. Returns ``True`` when the update went through.
        """
        try:
            update()
        except Exception as exc:
            LOG.exception("component %r could not be updated", card.component.title)
            if card.error() is None:
                self._signals.status_message.emit(
                    tr("Could not update chart ‘{title}’ ({error}).").format(
                        title=card.component.title,
                        error=exc,
                    ),
                    8000,
                )
            card.set_error(str(exc) or type(exc).__name__)
            return False
        card.set_error(None)
        return True

    # ------------------------------------------------------------------
    # Toolbar handlers
    # ------------------------------------------------------------------

    def _reload_workbook_combo(self) -> None:
        """List the templates and the saved workbooks; select the active one."""
        combo = self._wb_combo
        combo.blockSignals(True)
        try:
            combo.clear()
            builtins = set()
            for name in builtin_template_names():
                title = builtin_view_title(name)
                builtins.add(title.casefold())
                combo.addItem(title, _builtin_key(name))
            files = list_user_workbooks()
            if files:
                combo.insertSeparator(combo.count())
            for path in files:
                # Older files or a language change may cause a name clash.
                label = path.stem
                if label.casefold() in builtins:
                    label = tr("{name} (saved)").format(name=label)
                combo.addItem(label, _user_key(path))
            combo.setCurrentIndex(combo.findData(self._origin))
        finally:
            combo.blockSignals(False)

    def _reselect_origin(self) -> None:
        """Point the combo back at the active workbook, without side effects."""
        combo = self._wb_combo
        combo.blockSignals(True)
        try:
            combo.setCurrentIndex(combo.findData(self._origin))
        finally:
            combo.blockSignals(False)

    def _open_origin(self, origin: str) -> Workbook:
        """Load the workbook ``origin`` names (may raise)."""
        if origin.startswith(_BUILTIN_PREFIX):
            return builtin_template(origin[len(_BUILTIN_PREFIX) :])
        filename = origin[len(_USER_PREFIX) :]
        path = self._find_user_file(filename)
        if path is None:
            raise WorkbookError(f"{filename} is no longer in the workbooks folder")
        return self._load_user_file(path)

    def _activate_workbook(self, workbook: Workbook, origin: str) -> None:
        """Make ``workbook`` the active one and show it, clean."""
        self._workbook = workbook
        self._origin = origin
        self._rebuild_worksheet_tabs()
        self._persist_active_workbook()
        self._hide_notice()
        self._mark_clean()
        self._reselect_origin()

    def _on_workbook_changed(self, index: int) -> None:
        origin = self._wb_combo.itemData(index) if index >= 0 else None
        if not isinstance(origin, str) or origin == self._origin:
            return
        # Guard against losing unsaved edits when the user picks a
        # different workbook from the combo. If they cancel we restore
        # the combo's previous selection.
        if not self._confirm_discard_if_dirty():
            self._reselect_origin()
            return
        try:
            workbook = self._open_origin(origin)
        except Exception as exc:
            QMessageBox.warning(
                self,
                tr("View"),
                tr("Could not open the view ({err}).").format(err=exc),
            )
            # The workbook on screen is still the previous one.
            self._reselect_origin()
            return
        self._activate_workbook(workbook, origin)

    def _save_workbook_as(self) -> None:
        # "Save as…" always asks for a name, so the user can fork a
        # workbook even when the active one already has a file.
        self._save_workbook(prompt_name=True)

    def _on_axis_changed(self, index: int) -> None:
        kind = self._axis_combo.itemData(index) or "distance"
        if kind == self._axis_kind:
            return
        self._apply_axis_kind(kind)
        self._signals.x_axis_changed.emit(kind)
        # The axis kind is a view preference, not part of the workbook:
        # it goes to the settings and does not mark the workbook dirty.
        self._settings().setValue(_SETTINGS_AXIS, kind)

    def axis_kind(self) -> str:
        """The x-axis kind in use: ``"distance"`` or ``"time"``.

        Restored from the settings before anything listens on the bus,
        so whoever owns the bus can read it here once the window is
        wired and announce it.
        """
        return self._axis_kind

    def _apply_axis_kind(self, kind: str) -> None:
        self._axis_kind = kind
        if self._readout is not None:
            self._readout.set_cursor(kind, None)
        for card in self._all_cards():
            self._update_card(card, partial(card.set_axis_kind, kind))
        self._delta_chart.set_axis_kind(kind)
        self._sync_delta_strip()

    def _sync_delta_strip(self) -> None:
        """Show the delta strip when there is a delta: two laps, by distance."""
        available = self._delta_chart.has_delta()
        self._delta_btn.setVisible(available)
        self._delta_strip.setVisible(available and self._delta_btn.isChecked())
        self._fit_export_labels()
        self._fit_delta_strip()

    def _fit_delta_strip(self) -> None:
        """Make the strip's plot as wide as the plots of the cards under it.

        The cards sit inside a frame, a margin and a scroll bar whose
        widths depend on the style: measured, not assumed, so that one
        crosshair is one straight line from the strip down the page.
        """
        charts = [c for c in self._page_charts(self._current_page()) if c.isVisible()]
        if not charts or not self._delta_strip.isVisible():
            return
        reference = charts[0]
        left = reference.mapTo(self, QPoint(0, 0)).x() - self._delta_strip.x()
        right = self._delta_strip.width() - left - reference.width()
        margins = (max(left, 0), 0, max(right, 0), 0)
        current = self._delta_strip_row.contentsMargins()
        if (current.left(), current.right()) != (margins[0], margins[2]):
            self._delta_strip_row.setContentsMargins(*margins)

    def _fit_export_labels(self) -> None:
        """Shorten both buttons together and return the space to the lap legend."""
        buttons = (self._export_png_btn, self._export_csv_btn)
        available = self._view_strip.width() - self._view_strip.minimumSizeHint().width()
        compact = self.width() < 660 or available < sum(
            button.extra_label_width() for button in buttons
        )
        for button in buttons:
            text = button.extension if compact else button.accessibleName()
            if button.text() != text:
                button.setText(text)

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._fit_export_labels()
        # Once the cards have their new width.
        QTimer.singleShot(0, self, self._fit_delta_strip)

    def _on_external_axis_kind(self, kind: str) -> None:
        """The axis kind was set elsewhere on the bus: follow it.

        Cursor positions on the bus are in the unit of that kind, so a
        tab left on the other kind would put its crosshair in the wrong
        place. The user's own choice is what is stored in the settings,
        so a temporary switch (the track-map playback) is not kept.
        """
        if kind not in ("distance", "time") or kind == self._axis_kind:
            return
        self._axis_combo.blockSignals(True)
        try:
            self._axis_combo.setCurrentIndex(self._axis_combo.findData(kind))
        finally:
            self._axis_combo.blockSignals(False)
        self._apply_axis_kind(kind)

    # ------------------------------------------------------------------
    # Zoom: link across a worksheet, reset
    # ------------------------------------------------------------------

    @staticmethod
    def _page_charts(page: _WorksheetPage | None) -> list[MultiChannelChart]:
        if page is None:
            return []
        return [chart for chart in (card.chart() for card in page.cards) if chart is not None]

    def _on_card_zoomed(self, card: _ComponentCard, lo: float, hi: float) -> None:
        """The user zoomed or panned ``card``; with Link X its worksheet follows."""
        if not self._link_x:
            return
        page = self._page_of(card)
        for chart in self._page_charts(page):
            if chart is not card.chart():
                chart.set_x_range(lo, hi)
        if page is self._current_page():
            self._delta_chart.set_x_range(lo, hi)

    def _on_card_zoom_reset(self, card: _ComponentCard) -> None:
        """The user double-clicked ``card``; with Link X its worksheet follows."""
        if not self._link_x:
            return
        page = self._page_of(card)
        for chart in self._page_charts(page):
            if chart is not card.chart():
                chart.reset_zoom()
        if page is self._current_page():
            self._delta_chart.reset_zoom()

    def _on_delta_zoomed(self, lo: float, hi: float) -> None:
        """The user zoomed the delta strip; with Link X the worksheet on screen follows."""
        if not self._link_x:
            return
        for chart in self._page_charts(self._current_page()):
            chart.set_x_range(lo, hi)

    def _on_delta_zoom_reset(self) -> None:
        if not self._link_x:
            return
        for chart in self._page_charts(self._current_page()):
            chart.reset_zoom()

    def _align_delta_strip(self) -> None:
        """With Link X, give the delta strip the zoom of the worksheet on screen."""
        if not self._link_x:
            return
        charts = self._page_charts(self._current_page())
        if not charts:
            return
        if charts[0].x_is_auto():
            self._delta_chart.reset_zoom()
        else:
            window = charts[0].x_range()
            if window is not None:
                self._delta_chart.set_x_range(*window)

    def _align_page(self, page: _WorksheetPage, source: MultiChannelChart | None = None) -> None:
        """Give every graph of ``page`` the x-range of ``source``.

        ``source`` defaults to the active card's graph if it is on the
        page, else the first graph.
        """
        charts = self._page_charts(page)
        if source is None:
            active = self._active_card.chart() if self._active_card is not None else None
            source = active if any(active is chart for chart in charts) else None
        if source is None and charts:
            source = charts[0]
        if source is None:
            return
        window = None if source.x_is_auto() else source.x_range()
        for chart in charts:
            if chart is source:
                continue
            if window is None:
                chart.reset_zoom()
            else:
                chart.set_x_range(*window)
        if page is self._current_page():
            self._align_delta_strip()

    def _join_page_zoom(
        self,
        page: _WorksheetPage,
        card: _ComponentCard,
        *,
        leaving: _ComponentCard | None = None,
    ) -> None:
        """With Link X, a card about to join ``page`` takes the page's zoom.

        Only the newcomer changes. ``leaving`` is the card it replaces,
        whose graph is not a reference for the others.
        """
        chart = card.chart()
        if not self._link_x or chart is None:
            return
        gone = leaving.chart() if leaving is not None else None
        for other in self._page_charts(page):
            if other is chart or other is gone:
                continue
            window = None if other.x_is_auto() else other.x_range()
            if window is not None:
                chart.set_x_range(*window)
            return

    def _on_link_toggled(self, checked: bool) -> None:
        self._link_x = bool(checked)
        self._settings().setValue(_SETTINGS_LINK_X, self._link_x)
        if self._link_x:
            for page in self._pages():
                self._align_page(page)

    def _reset_zoom(self) -> None:
        """Show the whole lap on every graph of the worksheet on screen."""
        for chart in self._page_charts(self._current_page()):
            chart.reset_zoom()
        self._delta_chart.reset_zoom()

    # ------------------------------------------------------------------
    # Export of the active card
    # ------------------------------------------------------------------

    def _export_laps(self) -> list[LapTelemetry]:
        return self._ordered_loaded_laps()

    def _reading_lines(self, cards: Sequence[_ComponentCard], n_laps: int) -> list[str]:
        """How to read the graphs of ``cards``, for the heading of their picture."""
        charts = [chart for chart in (card.chart() for card in cards) if chart is not None]
        return export.reading_lines(
            splits=any(chart.split_positions() for chart in charts),
            strips=any(chart.has_strips() for chart in charts),
            overlaid_laps=n_laps > 1 and any(chart.has_shared_rows() for chart in charts),
        )

    def _axis_line(self, card: _ComponentCard | None) -> str:
        """What the x-axis is, for the heading of an export of ``card``."""
        if card is not None and card.chart() is None:
            return ""  # bars and XY clouds have no x-axis of the lap
        window = card.export_window() if card is not None else None
        if card is None:
            charts = self._page_charts(self._current_page())
            if charts and not charts[0].x_is_auto():
                window = charts[0].x_range()
        return export.axis_line(self._axis_kind, window)

    def export_active_card_png(self, path: str | Path) -> bool:
        """Write a picture of the active card to ``path``. True on success.

        The picture is the card's plots under a heading that says what
        they are: title, car and track, the x-axis, and every lap with
        its colour, line style and time.
        """
        card = self._active_card
        if card is None:
            return False
        laps = export.lap_lines(self._export_laps())
        lines = [
            export.context_line(laps),
            self._axis_line(card),
            *self._reading_lines([card], len(laps)),
        ]
        # The title is the heading of the picture: not repeated over the plots.
        part = replace(card.export_part(), caption="")
        image = export.compose_image(card.component.title, lines, laps, [part])
        return export.save_png(image, path)

    def export_worksheet_png(self, path: str | Path) -> bool:
        """Write a picture of the worksheet on screen: the delta and every card."""
        page = self._current_page()
        if page is None or not page.cards:
            return False
        # A hidden chart defers updates. Show all the plots for this synchronous
        # render so the exported image always represents the current laps.
        solo = self._solo_btn.isChecked()
        if solo:
            self._solo_btn.setChecked(False)
        try:
            return self._render_worksheet(page, path)
        finally:
            if solo:
                self._solo_btn.setChecked(True)

    def _render_worksheet(self, page: _WorksheetPage, path: str | Path) -> bool:
        laps = export.lap_lines(self._export_laps())
        parts: list[export.Part] = []
        if self._delta_strip.isVisible():
            parts.append(
                export.Part(
                    caption=tr("Δt vs ref [s]"),
                    pixmap=self._delta_chart.grab(),
                    hint=tr("above zero the lap is behind the reference lap, below zero ahead"),
                )
            )
        parts.extend(card.export_part() for card in page.cards)
        title = f"{self._workbook.name} · {page.worksheet.title}"
        lines = [
            export.context_line(laps),
            self._axis_line(None),
            *self._reading_lines(page.cards, len(laps)),
        ]
        image = export.compose_image(title, lines, laps, parts)
        return export.save_png(image, path)

    def export_active_card_csv(self, path: str | Path) -> int:
        """Write the data the active card shows to ``path`` as a described CSV.

        The table is in the units shown, under ``#`` lines that say what
        it holds (see :mod:`lfs_telemetry.studio.export`). Returns the
        number of rows written; ``0`` means there was nothing to export
        and no file was created.
        """
        card = self._active_card
        if card is None:
            return 0
        stored = card.export_frame()
        if stored.empty:
            return 0
        keys = {
            "lap": export.lap_column(),
            "distance_m": export.x_column("distance"),
            "time_s": export.x_column("time"),
        }
        table, columns = export.shown_table(stored, keys)
        laps = export.lap_lines(self._export_laps())
        lines = export.preamble(
            title=card.component.title,
            content=card.export_content(),
            laps=laps,
            axis=self._axis_line(card),
            columns=columns,
        )
        return export.write_csv(path, table, lines)

    def export_compact_csv(self, path: str | Path, *, whole_worksheet: bool) -> int:
        """Write the graphs' channels one row every few metres, with time and delta.

        Of the active card, or of every graph of the worksheet on screen.
        Returns the rows written; ``0`` when there is nothing to write
        (no laps, no graph channels, or laps without position).
        """
        page = self._current_page()
        cards = list(page.cards) if (whole_worksheet and page is not None) else [self._active_card]
        graphs = [card for card in cards if card is not None and card.chart() is not None]
        channels = list(dict.fromkeys(ch for card in graphs for ch in card.component.channels))
        laps = self._export_laps()
        if not graphs or not channels or not laps:
            return 0
        window = graphs[0].export_window()
        table, columns = export.compact_table(laps, channels, _COMPACT_STEP_M, window)
        if table.empty:
            return 0
        if whole_worksheet and page is not None:
            title = f"{self._workbook.name} · {page.worksheet.title}"
        else:
            title = graphs[0].component.title
        step = f"{_COMPACT_STEP_M:g}"
        lines = export.preamble(
            title=title,
            content=tr(
                "one row for every {step} m of each lap: the mean of each channel over "
                "the step, the lap clock and the time lost or gained to the reference lap"
            ).format(step=step),
            laps=export.lap_lines(laps),
            axis=export.axis_line("distance", window),
            columns=columns,
            notes=[
                tr(
                    "A yes/no column is 1 when it was on at any moment of the step; "
                    "a gear is the one engaged at the end of the step."
                )
            ],
        )
        return export.write_csv(path, table, lines)

    def _export_path(self, card: _ComponentCard, suffix: str) -> str:
        """Suggested file for an export: next to the first lap, named after the card."""
        stem = Path(workbook_filename(card.component.title)).stem
        folder = self._requested_paths[0].parent if self._requested_paths else Path()
        return str(folder / f"{stem}{suffix}")

    def _action_export_png(self) -> None:
        card = self._active_card
        if card is None:
            QMessageBox.information(self, tr("Export"), tr("Select a chart to export first."))
            return
        chosen, _filter = QFileDialog.getSaveFileName(
            self,
            tr("Export chart as PNG"),
            self._export_path(card, ".png"),
            tr("PNG image (*.png)"),
        )
        if not chosen:
            return
        path = Path(chosen)
        if path.suffix.lower() != ".png":
            path = path.with_name(path.name + ".png")
        if self.export_active_card_png(path):
            self._signals.status_message.emit(
                tr("Exported ‘{title}’ to {path}.").format(title=card.component.title, path=path),
                5000,
            )
        else:
            QMessageBox.warning(self, tr("Export"), tr("Could not write {path}.").format(path=path))

    def _action_export_worksheet_png(self) -> None:
        page = self._current_page()
        if page is None or not page.cards:
            QMessageBox.information(self, tr("Export"), tr("This tab has nothing to export yet."))
            return
        stem = Path(workbook_filename(page.worksheet.title)).stem
        folder = self._requested_paths[0].parent if self._requested_paths else Path()
        chosen, _filter = QFileDialog.getSaveFileName(
            self,
            tr("Export tab as PNG"),
            str(folder / f"{stem}.png"),
            tr("PNG image (*.png)"),
        )
        if not chosen:
            return
        path = Path(chosen)
        if path.suffix.lower() != ".png":
            path = path.with_name(path.name + ".png")
        if self.export_worksheet_png(path):
            self._signals.status_message.emit(
                tr("Exported ‘{title}’ to {path}.").format(title=page.worksheet.title, path=path),
                5000,
            )
        else:
            QMessageBox.warning(self, tr("Export"), tr("Could not write {path}.").format(path=path))

    def _action_export_compact(self, *, whole_worksheet: bool) -> None:
        page = self._current_page()
        card = self._active_card
        if self._axis_kind != "distance":
            QMessageBox.information(
                self,
                tr("Export"),
                tr("A table by distance needs the x-axis set to Distance."),
            )
            return
        if whole_worksheet:
            title = page.worksheet.title if page is not None else ""
        else:
            title = card.component.title if card is not None else ""
        stem = Path(workbook_filename(title or "export")).stem
        folder = self._requested_paths[0].parent if self._requested_paths else Path()
        probe = folder / f"{stem}_{_COMPACT_STEP_M:g}m.csv"
        chosen, _filter = QFileDialog.getSaveFileName(
            self,
            tr("Export a table by distance as CSV"),
            str(probe),
            tr("CSV file (*.csv)"),
        )
        if not chosen:
            return
        path = Path(chosen)
        if path.suffix.lower() != ".csv":
            path = path.with_name(path.name + ".csv")
        try:
            rows = self.export_compact_csv(path, whole_worksheet=whole_worksheet)
        except OSError as exc:
            QMessageBox.warning(
                self, tr("Export"), tr("Could not write {path}.").format(path=path) + f"\n{exc}"
            )
            return
        if rows == 0:
            QMessageBox.information(
                self,
                tr("Export"),
                tr("Load a lap and select channels before exporting."),
            )
            return
        self._signals.status_message.emit(
            tr("Exported ‘{title}’ to {path}.").format(title=title, path=path), 5000
        )

    def _action_export_csv(self) -> None:
        card = self._active_card
        if card is None:
            QMessageBox.information(self, tr("Export"), tr("Select a chart to export first."))
            return
        if card.export_frame().empty:
            QMessageBox.information(
                self,
                tr("Export"),
                tr("Load a lap and select channels before exporting."),
            )
            return
        chosen, _filter = QFileDialog.getSaveFileName(
            self,
            tr("Export chart data as CSV"),
            self._export_path(card, ".csv"),
            tr("CSV file (*.csv)"),
        )
        if not chosen:
            return
        path = Path(chosen)
        if path.suffix.lower() != ".csv":
            path = path.with_name(path.name + ".csv")
        try:
            self.export_active_card_csv(path)
        except OSError as exc:
            QMessageBox.warning(
                self, tr("Export"), tr("Could not write {path}.").format(path=path) + f"\n{exc}"
            )
            return
        self._signals.status_message.emit(
            tr("Exported ‘{title}’ to {path}.").format(title=card.component.title, path=path),
            5000,
        )

    def _add_worksheet(self) -> None:
        name, ok = QInputDialog.getText(
            self,
            tr("New tab"),
            tr("Tab name"),
            text=tr("Tab {n}").format(n=len(self._workbook.worksheets) + 1),
        )
        if not ok or not name.strip():
            return
        ws = Worksheet(title=name.strip())
        self._workbook.worksheets.append(ws)
        # Only the new page is built; switching to it activates it.
        index = self._ws_tabs.addTab(self._build_worksheet_page(ws), ws.title)
        self._ws_tabs.setCurrentIndex(index)
        self._mark_dirty()

    def _rename_worksheet(self, index: int) -> None:
        """Ask for a new title for the worksheet at tab ``index``."""
        page = self._page_at(index)
        if page is None:
            return  # a double click on the empty part of the tab bar
        text, ok = QInputDialog.getText(
            self,
            tr("Rename tab"),
            tr("Tab name"),
            text=page.worksheet.title,
        )
        name = text.strip()
        if not ok or not name or name == page.worksheet.title:
            return
        page.worksheet.title = name
        self._ws_tabs.setTabText(index, name)
        self._mark_dirty()

    def _on_tab_bar_menu(self, pos) -> None:
        tab_bar = self._ws_tabs.tabBar()
        index = tab_bar.tabAt(pos)
        if index < 0:
            return
        menu = QMenu(self)
        rename = menu.addAction(tr("Rename tab…"))
        close = menu.addAction(tr("Close tab"))
        chosen = self._popup(menu, tab_bar.mapToGlobal(pos))
        if chosen is rename:
            self._rename_worksheet(index)
        elif chosen is close:
            self._on_close_worksheet(index)

    @staticmethod
    def _popup(menu: QMenu, global_pos) -> QAction | None:
        """Show ``menu`` and return the action picked (a seam for tests)."""
        return menu.exec(global_pos)

    def _on_close_worksheet(self, index: int) -> None:
        page = self._page_at(index)
        if page is None:
            return
        if self._ws_tabs.count() <= 1:
            QMessageBox.information(
                self,
                tr("Tab"),
                tr("A view needs at least one tab."),
            )
            return
        ws = page.worksheet
        resp = QMessageBox.question(
            self,
            tr("Close tab"),
            tr("Remove the tab ‘{n}’ from this view?").format(n=ws.title),
        )
        if resp != QMessageBox.StandardButton.Yes:
            return
        self._workbook.worksheets[:] = [w for w in self._workbook.worksheets if w is not ws]
        self._drop_persisted_sizes(index)
        # Only this page goes; Qt keeps the user on the worksheet they
        # were looking at when it survives.
        self._ws_tabs.removeTab(index)
        page.deleteLater()
        self._on_worksheet_changed(self._ws_tabs.currentIndex())
        self._mark_dirty()

    def _on_worksheet_moved(self, from_index: int, to_index: int) -> None:
        """The user dragged a worksheet tab: follow it in the model.

        The pages carry their worksheets, so the tab order on screen is
        the truth and the model is realigned with it. The stored
        splitter heights move along with their worksheet.
        """
        self._workbook.worksheets[:] = [page.worksheet for page in self._pages()]
        self._move_persisted_sizes(from_index, to_index)
        self._settings().setValue(_SETTINGS_WS_INDEX, int(self._ws_tabs.currentIndex()))
        self._mark_dirty()

    def _on_worksheet_changed(self, index: int) -> None:
        self._settings().setValue(_SETTINGS_WS_INDEX, int(index))
        page = self._page_at(index)
        if page is not self._solo_page:
            self._solo_btn.setChecked(False)
        self._align_delta_strip()
        QTimer.singleShot(0, self, self._fit_delta_strip)
        if page is not None and any(c is self._active_card for c in page.cards):
            return  # the active card is already on this worksheet
        # A crosshair left on the worksheet now hidden would be stale
        # when the user comes back to it.
        for card in self._all_cards():
            card.hide_cursor()
        self._activate_first_card(index)

    def _activate_first_card(self, ws_index: int) -> None:
        """Make the first card of worksheet ``ws_index`` the active one."""
        page = self._page_at(ws_index)
        cards = page.cards if page is not None else []
        self._set_active_card(cards[0] if cards else None)

    def _set_active_card(self, card: _ComponentCard | None) -> None:
        """Mark ``card`` (and only it) as active and show it in the dock."""
        if card is not self._active_card:
            self._solo_btn.setChecked(False)
        for c in self._all_cards():
            c.set_active(c is card)
        self._active_card = card
        self._solo_btn.setEnabled(card is not None)
        self._push_active_card_channels_to_dock()

    def _toggle_solo(self, enabled: bool) -> None:
        """Expand one chart without changing the saved layout or the linked zoom."""
        page = self._current_page() if enabled else self._solo_page
        if page is None:
            return
        if enabled:
            self._solo_page = page
            self._solo_sizes = page.splitter.sizes()
            self._solo_scroll = page.verticalScrollBar().value()
        for card in page.cards:
            card.setVisible(not enabled or card is self._active_card)
        # QScrollArea normally refits its child on the next event loop turn.
        # The whole-sheet exporter needs the final card heights immediately.
        page.splitter.refresh()
        host = page.widget()
        if host is not None:
            host.resize(page.viewport().size().expandedTo(page.splitter.minimumSizeHint()))
        if not enabled:
            self._solo_page = None
            page.splitter.setSizes(self._solo_sizes)
            scroll = page.verticalScrollBar()
            pos = self._solo_scroll
            QTimer.singleShot(0, page, lambda: scroll.setValue(pos))
        QTimer.singleShot(0, self, self._fit_delta_strip)

    def _add_component(self, kind: str = "graph") -> None:
        self._solo_btn.setChecked(False)
        page = self._current_page()
        if page is None:
            return
        title = {"graph": tr("New graph"), "bar": tr("New bars"), "xy": tr("XY scatter")}[kind]
        comp = Component(type=kind, title=title, channels=[])
        page.worksheet.components.append(comp)
        # Only the new card is built. It becomes the active one, so the
        # channels dock is ready to fill it.
        card = self._make_card(comp)
        self._join_page_zoom(page, card)
        page.add_card(card)
        self._set_active_card(card)
        self._persist_or_clear_sizes(page)
        # Bring it into view once the page has laid it out (the card is
        # the context: no call if it is gone by then).
        QTimer.singleShot(0, card, lambda: page.ensureWidgetVisible(card))
        self._mark_dirty()

    # ------------------------------------------------------------------
    # Card / SignalBus routing
    # ------------------------------------------------------------------

    def _on_card_activated(self, card: _ComponentCard) -> None:
        if card is self._active_card:
            return
        self._set_active_card(card)

    def _on_card_options_changed(self, _card: _ComponentCard) -> None:
        self._on_card_activated(_card)
        self._mark_dirty()

    def _locate(self, card: _ComponentCard) -> tuple[_WorksheetPage, int, int] | None:
        """``(page, tab index, component index)`` of ``card``, by identity."""
        page = self._page_of(card)
        if page is None:
            return None
        # Component is unhashable (dataclass with mutable fields), so
        # compare by ``is``.
        for comp_idx, comp in enumerate(page.worksheet.components):
            if comp is card.component:
                return page, self._ws_tabs.indexOf(page), comp_idx
        return None

    def _on_card_remove(self, card: _ComponentCard) -> None:
        found = self._locate(card)
        if found is None:
            return
        page, _ws_idx, comp_idx = found
        self._solo_btn.setChecked(False)
        page.worksheet.components.pop(comp_idx)
        was_active = card is self._active_card
        page.remove_card(card)
        if was_active:
            # The neighbour takes over, on the same worksheet.
            neighbour = page.cards[min(comp_idx, len(page.cards) - 1)] if page.cards else None
            self._set_active_card(neighbour)
        self._persist_or_clear_sizes(page)
        self._mark_dirty()

    def _on_card_move(self, card: _ComponentCard, delta: int) -> None:
        found = self._locate(card)
        if found is None:
            return
        page, _ws_idx, comp_idx = found
        components = page.worksheet.components
        new_idx = comp_idx + int(delta)
        if not (0 <= new_idx < len(components)) or new_idx == comp_idx:
            return
        self._solo_btn.setChecked(False)
        components.insert(new_idx, components.pop(comp_idx))
        page.move_card(card, new_idx)
        # The stored heights are per position: store the new order, or
        # drop them if the page has no real heights to store.
        self._persist_or_clear_sizes(page)
        self._mark_dirty()

    def _on_card_edit(self, card: _ComponentCard) -> None:
        found = self._locate(card)
        if found is None:
            return
        page, _ws_idx, _comp_idx = found
        cols = self._available_columns()
        dlg = _ComponentEditorDialog(card.component, cols, parent=self)
        if dlg.exec() != QDialog.DialogCode.Accepted:
            return
        comp = card.component
        type_changed = dlg.type != comp.type
        channels = list(dlg.channels)
        comp.title = dlg.title
        comp.type = dlg.type
        comp.options = dlg.options
        self._mark_dirty()
        if type_changed:
            comp.channels = channels
            if comp.type == "bar" and "units" in comp.options:
                comp.options["units"] = shown_unit(channels)
            self._solo_btn.setChecked(False)
            # Another renderer: this card is rebuilt, in place and at
            # the same height. Nothing else on the worksheet changes.
            replacement = self._make_card(comp)
            was_active = card is self._active_card
            self._join_page_zoom(page, replacement, leaving=card)
            page.replace_card(card, replacement)
            if was_active:
                self._set_active_card(replacement)
        else:
            card.set_title(comp.title)

            def apply() -> None:
                card.set_channels(channels)
                card.sync_options()

            self._update_card(card, apply)
            if card is self._active_card:
                self._push_active_card_channels_to_dock()

    def _available_columns(self) -> list[str]:
        """Channels a component can plot.

        With laps loaded: the numeric columns of the reference lap (a
        text column such as ``car`` or ``ctx_track`` cannot be drawn).
        With none loaded: every channel of the registry, so a workbook
        can be laid out before any capture is opened.
        """
        laps = self._ordered_loaded_laps()
        if not laps:
            return list(CHANNELS)
        df = laps[0].enriched
        return [str(c) for c in df.columns if pd.api.types.is_numeric_dtype(df[c].dtype)]

    # ------------------------------------------------------------------
    # Splitter-size persistence helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _sizes_group(origin: str) -> str:
        # "/" separates groups in QSettings; a template is called
        # "Chassis / Aero".
        safe = origin.replace("/", "_").replace("\\", "_")
        return f"{_SETTINGS_SIZES_PREFIX}/{safe}"

    def _sizes_key(self, ws_idx: int) -> str:
        return f"{self._sizes_group(self._origin)}/{ws_idx}"

    def _persist_splitter_sizes(self, ws_idx: int, sizes: list[int]) -> None:
        if not sizes or ws_idx < 0:
            return
        self._settings().setValue(self._sizes_key(ws_idx), ",".join(str(int(s)) for s in sizes))

    def _restore_splitter_sizes(self, ws_idx: int, n_cards: int) -> list[int]:
        raw = self._settings().value(self._sizes_key(ws_idx), "")
        if not raw:
            return [100] * n_cards
        try:
            sizes = [int(s) for s in str(raw).split(",") if s.strip()]
        except ValueError:
            return [100] * n_cards
        if len(sizes) != n_cards or any(s < 0 for s in sizes):
            return [100] * n_cards
        return sizes

    def _clear_splitter_sizes(self, ws_idx: int) -> None:
        self._settings().remove(self._sizes_key(ws_idx))

    def _persist_or_clear_sizes(self, page: _WorksheetPage) -> None:
        """After a card was added, removed or moved on ``page``.

        The stored heights are a list per worksheet, so the old list no
        longer fits. Store the heights now on screen; if the page has
        none to give (not laid out yet), forget the old list.
        """
        index = self._ws_tabs.indexOf(page)
        if index < 0:
            return
        sizes = page.splitter.sizes()
        if (
            page.cards
            and page.isVisible()
            and len(sizes) == len(page.cards)
            and all(size > 0 for size in sizes)
        ):
            self._persist_splitter_sizes(index, sizes)
        else:
            self._clear_splitter_sizes(index)

    def _stored_sizes(self, count: int) -> list[str]:
        settings = self._settings()
        return [str(settings.value(self._sizes_key(i), "") or "") for i in range(count)]

    def _store_sizes(self, values: list[str], old_count: int) -> None:
        settings = self._settings()
        for i in range(max(old_count, len(values))):
            if i < len(values) and values[i]:
                settings.setValue(self._sizes_key(i), values[i])
            else:
                settings.remove(self._sizes_key(i))

    def _move_persisted_sizes(self, from_index: int, to_index: int) -> None:
        """Keep the stored heights with their worksheet after a tab drag."""
        count = self._ws_tabs.count()
        if not (0 <= from_index < count and 0 <= to_index < count):
            return
        values = self._stored_sizes(count)
        values.insert(to_index, values.pop(from_index))
        self._store_sizes(values, count)

    def _drop_persisted_sizes(self, index: int) -> None:
        """Forget the heights of a closed worksheet; the later ones shift."""
        count = self._ws_tabs.count()
        if not (0 <= index < count):
            return
        values = self._stored_sizes(count)
        values.pop(index)
        self._store_sizes(values, count)

    def _copy_persisted_sizes(self, old_origin: str, new_origin: str) -> None:
        settings = self._settings()
        old_group = self._sizes_group(old_origin)
        new_group = self._sizes_group(new_origin)
        settings.remove(new_group)
        for i in range(self._ws_tabs.count()):
            value = settings.value(f"{old_group}/{i}", "")
            if value:
                settings.setValue(f"{new_group}/{i}", value)

    def _purge_legacy_size_keys(self) -> None:
        """Remove the heights stored by display name (versions <= 0.5.2).

        They were never cleaned up and cannot be matched to an origin.
        """
        settings = self._settings()
        settings.beginGroup(_SETTINGS_SIZES_PREFIX)
        try:
            stale = [
                name
                for name in (*settings.childGroups(), *settings.childKeys())
                if not name.startswith((_BUILTIN_PREFIX, _USER_PREFIX))
            ]
            for name in stale:
                settings.remove(name)
        finally:
            settings.endGroup()

    def attach_channels(self, dock: ChannelsDock) -> None:
        """Add the sample comparison to the channel list in the main window."""
        self._dock = dock
        self._readout = ChannelReadout(dock)
        layout = dock.layout()
        assert layout is not None
        layout.addWidget(self._readout)
        self._readout.set_laps(self._ordered_loaded_laps())
        self._sync_readout()

    def _sync_readout(self) -> None:
        if self._readout is None or self._dock is None:
            return
        component = self._active_card.component if self._active_card else None
        xy = component is not None and component.type == "xy"
        limit = 2 if xy else _MAX_CHANNELS_PER_COMPONENT
        self._dock.set_channel_limit(limit)
        self._readout.set_card(
            component.title if component else "",
            component.channels[:limit] if component else [],
        )

    def _push_active_card_channels_to_dock(self) -> None:
        """Show the active card's channels in the dock. One way only.

        The dock mirrors the list without answering. The flag makes that
        independent of the listener: whatever is emitted on the bus while
        the push is in flight is not an edit by the user.
        """
        card = self._active_card
        channels = list(card.component.channels) if card is not None else []
        self._sync_readout()
        self._pushing_to_dock = True
        try:
            self._signals.channels_requested.emit(channels)
        finally:
            self._pushing_to_dock = False

    def _on_channels_changed(self, channels: list[str]) -> None:
        # The user changed the selection in the channels dock — apply
        # it to the active card.
        card = self._active_card
        if self._pushing_to_dock or card is None:
            return
        new = list(channels)
        if new == list(card.component.channels):
            return
        self._update_card(card, lambda: card.set_channels(new))
        self._sync_readout()
        self._mark_dirty()

    # ------------------------------------------------------------------
    # Lap loading / cursor sync
    # ------------------------------------------------------------------

    def _ordered_loaded_laps(self) -> list[LapTelemetry]:
        return [self._loaded_laps[p] for p in self._requested_paths if p in self._loaded_laps]

    def _on_laps_selected(self, paths: list[Path]) -> None:
        self._requested_paths = [Path(p) for p in paths]
        wanted = set(self._requested_paths)
        self._loaded_laps = {p: lap for p, lap in self._loaded_laps.items() if p in wanted}
        if not self._requested_paths:
            self._caption.setText(tr("No laps selected"))
            self._refresh_all_cards()
            return
        missing = [p for p in self._requested_paths if p not in self._loaded_laps]
        if missing:
            self._caption.setText(
                tr("Loading {n} of {total} lap(s)…").format(
                    n=len(missing),
                    total=len(self._requested_paths),
                )
            )
            for path in missing:
                self._loader.request(path)
        self._refresh_all_cards()

    def _on_lap_loaded(self, path: Path, lap: LapTelemetry) -> None:
        path = Path(path)
        if path not in self._requested_paths:
            return
        self._loaded_laps[path] = lap
        self._refresh_all_cards()

    def _on_lap_failed(self, path: Path, message: str) -> None:
        self._signals.status_message.emit(
            tr("Failed to load {name}: {error}").format(
                name=Path(path).name,
                error=message,
            ),
            8000,
        )

    def _push_laps_to_cards(self, laps: list[LapTelemetry]) -> None:
        """Hand ``laps`` to every card; one card failing stops only itself."""
        self._fit_export_labels()
        for card in self._all_cards():
            self._update_card(card, partial(card.set_laps, laps))
        try:
            self._delta_chart.set_laps(laps)
        except Exception:
            LOG.exception("the delta strip could not be updated")
        self._sync_delta_strip()

    def _refresh_all_cards(self) -> None:
        laps = self._ordered_loaded_laps()
        self._signals.available_columns_changed.emit(self._available_columns() if laps else [])
        self._legend.set_laps(laps, focus=1, compact=True)
        self._legend.setVisible(bool(laps))
        self._caption.setVisible(not laps)
        if self._readout is not None:
            self._readout.set_laps(laps)
        self._push_laps_to_cards(laps)
        if not laps:
            return
        if len(laps) == len(self._requested_paths):
            self._caption.setText(tr("{n} lap(s)").format(n=len(laps)))
        else:
            self._caption.setText(
                tr("{n} of {total} lap(s) loaded").format(
                    n=len(laps),
                    total=len(self._requested_paths),
                )
            )

    def _on_external_cursor(self, x: float) -> None:
        # A chart elsewhere moved its crosshair → mirror it on every
        # card of the worksheet on screen. The hidden worksheets would
        # only burn time: this arrives at up to 60 Hz.
        page = self._current_page()
        for card in page.cards if page is not None else []:
            card.set_cursor_x(x)
        if self._delta_strip.isVisible():
            self._delta_chart.set_cursor_x(x)
        if self._readout is not None and self.isVisible():
            self._readout.set_cursor(self._axis_kind, x)

    def _on_external_cursor_left(self) -> None:
        for card in self._all_cards():
            card.hide_cursor()
        self._delta_chart.hide_cursor()

    def _on_chart_cursor_left(self) -> None:
        """A chart says the pointer left it.

        That is not "the pointer left the charts" when it went straight
        to another card: announcing it would blank every crosshair until
        the next move.
        """
        page = self._current_page()
        for card in page.cards if page is not None else []:
            chart = card.chart()
            if chart is not None and chart.underMouse():
                return
        if self._delta_chart.underMouse():
            return
        self._signals.cursor_left.emit()


__all__ = ["WorkbookTab"]
