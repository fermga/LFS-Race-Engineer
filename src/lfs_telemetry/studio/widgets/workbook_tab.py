"""MoTeC-inspired Telemetry tab built on the workbook data model.

A *workbook* contains one or more *worksheets*; each worksheet is a
vertical stack of *component cards*. Each card renders one slice of
telemetry (graph, bar, XY scatter) and owns its own channel list, so the
user can lay out multiple synchronized views per worksheet à la MoTeC i2.

* `graph` components are rendered with :class:`MultiChannelChart`
  (overlay/normalize, cursor sync, delta-vs-reference).
* `bar` components render lap-mean values per channel as grouped bars
  (one group per channel, one bar per lap) — useful for per-wheel
  comparisons like tyre temps or vertical-load means.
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

Component types the model knows but nothing draws yet (histogram,
gauge, trackmap, report) show a placeholder and keep their type when
edited.
"""

from __future__ import annotations

import contextlib
import logging
import math
import os
from collections.abc import Callable
from pathlib import Path

import numpy as np
import pandas as pd
import pyqtgraph as pg
from PySide6.QtCore import QSettings, Qt, QTimer, Signal
from PySide6.QtGui import QAction
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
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
    QSplitter,
    QTabWidget,
    QToolBar,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from ...lfs_paths import settings as app_settings
from ...telemetry import LapTelemetry, channel_info
from ...telemetry.channels import CHANNELS
from ..charts import MultiChannelChart, XYScatterPanel
from ..i18n import tr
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
    default_workbook,
    is_builtin_template_name,
    list_user_workbooks,
    load_workbook,
    save_user_workbook,
    user_workbook_path,
)

LOG = logging.getLogger(__name__)


# QSettings keys --------------------------------------------------------
# Origin of the last workbook: "builtin:<template name>" or
# "user:<file name>" (relative to the user's workbooks folder, so the
# setting survives that folder being moved). Versions up to 0.5.2 stored
# the display name instead; see ``_load_persisted_or_default``.
_SETTINGS_WORKBOOK = "workbooktab/workbook"
_SETTINGS_WS_INDEX = "workbooktab/worksheet_index"  # last worksheet idx
_SETTINGS_AXIS = "workbooktab/axis_kind"  # "distance" | "time"
# Per-(workbook, worksheet) splitter sizes live under
# ``workbooktab/sizes/<origin>/<sheet_idx>`` as a comma-joined list
# of integers so QSettings doesn't have to round-trip lists.
_SETTINGS_SIZES_PREFIX = "workbooktab/sizes"

# Settings group of the old ChartsDock; only ever removed.
_SETTINGS_OLD_CHARTS_DOCK = "chartsdock"

_BUILTIN_PREFIX = "builtin:"
_USER_PREFIX = "user:"

# Hard cap on channels per component — the same constant ChannelsDock
# enforces, so a hand-edited component doesn't blow past what the chart
# stack can handle.
_MAX_CHANNELS_PER_COMPONENT = MAX_CHANNELS_PER_COMPONENT

# Component types the Studio draws and the editor can switch between.
_EDITABLE_TYPES: tuple[str, ...] = ("graph", "bar", "xy")


def _builtin_key(name: str) -> str:
    return f"{_BUILTIN_PREFIX}{name}"


