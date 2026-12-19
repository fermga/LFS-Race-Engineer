"""Channel browser dock: tree of groups → channels with checkboxes.

The dock edits the channel list of whichever workbook card is active. Two
directions, kept strictly apart:

* **Showing** a selection (``SignalBus.channels_requested``, sent when a
  card becomes active): the dock mirrors the list and emits nothing.
* **Changing** it (a tick, a preset button, "Clear all"): the dock emits
  ``SignalBus.channels_changed`` with the new list.

The dock keeps the selection as an ordered list of its own, not as "the
ticked rows of the tree". A card may hold channels the tree cannot tick
normally (absent from the loaded lap, or not in the registry at all);
they must survive when the user ticks something else, and the order the
card was built with must survive too, because the chart assigns colours
by position.
"""

from __future__ import annotations

from collections.abc import Iterable

from PySide6.QtCore import QSettings, Qt
from PySide6.QtGui import QStandardItem
from PySide6.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QHeaderView,
    QInputDialog,
    QLabel,
    QMessageBox,
    QPushButton,
    QToolBar,
    QTreeView,
    QVBoxLayout,
    QWidget,
)

from ...lfs_paths import settings as app_settings
from ..i18n import tr
from ..models import ChannelTreeModel
from ..signals import SignalBus
from ..theme import STATUS_ERROR_COLOR
from ..workbooks import MAX_CHANNELS_PER_COMPONENT

# Hard cap on simultaneously plotted channels: above this the chart
# stack and the track-map overlay degrade. Enforced at tick time.
MAX_SELECTED_CHANNELS = MAX_CHANNELS_PER_COMPONENT

# Suggested defaults: the channels a first look at a lap needs.
DEFAULT_CHANNELS: tuple[str, ...] = (
    "speed_ms",
    "throttle",
    "brake",
    "input_steer",
    "rpm",
    "gear_lfs",
)

# Pre-canned analytical channel groups for one-click engineering views.
FRICTION_CIRCLE_CHANNELS: tuple[str, ...] = (
    # Car-frame accelerations: the raw accel_x / accel_y are components in
    # the axes of the map and say nothing about braking or cornering.
    "accel_long_mps2",
    "accel_lat_mps2",
    "friction_use_FL",
    "friction_use_FR",
    "friction_use_RL",
    "friction_use_RR",
)
LOAD_TRANSFER_CHANNELS: tuple[str, ...] = (
    "wheel_FL_vertical_load_n",
    "wheel_FR_vertical_load_n",
    "wheel_RL_vertical_load_n",
    "wheel_RR_vertical_load_n",
    "transfer_long_n_real",
    "transfer_lat_n_real",
    "load_front_frac",
    "load_left_frac",
)

_PRESETS_KEY = "telemetry/presets"


