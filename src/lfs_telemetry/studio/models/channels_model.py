"""Channel tree (group → channel) backed by the registry in ``telemetry.channels``.

A ``QStandardItemModel`` of three levels:

* invisibleRootItem
  * Group (e.g. "Driver", "Engine", "Tyre") — non-checkable
    * Channel (column name, label, units) — checkable

We keep the model storage simple (no database) because the registry
fits in a few hundred items; the dock view renders it via ``QTreeView``.

Two independent properties are shown per channel:

* *enabled* — the loaded lap has that column (:meth:`set_available_columns`);
* *ticked* — the channel belongs to the selection being shown
  (:meth:`set_checked_columns`).

They are deliberately not coupled: a ticked channel the loaded lap lacks
stays ticked and greyed out, so showing a selection never changes it.
"""

from __future__ import annotations

from collections.abc import Iterable

from PySide6.QtCore import Qt
from PySide6.QtGui import QStandardItem, QStandardItemModel

from ...telemetry import ChannelInfo, channels_by_group
from ...telemetry.display import display_for
from ..i18n import channel_group, channel_text, current_language, tr

# Display order of the groups in the channel tree.
_GROUP_ORDER: tuple[str, ...] = (
    "Driver",
    "Engine",
    "Vehicle",
    "Chassis",
    "Suspension",
    "Tyre",
    "Derived",
    "Aids",
    "Other",
)


class ChannelTreeModel(QStandardItemModel):
    """Two-level tree (group → channel). Channels are checkable."""

    ColumnRole = int(Qt.ItemDataRole.UserRole) + 1

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setHorizontalHeaderLabels([tr("Channel"), tr("Units")])
        self._available_columns: set[str] = set()
        # column name -> (name item, units item), in tree order.
        self._items: dict[str, tuple[QStandardItem, QStandardItem]] = {}
        self._populate(channels_by_group())

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def set_available_columns(self, columns: Iterable[str]) -> None:
        """Enable channels present in ``columns``, disable the rest.

        Disabled rows stay visible (greyed out) so the user understands
        which signals would appear with a richer capture; this matches
        MoTeC's behaviour and avoids a panel that mutates wildly across
        captures. Tick marks are left alone: see the module docstring.
        """
        cols = set(columns)
        if cols == self._available_columns:
            return
        self._available_columns = cols
        for column, (name_item, units_item) in self._items.items():
            flags = (
                (
                    Qt.ItemFlag.ItemIsEnabled
                    | Qt.ItemFlag.ItemIsSelectable
                    | Qt.ItemFlag.ItemIsUserCheckable
                )
                if column in cols
                else Qt.ItemFlag.NoItemFlags
            )
            name_item.setFlags(flags)
            units_item.setFlags(flags)

    def available_columns(self) -> set[str]:
        """Columns of the loaded lap (empty until a lap is loaded)."""
        return set(self._available_columns)

    def known_columns(self) -> set[str]:
        """Every channel the tree has a row for (the registry)."""
        return set(self._items)

    def set_checked_columns(self, columns: Iterable[str]) -> None:
        """Make the tick marks mirror ``columns`` exactly.

        Channels the loaded lap lacks are ticked as well (they show as
        ticked and greyed out); every other row is unticked.
        """
        wanted = set(columns)
        for column, (name_item, _units_item) in self._items.items():
            state = Qt.CheckState.Checked if column in wanted else Qt.CheckState.Unchecked
            if name_item.checkState() != state:
                name_item.setCheckState(state)

    def checked_columns(self) -> list[str]:
        """Return checked channel column names in tree order (stable)."""
        return [
            column
            for column, (name_item, _units_item) in self._items.items()
            if name_item.checkState() == Qt.CheckState.Checked
        ]

    # ------------------------------------------------------------------
    # Population
    # ------------------------------------------------------------------

    def _populate(self, groups: dict[str, list[ChannelInfo]]) -> None:
        lang = current_language()
        ordered = [g for g in _GROUP_ORDER if g in groups] + [
            g for g in sorted(groups) if g not in _GROUP_ORDER
        ]
        for group in ordered:
            group_item = QStandardItem(channel_group(group))
            group_item.setEditable(False)
            group_item.setSelectable(False)
            group_item.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable)
            blank = QStandardItem("")
            blank.setEditable(False)
            blank.setFlags(Qt.ItemFlag.ItemIsEnabled)
            for info in groups[group]:
                name = QStandardItem(channel_text(info.column).label)
                name.setEditable(False)
                name.setData(info.column, self.ColumnRole)
                name.setData(
                    info.tooltip_html(translate=tr, language=lang), Qt.ItemDataRole.ToolTipRole
                )
                name.setCheckable(True)
                name.setCheckState(Qt.CheckState.Unchecked)
                # Disabled by default until we know which columns the
                # selected lap actually has; ``set_available_columns``
                # flips the right ones on.
                name.setFlags(Qt.ItemFlag.NoItemFlags)
                units = QStandardItem(display_for(info.column, info.units).unit)
                units.setEditable(False)
                units.setData(
                    info.tooltip_html(translate=tr, language=lang), Qt.ItemDataRole.ToolTipRole
                )
                units.setFlags(Qt.ItemFlag.NoItemFlags)
                group_item.appendRow([name, units])
                self._items[info.column] = (name, units)
            self.appendRow([group_item, blank])


__all__ = ["ChannelTreeModel"]