def _user_key(path: str | Path) -> str:
    return f"{_USER_PREFIX}{Path(path).name}"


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
        self.setWindowTitle(tr("Edit component"))
        self.setModal(True)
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
        form.addRow("", self._chk_overlay)

        self._chk_normalize = QCheckBox(tr("Normalize traces (0–1)"), self)
        self._chk_normalize.setChecked(bool(component.options.get("normalize", False)))
        form.addRow("", self._chk_normalize)

        current = list(component.channels)
        columns = list(dict.fromkeys(current + self._available))

        # XY-only: one channel per axis. An XY component holds exactly
        # two channels, the horizontal one first.
        self._x_combo = QComboBox(self)
        self._y_combo = QComboBox(self)
        for combo in (self._x_combo, self._y_combo):
            for col in columns:
                combo.addItem(self._channel_label(col), col)
        if columns:
            self._x_combo.setCurrentIndex(0)
            self._y_combo.setCurrentIndex(min(1, len(columns) - 1))
        form.addRow(tr("X channel"), self._x_combo)
        form.addRow(tr("Y channel"), self._y_combo)

        # Channels: list of available columns with check states.
        # If the loaded laps don't expose the column the component
        # currently references, show it greyed-out but still checked so
        # the user can decide explicitly to keep or drop it.
        self._channels_list = QListWidget(self)
        self._channels_list.setSelectionMode(QListWidget.SelectionMode.NoSelection)
        for col in columns:
            item = QListWidgetItem(
                self._channel_label(col),
                self._channels_list,
            )
            item.setData(Qt.ItemDataRole.UserRole, col)
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(Qt.CheckState.Checked if col in current else Qt.CheckState.Unchecked)
            if col not in self._available:
                # Off-schema channel: dim the row to signal it's not in
                # the current capture.
                item.setForeground(Qt.GlobalColor.gray)
            self._channels_list.addItem(item)

        self._cap_label = QLabel("", self)
        self._cap_label.setStyleSheet(f"color: {MUTED_COLOR};")
        self._channels_list.itemChanged.connect(self._update_cap_label)

        layout = QVBoxLayout(self)
        layout.addLayout(form)
        self._channels_caption = QLabel(
            tr("Channels (max {n}):").format(n=_MAX_CHANNELS_PER_COMPONENT),
            self,
        )
        layout.addWidget(self._channels_caption)
        layout.addWidget(self._channels_list, 1)
        layout.addWidget(self._cap_label)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel,
            parent=self,
        )
        buttons.accepted.connect(self._maybe_accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

        self.resize(420, 520)
        self._on_type_changed()
        self._update_cap_label()

    # ------------------------------------------------------------------

    @staticmethod
    def _channel_label(col: str) -> str:
        info = channel_info(col)
        units = f" [{info.units}]" if info.units else ""
        return f"{info.label}{units}  ·  {col}"

    def _on_type_changed(self) -> None:
        kind = self.type
        is_graph = kind == "graph"
        is_xy = kind == "xy"
        self._form.setRowVisible(self._chk_overlay, is_graph)
        self._form.setRowVisible(self._chk_normalize, is_graph)
        self._form.setRowVisible(self._x_combo, is_xy)
        self._form.setRowVisible(self._y_combo, is_xy)
        for widget in (self._channels_caption, self._channels_list, self._cap_label):
            widget.setVisible(not is_xy)

    def _checked_columns(self) -> list[str]:
        cols: list[str] = []
        for i in range(self._channels_list.count()):
            item = self._channels_list.item(i)
            if item.checkState() == Qt.CheckState.Checked:
                cols.append(item.data(Qt.ItemDataRole.UserRole))
        return cols

    def _update_cap_label(self, *_args) -> None:
        n = len(self._checked_columns())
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
            self._cap_label.setStyleSheet(f"color: {MUTED_COLOR};")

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
                tr("Pick at most {n} channels per component.").format(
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
# Bar panel (lap-mean per channel, grouped by lap)
# ---------------------------------------------------------------------------


class _BarPanel(QWidget):
    """Grouped bars showing each channel's lap-mean.

    One group per channel along x, one bar per lap inside each group.
    Useful for per-wheel comparisons (tyre temps, vertical load means)
    where stacked line traces are hard to read at a glance.
    """

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._laps: list[LapTelemetry] = []
        self._channels: list[str] = []

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self._plot = pg.PlotWidget(self)
        self._plot.setBackground(PANEL_COLOR)
        self._plot.showGrid(x=False, y=True, alpha=0.25)
        self._plot.getPlotItem().getAxis("left").setTextPen(TEXT_COLOR)
        self._plot.getPlotItem().getAxis("bottom").setTextPen(TEXT_COLOR)
        layout.addWidget(self._plot)

    def set_laps(self, laps: list[LapTelemetry]) -> None:
        if len(laps) == len(self._laps) and all(
            a is b for a, b in zip(laps, self._laps, strict=True)
        ):
            return  # the same laps: the bars are already right
        self._laps = list(laps)
        self._rebuild()

    def set_channels(self, channels: list[str]) -> None:
        if list(channels) == self._channels:
            return
        self._channels = list(channels)
        self._rebuild()

    # ------------------------------------------------------------------

    def _short_label(self, ch: str) -> str:
        # ``wheel_FL_air_temp_c`` -> ``FL`` when 4 channels share the
        # same suffix; otherwise use the channel's own short label.
        info = channel_info(ch)
        return info.label or ch

    def _rebuild(self) -> None:
        plot = self._plot
        plot.clear()
        if not self._laps or not self._channels:
            return

        n_chans = len(self._channels)
        n_laps = len(self._laps)
        # Bar width within each group: shrink with more laps.
        group_width = 0.8
        bar_w = group_width / max(n_laps, 1)

        any_finite = False
        units_seen: set[str] = set()
        for lap_idx, lap in enumerate(self._laps):
            heights: list[float] = []
            xs: list[float] = []
            df = lap.enriched
            offset = (lap_idx - (n_laps - 1) / 2.0) * bar_w
            for ch_idx, ch in enumerate(self._channels):
                if ch not in df.columns:
                    continue
                try:
                    arr = df[ch].to_numpy(dtype=float)
                except (TypeError, ValueError):
                    continue  # a text column has no mean
                if not np.isfinite(arr).any():
                    continue
                mean = float(np.nanmean(arr))
                if math.isnan(mean):
                    continue
                heights.append(mean)
                xs.append(ch_idx + offset)
                any_finite = True
                units_seen.add(channel_info(ch).units or "")
            if not xs:
                continue
            color = trace_color(lap_idx)
            name = lap.source_path.name if lap.source_path else f"lap{lap_idx}"
            bars = pg.BarGraphItem(
                x=np.asarray(xs),
                height=np.asarray(heights),
                width=bar_w * 0.9,
                brush=pg.mkBrush(color),
                pen=pg.mkPen("#202830", width=1),
                name=name,
            )
            plot.addItem(bars)

        # X-axis ticks: one per channel, labelled with a short name.
        ticks = [(i, self._short_label(self._channels[i])) for i in range(n_chans)]
        plot.getPlotItem().getAxis("bottom").setTicks([ticks])

        # Y-axis label: if every channel shares a unit, use it; else
        # fall back to a generic label.
        if len(units_seen) == 1 and next(iter(units_seen)):
            unit = next(iter(units_seen))
            plot.setLabel("left", f"mean [{unit}]", color=TEXT_COLOR)
        else:
            plot.setLabel("left", tr("lap mean"), color=TEXT_COLOR)

        if any_finite:
            plot.getViewBox().autoRange()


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
        self._apply_active_style()

        layout = QVBoxLayout(self)
        layout.setContentsMargins(2, 2, 2, 2)
        layout.setSpacing(2)

        self._header = self._build_header()
        layout.addWidget(self._header)

        self._body = self._build_body()
        layout.addWidget(self._body, 1)

    # ---- header -------------------------------------------------------

    def _build_header(self) -> QWidget:
        hdr = QFrame(self)
        hdr.setObjectName("componentHeader")
        hdr.setStyleSheet(
            f"#componentHeader {{ background-color: {PANEL_COLOR}; border-radius: 2px; }}"
        )
        h = QHBoxLayout(hdr)
        h.setContentsMargins(6, 2, 4, 2)
        h.setSpacing(6)

        self._title_lbl = QLabel(self.component.title, hdr)
        self._title_lbl.setStyleSheet(f"color: {TEXT_COLOR}; font-weight: 600;")
        h.addWidget(self._title_lbl)

        # Shown only while the card's last update failed; the tooltip
        # carries the reason.
        self._error_lbl = QLabel("⚠", hdr)
        self._error_lbl.setStyleSheet(f"color: {STATUS_ERROR_COLOR}; font-weight: 700;")
        self._error_lbl.hide()
        h.addWidget(self._error_lbl)

        self._channels_lbl = QLabel("", hdr)
        self._channels_lbl.setStyleSheet(f"color: {MUTED_COLOR};")
        self._refresh_channels_label()
        h.addWidget(self._channels_lbl, 1)

        # Per-component overlay / normalize options live on the header
        # (graph components only — other types ignore them).
        self._chk_overlay: QCheckBox | None = None
        self._chk_normalize: QCheckBox | None = None
        if self.component.type == "graph":
            self._chk_overlay = QCheckBox(tr("Overlay"), hdr)
            self._chk_overlay.setChecked(bool(self.component.options.get("overlay", True)))
            self._chk_overlay.toggled.connect(self._on_overlay_toggled)
            h.addWidget(self._chk_overlay)

            self._chk_normalize = QCheckBox(tr("Norm."), hdr)
            self._chk_normalize.setChecked(bool(self.component.options.get("normalize", False)))
            self._chk_normalize.toggled.connect(self._on_normalize_toggled)
            h.addWidget(self._chk_normalize)

        close_btn = QToolButton(hdr)
        close_btn.setText("×")
        close_btn.setToolTip(tr("Remove component"))
        close_btn.clicked.connect(lambda: self.remove_requested.emit(self))

        up_btn = QToolButton(hdr)
        up_btn.setText("▲")
        up_btn.setToolTip(tr("Move component up"))
        up_btn.clicked.connect(lambda: self.move_requested.emit(self, -1))
        h.addWidget(up_btn)

        down_btn = QToolButton(hdr)
        down_btn.setText("▼")
        down_btn.setToolTip(tr("Move component down"))
        down_btn.clicked.connect(lambda: self.move_requested.emit(self, +1))
        h.addWidget(down_btn)

        edit_btn = QToolButton(hdr)
        edit_btn.setText("✎")
        edit_btn.setToolTip(tr("Edit component…"))
        edit_btn.clicked.connect(lambda: self.edit_requested.emit(self))
        h.addWidget(edit_btn)

        h.addWidget(close_btn)

        # Clicking anywhere in the header (except controls) activates.
        hdr.mousePressEvent = self._header_clicked  # type: ignore[assignment]
        return hdr

    def _header_clicked(self, _event) -> None:
        self.activated.emit(self)

    # ---- body ---------------------------------------------------------

    def _build_body(self) -> QWidget:
        kind = self.component.type
        if kind == "graph":
            chart = MultiChannelChart(self)
            chart.set_channels(list(self.component.channels))
            chart.set_overlay_mode(bool(self.component.options.get("overlay", True)))
            chart.set_normalize(bool(self.component.options.get("normalize", False)))
            self._chart = chart
            return chart
        if kind == "bar":
            bar = _BarPanel(self)
            bar.set_channels(list(self.component.channels))
            self._bar = bar
            return bar
        if kind == "xy":
            xy = XYScatterPanel(self)
            xy.set_channels(list(self.component.channels))
            self._xy = xy
            return xy
        # Types the model knows but nothing draws yet (gauge,
        # histogram, trackmap, report).
        ph = QLabel(
            tr("‘{kind}’ components cannot be shown by this version.").format(kind=kind),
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
        self.component.channels = list(channels)
        self._refresh_channels_label()
        if self._chart is not None:
            self._chart.set_channels(list(channels))
        if self._bar is not None:
            self._bar.set_channels(list(channels))
        if self._xy is not None:
            self._xy.set_channels(list(channels))

    def set_title(self, title: str) -> None:
        self.component.title = title
        self._title_lbl.setText(title)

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
                tr("This component could not be updated: {error}").format(error=self._error)
            )
            self._error_lbl.show()

    def error(self) -> str | None:
        return self._error

    def chart(self) -> MultiChannelChart | None:
        return self._chart

    def xy_panel(self) -> XYScatterPanel | None:
        return self._xy

    # ---- helpers ------------------------------------------------------

    def _apply_active_style(self) -> None:
        if self._active:
            self.setStyleSheet("#componentCard { border: 1px solid #4ea1ff; border-radius: 3px; }")
        else:
            self.setStyleSheet("#componentCard { border: 1px solid #2a2f36; border-radius: 3px; }")

    def _refresh_channels_label(self) -> None:
        chans = self.component.channels
        if not chans:
            text = tr("(no channels)")
        elif len(chans) <= 3:
            text = ", ".join(chans)
        else:
            text = tr("{first} (+{rest} more)").format(
                first=", ".join(chans[:3]),
                rest=len(chans) - 3,
            )
        self._channels_lbl.setText(text)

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
            tr("This worksheet is empty. Add a component with “+ Graph”."),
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
        self._workbook, self._origin, startup_problem = self._load_persisted_or_default()
        # ``True`` when the in-memory workbook diverges from the on
        # disk version (or has no on-disk version yet).
        self._dirty: bool = False
        self._active_card: _ComponentCard | None = None
        # True while the active card's channels are being shown in the
        # channels dock, so nothing that answers on the bus during that
        # push can be mistaken for an edit by the user.
        self._pushing_to_dock: bool = False
        # Lap state.
        self._requested_paths: list[Path] = []
        self._loaded_laps: dict[Path, LapTelemetry] = {}
        self._axis_kind: str = self._restore_axis_kind()
        self._purge_legacy_size_keys()
        # Overlay / Normalize of the single-chart dock this tab replaced.
        # Nothing reads them any more (they are per card now).
        self._settings().remove(_SETTINGS_OLD_CHARTS_DOCK)

        # ---- top toolbar ---------------------------------------------
        toolbar = QToolBar(self)

        toolbar.addWidget(QLabel(tr("Workbook:"), self))
        self._wb_combo = QComboBox(self)
        self._wb_combo.setMinimumWidth(180)
        self._reload_workbook_combo()
        self._wb_combo.currentIndexChanged.connect(self._on_workbook_changed)
        toolbar.addWidget(self._wb_combo)

        templates_btn = QToolButton(self)
        templates_btn.setText(tr("Templates"))
        templates_btn.setPopupMode(QToolButton.InstantPopup)
        templates_menu = QMenu(templates_btn)
        for name in builtin_template_names():
            act = QAction(name, templates_menu)
            act.triggered.connect(lambda _checked=False, n=name: self._load_template(n))
            templates_menu.addAction(act)
        templates_btn.setMenu(templates_menu)
        toolbar.addWidget(templates_btn)

        self._save_btn = QPushButton(tr("Save"), self)
        self._save_btn.setToolTip(
            tr("Save the workbook to its file. A template is saved as a new workbook.")
        )
        self._save_btn.clicked.connect(lambda: self._save_workbook(prompt_name=False))
        toolbar.addWidget(self._save_btn)

        self._save_as_btn = QPushButton(tr("Save as…"), self)
        self._save_as_btn.setToolTip(tr("Save a copy of the workbook under another name."))
        self._save_as_btn.clicked.connect(self._save_workbook_as)
        toolbar.addWidget(self._save_as_btn)

        toolbar.addSeparator()

        toolbar.addWidget(QLabel(tr("X-axis: "), self))
        self._axis_combo = QComboBox(self)
        self._axis_combo.addItem(tr("Distance"), "distance")
        self._axis_combo.addItem(tr("Time"), "time")
        self._axis_combo.setCurrentIndex(0 if self._axis_kind == "distance" else 1)
        self._axis_combo.currentIndexChanged.connect(self._on_axis_changed)
        toolbar.addWidget(self._axis_combo)

        toolbar.addSeparator()
        add_ws_btn = QPushButton(tr("+ Worksheet"), self)
        add_ws_btn.clicked.connect(self._add_worksheet)
        toolbar.addWidget(add_ws_btn)

        add_graph_btn = QPushButton(tr("+ Graph"), self)
        add_graph_btn.clicked.connect(lambda: self._add_component(kind="graph"))
        toolbar.addWidget(add_graph_btn)

        add_bar_btn = QPushButton(tr("+ Bar"), self)
        add_bar_btn.clicked.connect(lambda: self._add_component(kind="bar"))
        toolbar.addWidget(add_bar_btn)

        toolbar.addSeparator()
        self._caption = QLabel(tr("No laps selected"), self)
        self._caption.setStyleSheet(f"color: {MUTED_COLOR};")
        toolbar.addWidget(self._caption)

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
        self._ws_tabs.tabBar().tabMoved.connect(self._on_worksheet_moved)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(3)
        layout.addWidget(toolbar)
        layout.addWidget(self._notice)
        layout.addWidget(self._ws_tabs, 1)

        # Build the pages, on the worksheet last used.
        self._rebuild_worksheet_tabs(select=self._restore_worksheet_index())
        self._refresh_dirty_indicator()
        if startup_problem:
            self._show_notice(startup_problem)

        # ---- signal wiring -------------------------------------------
        signals.laps_selected.connect(self._on_laps_selected)
        signals.channels_changed.connect(self._on_channels_changed)
        loader.lap_loaded.connect(self._on_lap_loaded)
        loader.lap_failed.connect(self._on_lap_failed)
        signals.cursor_moved.connect(self._on_external_cursor)
        signals.cursor_left.connect(self._on_external_cursor_left)

    # ------------------------------------------------------------------
    # Pages
    # ------------------------------------------------------------------

    def _pages(self) -> list[_WorksheetPage]:
        """The worksheet pages in tab order (the order on screen)."""
        return [self._ws_tabs.widget(i) for i in range(self._ws_tabs.count())]

    def _page_at(self, index: int) -> _WorksheetPage | None:
        if 0 <= index < self._ws_tabs.count():
            return self._ws_tabs.widget(index)
        return None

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
        try:
            return int(self._settings().value(_SETTINGS_WS_INDEX, 0) or 0)
        except (TypeError, ValueError):
            return 0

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
        """The file a pre-0.6 setting meant by the display name ``name``.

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
            return default_workbook(), _builtin_key("Default"), None
        try:
            return self._load_user_file(path), _user_key(path), None
        except Exception as exc:
            LOG.warning("could not open the saved workbook %s: %s", path, exc)
            problem = tr(
                "The workbook ‘{file}’ could not be opened and was left untouched "
                "({err}). The Default template is shown instead."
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

    def _confirm_discard_if_dirty(self) -> bool:
        """Prompt the user before discarding unsaved workbook edits.

        Returns ``True`` when it is safe to proceed (saved or
        explicitly discarded), ``False`` when the user cancelled.
        """
        if not self._dirty:
            return True
        resp = QMessageBox.question(
            self,
            tr("Unsaved workbook"),
            tr("Workbook ‘{n}’ has unsaved changes. Save before switching?").format(
                n=self._workbook.name
            ),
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
                tr("Save workbook"),
                tr("Workbook name:"),
                text=suggestion,
            )
            name = text.strip()
            if not ok or not name:
                return None
            suggestion = name
            if is_builtin_template_name(name):
                QMessageBox.warning(
                    self,
                    tr("Save workbook"),
                    tr("‘{n}’ is the name of a built-in template. Choose another name.").format(
                        n=name
                    ),
                )
                continue
            target = user_workbook_path(name)
            if target.exists() and (current is None or not _same_file(target, current)):
                resp = QMessageBox.question(
                    self,
                    tr("Save workbook"),
                    tr("A workbook named ‘{n}’ already exists. Replace it?").format(n=target.stem),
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
                tr("Save workbook"),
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
            tr("Saved workbook ‘{n}’.").format(n=self._workbook.name),
            4000,
        )
        self._reload_workbook_combo()
        self._persist_active_workbook()
        return True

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
            tr("Unsaved workbook"),
            tr("Workbook ‘{n}’ has unsaved changes. Save before exiting?").format(
                n=self._workbook.name
            ),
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
                self._workbook.worksheets.append(Worksheet(title=tr("Sheet 1")))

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
        if card.chart() is not None:
            card.chart().cursor_moved.connect(self._signals.cursor_moved)
            card.chart().cursor_left.connect(self._on_chart_cursor_left)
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
                    tr("Component ‘{title}’ could not be updated: {error}").format(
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
            # Built-in templates first.
            for name in builtin_template_names():
                combo.addItem(tr("[Template] {n}").format(n=name), _builtin_key(name))
            # Then user workbooks from disk, by file.
            for path in list_user_workbooks():
                combo.addItem(path.stem, _user_key(path))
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
                tr("Workbook"),
                tr("Failed to load workbook: {err}").format(err=exc),
            )
            # The workbook on screen is still the previous one.
            self._reselect_origin()
            return
        self._activate_workbook(workbook, origin)

    def _load_template(self, name: str) -> None:
        if not self._confirm_discard_if_dirty():
            return
        try:
            workbook = builtin_template(name)
        except KeyError:
            return
        self._activate_workbook(workbook, _builtin_key(name))

    def _save_workbook_as(self) -> None:
        # "Save as…" always asks for a name, so the user can fork a
        # workbook even when the active one already has a file.
        self._save_workbook(prompt_name=True)

    def _on_axis_changed(self, index: int) -> None:
        kind = self._axis_combo.itemData(index) or "distance"
        if kind == self._axis_kind:
            return
        self._axis_kind = kind
        for card in self._all_cards():
            self._update_card(card, lambda c=card: c.set_axis_kind(kind))
        self._signals.x_axis_changed.emit(kind)
        # The axis kind is a view preference, not part of the workbook:
        # it goes to the settings and does not mark the workbook dirty.
        self._settings().setValue(_SETTINGS_AXIS, kind)

    def _add_worksheet(self) -> None:
        name, ok = QInputDialog.getText(
            self,
            tr("New worksheet"),
            tr("Worksheet name:"),
            text=tr("Sheet {n}").format(n=len(self._workbook.worksheets) + 1),
        )
        if not ok or not name.strip():
            return
        ws = Worksheet(title=name.strip())
        self._workbook.worksheets.append(ws)
        # Only the new page is built; switching to it activates it.
        index = self._ws_tabs.addTab(self._build_worksheet_page(ws), ws.title)
        self._ws_tabs.setCurrentIndex(index)
        self._mark_dirty()

    def _on_close_worksheet(self, index: int) -> None:
        page = self._page_at(index)
        if page is None:
            return
        if self._ws_tabs.count() <= 1:
            QMessageBox.information(
                self,
                tr("Worksheet"),
                tr("A workbook needs at least one worksheet."),
            )
            return
        ws = page.worksheet
        resp = QMessageBox.question(
            self,
            tr("Close worksheet"),
            tr("Remove worksheet ‘{n}’ from this workbook?").format(n=ws.title),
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
        for c in self._all_cards():
            c.set_active(c is card)
        self._active_card = card
        self._push_active_card_channels_to_dock()

    def _add_component(self, kind: str = "graph") -> None:
        page = self._current_page()
        if page is None:
            return
        title = tr("New graph") if kind == "graph" else tr("New {k}").format(k=kind)
        comp = Component(type=kind, title=title, channels=[])
        page.worksheet.components.append(comp)
        # Only the new card is built. It becomes the active one, so the
        # channels dock is ready to fill it.
        card = self._make_card(comp)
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
        # Overlay / Norm. on the card header are part of the workbook.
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
        comp.title = dlg.title
        comp.type = dlg.type
        comp.options = dlg.options
        comp.channels = list(dlg.channels)
        self._mark_dirty()
        if type_changed:
            # Another renderer: this card is rebuilt, in place and at
            # the same height. Nothing else on the worksheet changes.
            replacement = self._make_card(comp)
            was_active = card is self._active_card
            page.replace_card(card, replacement)
            if was_active:
                self._set_active_card(replacement)
        else:
            card.set_title(comp.title)

            def apply() -> None:
                card.set_channels(comp.channels)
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

    def _push_active_card_channels_to_dock(self) -> None:
        """Show the active card's channels in the dock. One way only.

        The dock mirrors the list without answering. The flag makes that
        independent of the listener: whatever is emitted on the bus while
        the push is in flight is not an edit by the user.
        """
        card = self._active_card
        channels = list(card.component.channels) if card is not None else []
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
            self._push_laps_to_cards([])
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
        for card in self._all_cards():
            self._update_card(card, lambda c=card: c.set_laps(laps))

    def _refresh_all_cards(self) -> None:
        laps = self._ordered_loaded_laps()
        if laps:
            cols = list(laps[0].enriched.columns)
            self._signals.available_columns_changed.emit(cols)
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

    def _on_external_cursor_left(self) -> None:
        for card in self._all_cards():
            card.hide_cursor()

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
        self._signals.cursor_left.emit()


__all__ = ["WorkbookTab"]