class ChannelsDock(QWidget):
    """Tree view of channels grouped by category, with check-state toggles."""

    def __init__(self, signals: SignalBus, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._signals = signals
        self._model = ChannelTreeModel(self)
        self._view = QTreeView(self)
        self._view.setModel(self._model)
        self._view.setAlternatingRowColors(True)
        self._view.setSelectionMode(QTreeView.SelectionMode.NoSelection)
        self._view.setUniformRowHeights(True)
        self._view.setHeaderHidden(False)
        self._view.expandAll()
        header = self._view.header()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        # Suppress the indicator column (the tree branch) so the layout
        # is more compact — channel names and check marks are enough.

        self._toolbar = QToolBar(self)
        clear = QPushButton(tr("Clear all"), self)
        clear.clicked.connect(self.clear_all)
        defaults = QPushButton(tr("Defaults"), self)
        defaults.clicked.connect(self.apply_defaults)
        friction = QPushButton(tr("Friction circle"), self)
        friction.setToolTip(
            tr(
                "Show the channels needed to read a friction-circle / "
                "g-g diagram: long+lat acceleration and per-wheel "
                "μ-use.",
            ),
        )
        friction.clicked.connect(self.apply_friction_circle)
        load = QPushButton(tr("Load transfer"), self)
        load.setToolTip(
            tr(
                "Show vertical-load per wheel plus longitudinal / lateral transfer.",
            ),
        )
        load.clicked.connect(self.apply_load_transfer)
        expand = QPushButton(tr("Expand"), self)
        expand.clicked.connect(self._view.expandAll)
        collapse = QPushButton(tr("Collapse"), self)
        collapse.clicked.connect(self._view.collapseAll)
        for btn in (defaults, friction, load, clear, expand, collapse):
            self._toolbar.addWidget(btn)

        # ----- Named presets -------------------------------------------
        self._preset_combo = QComboBox(self)
        self._preset_combo.setMinimumWidth(140)
        self._preset_combo.setToolTip(
            tr("Saved channel selections. Pick one to apply it."),
        )
        self._preset_save = QPushButton(tr("Save…"), self)
        self._preset_save.setToolTip(
            tr("Save the current channel selection as a named preset."),
        )
        self._preset_save.clicked.connect(self._action_save_preset)
        self._preset_delete = QPushButton(tr("Delete"), self)
        self._preset_delete.setToolTip(tr("Delete the selected preset."))
        self._preset_delete.clicked.connect(self._action_delete_preset)
        self._preset_combo.activated.connect(self._on_preset_activated)

        preset_row = QHBoxLayout()
        preset_row.setContentsMargins(0, 0, 0, 0)
        preset_row.addWidget(QLabel(tr("Preset:"), self))
        preset_row.addWidget(self._preset_combo, 1)
        preset_row.addWidget(self._preset_save)
        preset_row.addWidget(self._preset_delete)

        # ----- Selection-count status ----------------------------------
        self._status = QLabel(self)
        self._status.setStyleSheet("color: #888; padding: 2px;")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(6, 6, 6, 6)
        layout.setSpacing(4)
        layout.addWidget(self._toolbar)
        layout.addLayout(preset_row)
        layout.addWidget(self._view, 1)
        layout.addWidget(self._status)

        # The selection being shown and edited, in the order the card
        # holds it. The tree's tick marks are a view of this list.
        self._selection: list[str] = []
        self._model.itemChanged.connect(self._on_item_changed)
        self._suppress_signal = False
        signals.available_columns_changed.connect(self.set_available_columns)
        signals.channels_requested.connect(self.show_selection)
        self._reload_presets()
        self._update_status()

    # ------------------------------------------------------------------
    # Public
    # ------------------------------------------------------------------

    def set_available_columns(self, columns: Iterable[str]) -> None:
        """Enable the channels the loaded lap has. Never changes the selection.

        Loading a lap only decides which rows can be ticked; it emits
        nothing, so it cannot reach a workbook card.
        """
        cols = list(columns)
        self._suppress_signal = True
        try:
            self._model.set_available_columns(cols)
        finally:
            self._suppress_signal = False

    def show_selection(self, columns: Iterable[str]) -> None:
        """Mirror ``columns`` in the tree without emitting anything.

        This is the "a card became active" direction. Channels the tree
        cannot tick (absent from the lap or from the registry) are kept
        in the selection and counted in the status line.
        """
        self._set_selection(columns)

    def selection(self) -> list[str]:
        """The selection being shown, in card order."""
        return list(self._selection)

    def apply_defaults(self) -> None:
        self._apply_preset(DEFAULT_CHANNELS)

    def apply_friction_circle(self) -> None:
        """Tick the channels needed for friction-circle inspection."""
        self._apply_preset(FRICTION_CIRCLE_CHANNELS)

    def apply_load_transfer(self) -> None:
        """Tick the per-wheel load + chassis transfer channels."""
        self._apply_preset(LOAD_TRANSFER_CHANNELS)

    def _apply_preset(self, columns: Iterable[str]) -> None:
        """Replace the selection with a preset (a user action: it emits).

        With a lap loaded, channels that lap lacks are skipped. With no
        lap loaded nothing is known to be missing, so every registered
        channel of the preset is taken. The cap applies here as well.
        """
        available = self._model.available_columns()
        known = self._model.known_columns()
        cols = [c for c in dict.fromkeys(columns) if (c in available if available else c in known)]
        self._set_selection(cols[:MAX_SELECTED_CHANNELS])
        self._emit()

    def clear_all(self, *, emit: bool = True) -> None:
        self._set_selection([])
        if emit:
            self._emit()

    def checked_columns(self) -> list[str]:
        """The selected channels, in card order (see :meth:`selection`)."""
        return self.selection()

    # ------------------------------------------------------------------
    # Internals
    # ------------------------------------------------------------------

    def _set_selection(self, columns: Iterable[str]) -> None:
        """Store the selection and repaint the tick marks, silently."""
        self._selection = list(dict.fromkeys(str(c) for c in columns))
        self._suppress_signal = True
        try:
            self._model.set_checked_columns(self._selection)
        finally:
            self._suppress_signal = False
        self._update_status()

    def _on_item_changed(self, item: QStandardItem) -> None:
        if self._suppress_signal or not item.isCheckable():
            return
        column = item.data(ChannelTreeModel.ColumnRole)
        if not isinstance(column, str):
            return
        checked = item.checkState() == Qt.CheckState.Checked
        if checked == (column in self._selection):
            return  # not a tick change (e.g. the row was enabled or disabled)
        if not checked:
            self._selection.remove(column)
        elif len(self._selection) >= MAX_SELECTED_CHANNELS:
            # Enforce the hard cap: revert the tick and warn via the
            # status label. The whole selection counts, including the
            # channels the tree cannot show.
            self._suppress_signal = True
            try:
                item.setCheckState(Qt.CheckState.Unchecked)
            finally:
                self._suppress_signal = False
            self._status.setText(
                tr(
                    "Maximum {n} channels at once — untick one before adding another.",
                ).format(n=MAX_SELECTED_CHANNELS),
            )
            self._status.setStyleSheet(
                f"color: {STATUS_ERROR_COLOR}; padding: 2px; font-weight: bold;"
            )
            return
        else:
            # A new channel goes last, so the existing ones keep their
            # position (and therefore their colour on the chart).
            self._selection.append(column)
        self._update_status()
        self._emit()

    def _update_status(self) -> None:
        n = len(self._selection)
        known = self._model.known_columns()
        hidden = sum(1 for c in self._selection if c not in known)
        if hidden:
            text = tr("{n} / {max} channels selected ({hidden} not in this list).").format(
                n=n,
                max=MAX_SELECTED_CHANNELS,
                hidden=hidden,
            )
        else:
            text = tr("{n} / {max} channels selected.").format(
                n=n,
                max=MAX_SELECTED_CHANNELS,
            )
        self._status.setText(text)
        self._status.setStyleSheet("color: #888; padding: 2px;")

    # ------------------------------------------------------------------
    # Presets (QSettings-backed)
    # ------------------------------------------------------------------

    def _settings(self) -> QSettings:
        return app_settings()

    def _load_presets(self) -> dict[str, list[str]]:
        raw = self._settings().value(_PRESETS_KEY, {}) or {}
        if not isinstance(raw, dict):
            return {}
        out: dict[str, list[str]] = {}
        for name, cols in raw.items():
            if isinstance(cols, (list, tuple)):
                out[str(name)] = [str(c) for c in cols]
        return out

    def _save_presets(self, presets: dict[str, list[str]]) -> None:
        self._settings().setValue(_PRESETS_KEY, presets)

    def _reload_presets(self) -> None:
        self._preset_combo.blockSignals(True)
        try:
            self._preset_combo.clear()
            self._preset_combo.addItem(tr("(no preset)"), "")
            for name in sorted(self._load_presets()):
                self._preset_combo.addItem(name, name)
        finally:
            self._preset_combo.blockSignals(False)
        self._preset_delete.setEnabled(self._preset_combo.count() > 1)

    def _on_preset_activated(self, _idx: int) -> None:
        name = self._preset_combo.currentData()
        if not name:
            return
        presets = self._load_presets()
        cols = presets.get(name)
        if cols is None:
            return
        self._apply_preset(cols)

    def _action_save_preset(self) -> None:
        cols = self.checked_columns()
        if not cols:
            QMessageBox.information(
                self,
                tr("Save preset"),
                tr("Tick at least one channel before saving a preset."),
            )
            return
        current = self._preset_combo.currentData() or ""
        name, ok = QInputDialog.getText(
            self,
            tr("Save channel preset"),
            tr(
                "Preset name (e.g. Qualifying, Race start, Brake balance):",
            ),
            text=current if isinstance(current, str) else "",
        )
        if not ok:
            return
        name = name.strip()
        if not name:
            return
        presets = self._load_presets()
        if name in presets:
            resp = QMessageBox.question(
                self,
                tr("Overwrite preset?"),
                tr(
                    "A preset named ‘{name}’ already exists. Overwrite it?",
                ).format(name=name),
            )
            if resp != QMessageBox.StandardButton.Yes:
                return
        presets[name] = list(cols)
        self._save_presets(presets)
        self._reload_presets()
        idx = self._preset_combo.findData(name)
        if idx >= 0:
            self._preset_combo.setCurrentIndex(idx)

    def _action_delete_preset(self) -> None:
        name = self._preset_combo.currentData()
        if not name:
            return
        resp = QMessageBox.question(
            self,
            tr("Delete preset?"),
            tr("Delete preset ‘{name}’?").format(name=name),
        )
        if resp != QMessageBox.StandardButton.Yes:
            return
        presets = self._load_presets()
        presets.pop(name, None)
        self._save_presets(presets)
        self._reload_presets()

    def _emit(self) -> None:
        self._signals.channels_changed.emit(self.selection())


__all__ = [
    "DEFAULT_CHANNELS",
    "FRICTION_CIRCLE_CHANNELS",
    "LOAD_TRANSFER_CHANNELS",
    "MAX_SELECTED_CHANNELS",
    "ChannelsDock",
]
