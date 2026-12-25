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

import unicodedata
from collections.abc import Iterable

from PySide6.QtCore import QSettings, Qt
from PySide6.QtGui import QColor, QStandardItem
from PySide6.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QHeaderView,
    QInputDialog,
    QLabel,
    QLineEdit,
    QMenu,
    QMessageBox,
    QPushButton,
    QTreeView,
    QVBoxLayout,
    QWidget,
)

from ...lfs_paths import settings as app_settings
from ...telemetry.channels import CHANNELS
from .. import theme
from ..i18n import tr
from ..models import ChannelTreeModel
from ..signals import SignalBus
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


def channel_search_key(text: str) -> str:
    """Fold accents, case and superscripts for channel and unit searches."""
    return "".join(
        char
        for char in unicodedata.normalize("NFKD", text.casefold())
        if not unicodedata.combining(char)
    )


class ChannelsDock(QWidget):
    """Tree view of channels grouped by category, with check-state toggles."""

    def __init__(self, signals: SignalBus, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._signals = signals
        self._model = ChannelTreeModel(self)
        self._selection: list[str] = []
        self._channel_limit = MAX_SELECTED_CHANNELS
        self._search_rows = self._prepare_groups()
        self._expanded_before_filter: list[bool] | None = None
        self._view = QTreeView(self)
        self._view.setModel(self._model)
        self._view.setAlternatingRowColors(True)
        self._view.setSelectionMode(QTreeView.SelectionMode.NoSelection)
        self._view.setUniformRowHeights(True)
        self._view.setHeaderHidden(False)
        self._view.setIndentation(12)
        self._view.setStyleSheet("QTreeView::item { padding: 2px 0; }")
        self._view.expandAll()
        header = self._view.header()
        header.setStretchLastSection(False)
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self._empty = QLabel(tr("No matching channels"), self)
        self._empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
        theme.set_style(self._empty, "color: @soft;")
        self._search = QLineEdit(self)
        self._search.setPlaceholderText(tr("Name, ID or unit…"))
        self._search.setAccessibleName(self._search.placeholderText())
        self._search.setClearButtonEnabled(True)
        self._search.textChanged.connect(self._filter_rows)
        self._available_only = QPushButton(self)
        self._selected_only = QPushButton(tr("Selected"), self)
        filters = QHBoxLayout()
        for button in (self._available_only, self._selected_only):
            button.setCheckable(True)
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            theme.set_style(
                button,
                """
                QPushButton { padding: 4px 6px; color: @ink; }
                QPushButton:checked {
                    color: @hit; background: @active; border-color: @accent;
                }
                QPushButton:focus { border-color: @accent; }
            """,
            )
            button.toggled.connect(self._filter_rows)
            filters.addWidget(button, 1)

        # A single selector leaves room for the name and all actions,
        # even when the dock is narrow or a saved preset has a long name.
        self._preset_combo = QComboBox(self)
        self._preset_combo.setAccessibleName(tr("Preset:"))
        self._preset_combo.setSizeAdjustPolicy(
            QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon
        )
        self._preset_combo.setMinimumContentsLength(8)
        self._preset_combo.setToolTip(
            tr("Saved channel selections. Pick one to apply it."),
        )
        self._actions = QPushButton(tr("Actions"), self)
        self._actions.setStyleSheet("QPushButton { padding-right: 20px; }")
        menu = QMenu(self._actions)
        self._actions.setMenu(menu)
        self._preset_save = menu.addAction(tr("Save…"))
        self._preset_save.setToolTip(
            tr("Save the current channel selection as a named preset."),
        )
        self._preset_save.triggered.connect(self._action_save_preset)
        self._preset_delete = menu.addAction(tr("Delete"))
        self._preset_delete.setToolTip(tr("Delete the selected preset."))
        self._preset_delete.triggered.connect(self._action_delete_preset)
        menu.addSeparator()
        menu.addAction(tr("Clear all")).triggered.connect(self.clear_all)
        menu.addSeparator()
        menu.addAction(tr("Expand")).triggered.connect(self._view.expandAll)
        menu.addAction(tr("Collapse")).triggered.connect(self._view.collapseAll)
        self._preset_combo.activated.connect(self._on_preset_activated)
        self._preset_combo.currentIndexChanged.connect(self._update_preset_actions)

        preset_row = QHBoxLayout()
        preset_row.setContentsMargins(0, 0, 0, 0)
        preset_row.addWidget(self._preset_combo, 1)
        preset_row.addWidget(self._actions)

        # ----- Selection-count status ----------------------------------
        self._status = QLabel(self)
        self._status.setWordWrap(True)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(6, 6, 6, 6)
        layout.setSpacing(4)
        layout.addLayout(preset_row)
        layout.addWidget(self._search)
        layout.addLayout(filters)
        layout.addWidget(self._view, 1)
        layout.addWidget(self._empty, 1)
        layout.addWidget(self._status)

        self._model.itemChanged.connect(self._on_item_changed)
        self._suppress_signal = False
        signals.available_columns_changed.connect(self.set_available_columns)
        signals.channels_requested.connect(self.show_selection)
        self._reload_presets()
        self._update_status()
        self._update_availability()

        theme.on_skin_change(self._recolour_groups)

    def _recolour_groups(self) -> None:
        for i in range(self._model.rowCount()):
            self._model.item(i, 0).setForeground(QColor(theme.current_skin().accent))

    def _prepare_groups(self) -> list[list[tuple[str, str]]]:
        """Cache each fixed tree row once, including the original English name."""
        groups = []
        for i in range(self._model.rowCount()):
            group = self._model.item(i, 0)
            font = self.font()
            font.setBold(True)
            group.setFont(font)
            group.setForeground(QColor(theme.current_skin().accent))
            rows = []
            for j in range(group.rowCount()):
                item = group.child(j, 0)
                column = item.data(ChannelTreeModel.ColumnRole)
                info = CHANNELS[column]
                fields = (
                    item.text(),
                    info.label,
                    column,
                    info.units,
                    group.child(j, 1).text(),
                    group.text(),
                    info.group,
                )
                rows.append((column, channel_search_key(" ".join(fields))))
            groups.append(rows)
        return groups

    def _update_availability(self) -> None:
        count = len(self._model.available_columns() & self._model.known_columns())
        self._available_only.setText(tr("Available ({n})").format(n=count))
        self._filter_rows()

    def _filter_rows(self) -> None:
        """Only hide rows. Filtering never changes a card or emits a selection."""
        words = channel_search_key(self._search.text()).split()
        available = self._model.available_columns() if self._available_only.isChecked() else None
        selected = self._selection if self._selected_only.isChecked() else None
        filtering = bool(words) or available is not None or selected is not None
        if filtering and self._expanded_before_filter is None:
            self._expanded_before_filter = [
                self._view.isExpanded(self._model.index(i, 0))
                for i in range(len(self._search_rows))
            ]
        any_visible = False
        for i, rows in enumerate(self._search_rows):
            parent = self._model.index(i, 0)
            visible = False
            for j, (column, key) in enumerate(rows):
                matches = (
                    (available is None or column in available)
                    and (selected is None or column in selected)
                    and all(word in key for word in words)
                )
                if self._view.isRowHidden(j, parent) == matches:
                    self._view.setRowHidden(j, parent, not matches)
                visible |= matches
            self._view.setRowHidden(i, parent.parent(), not visible)
            if filtering and visible:
                self._view.expand(parent)
            elif not filtering and self._expanded_before_filter is not None:
                self._view.setExpanded(parent, self._expanded_before_filter[i])
            any_visible |= visible
        if not filtering:
            self._expanded_before_filter = None
        self._empty.setVisible(not any_visible)
        self._view.setVisible(any_visible)

    # ------------------------------------------------------------------
    # Public
    # ------------------------------------------------------------------

    def set_available_columns(self, columns: Iterable[str]) -> None:
        """Enable the channels the loaded lap has. Never changes the selection.

        Loading a lap only decides which rows can be ticked; it emits
        nothing, so it cannot reach a workbook card.
        """
        cols = list(columns)
        if set(cols) == self._model.available_columns():
            return
        self._suppress_signal = True
        try:
            self._model.set_available_columns(cols)
        finally:
            self._suppress_signal = False
        self._update_availability()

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

    def set_channel_limit(self, limit: int) -> None:
        """Constrain edits on this card, without rewriting the previous selection."""
        self._channel_limit = max(1, min(limit, MAX_SELECTED_CHANNELS))
        self._update_status()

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
        self._set_selection(cols[: self._channel_limit])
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
        elif len(self._selection) >= self._channel_limit:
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
                ).format(n=self._channel_limit),
            )
            theme.set_style(self._status, "color: @bad; padding: 2px; font-weight: bold;")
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
                max=self._channel_limit,
                hidden=hidden,
            )
        else:
            text = tr("{n} / {max} channels selected.").format(
                n=n,
                max=self._channel_limit,
            )
        self._status.setText(text)
        theme.set_style(self._status, "color: @accent; padding: 2px;")
        if self._selected_only.isChecked():
            self._filter_rows()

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
            # Keep built-in actions separate from user presets keyed by name.
            # Unbound methods do not retain the dock through the combo model.
            self._preset_combo.addItem(tr("Defaults"), ChannelsDock.apply_defaults)
            self._preset_combo.addItem(tr("Friction circle"), ChannelsDock.apply_friction_circle)
            self._preset_combo.setItemData(
                2,
                tr(
                    "Show the channels needed to read a friction-circle / "
                    "g-g diagram: long+lat acceleration and per-wheel "
                    "μ-use.",
                ),
                Qt.ItemDataRole.ToolTipRole,
            )
            self._preset_combo.addItem(tr("Load transfer"), ChannelsDock.apply_load_transfer)
            self._preset_combo.setItemData(
                3,
                tr("Show vertical-load per wheel plus longitudinal / lateral transfer."),
                Qt.ItemDataRole.ToolTipRole,
            )
            presets = self._load_presets()
            if presets:
                self._preset_combo.insertSeparator(self._preset_combo.count())
            for name in sorted(presets):
                self._preset_combo.addItem(name, name)
        finally:
            self._preset_combo.blockSignals(False)
        self._update_preset_actions()

    def _update_preset_actions(self) -> None:
        name = self._preset_combo.currentData()
        self._preset_delete.setEnabled(isinstance(name, str) and bool(name))

    def _on_preset_activated(self, _idx: int) -> None:
        name = self._preset_combo.currentData()
        if callable(name):
            name(self)
            return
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
        if not isinstance(name, str) or not name:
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
    "channel_search_key",
]
