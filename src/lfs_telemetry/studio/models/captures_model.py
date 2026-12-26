"""``QAbstractTableModel`` over the capture catalog, for the captures dock.

The rows are :class:`~lfs_telemetry.telemetry.catalog.CaptureInfo`
records, one per file, identified by path. The model is updated *in
place*: :meth:`CapturesTableModel.sync` removes the rows of files that
are gone, changes the rows that changed and adds the new ones, and
:meth:`~CapturesTableModel.upsert` does the same for one file. It is never
reset by a refresh, so the view keeps its selection, its scroll position
and its sort while captures come and go (a lap written during a capture,
a file read in the background).

Sorting is delegated to ``QSortFilterProxyModel`` in the view, which must
sort by :attr:`CapturesTableModel.SortRole`: that role gives numbers for
the numeric columns, so 9.8 s comes before 10.2 s.
"""

from __future__ import annotations

import os
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from PySide6.QtCore import QAbstractTableModel, QModelIndex, QPersistentModelIndex, Qt

from ...telemetry import CaptureInfo
from ...telemetry.csv_meta import KIND_IMPORT, KIND_SESSION
from ..i18n import tr

_LEFT = Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
_RIGHT = Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter


@dataclass(frozen=True)
class _Col:
    key: str
    align: Qt.AlignmentFlag = _LEFT


_COLUMNS: tuple[_Col, ...] = (
    _Col("file"),
    _Col("kind"),
    _Col("car"),
    _Col("track"),
    _Col("samples", _RIGHT),
    _Col("lap_time_s", _RIGHT),
    _Col("distance_m", _RIGHT),
    _Col("size_kb", _RIGHT),
    _Col("folder"),
)


def _headers() -> tuple[str, ...]:
    """Column titles, in the language of the application."""
    return (
        tr("File"),
        tr("Type"),
        tr("Car"),
        tr("Track"),
        tr("Samples"),
        tr("Lap (s)"),
        tr("Dist (m)"),
        tr("Size (KB)"),
        tr("Folder"),
    )


def _path_key(path: str | Path) -> str:
    """Identity of a file in the model (the same file whatever the spelling)."""
    return os.path.normcase(os.path.abspath(path))


def kind_text(cap: CaptureInfo) -> str:
    """What the "Type" column says about a capture."""
    if cap.pending:
        return "…"  # not read yet
    if cap.kind == KIND_SESSION:
        return tr("Session")
    name = tr("Import") if cap.kind == KIND_IMPORT else tr("Lap")
    if cap.lap_index is not None:
        name = f"{name} {cap.lap_index}"
    if not cap.complete:
        return tr("{lap} (partial)").format(lap=name)
    if cap.race_start:
        return tr("{lap} (start)").format(lap=name)
    return name


#: Written before the name of a lap fixed as reference.
REFERENCE_MARK = "★"


class CapturesTableModel(QAbstractTableModel):
    """Read-only view of a list of :class:`CaptureInfo`, updated in place."""

    PathRole = int(Qt.ItemDataRole.UserRole) + 1
    #: The value a column is sorted by: a number for the numeric columns
    #: (the text shown would put "10.2" before "9.8"), lower-case text
    #: for the others. Set it on the proxy with ``setSortRole``.
    SortRole = int(Qt.ItemDataRole.UserRole) + 2

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._rows: list[CaptureInfo] = []
        self._row_index: dict[str, int] | None = {}
        # The workspace: the folder of a capture is shown from here on.
        self._root = Path()
        # The laps fixed as reference (one per car and track), as keys.
        self._references: frozenset[str] = frozenset()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def set_root(self, root: Path) -> None:
        """The captures are those of the workspace ``root``."""
        if root == self._root:
            return
        self._root = root
        if self._rows:
            column = len(_COLUMNS) - 1
            self.dataChanged.emit(self.index(0, column), self.index(len(self._rows) - 1, column))

    def set_captures(self, captures: Sequence[CaptureInfo]) -> None:
        """Replace the entire row set in one ``modelReset`` cycle.

        The view loses its selection: use :meth:`sync` to refresh a list
        the user is looking at.
        """
        self.beginResetModel()
        self._rows = list(captures)
        self._row_index = None
        self.endResetModel()

    def sync(self, captures: Sequence[CaptureInfo]) -> None:
        """Make the rows be ``captures`` without resetting the model.

        Rows are matched by path. A file that is still there keeps its
        row (updated if its record changed), so a selection on it
        survives; rows of files that are gone are removed and new files
        are appended.
        """
        wanted = {_path_key(cap.path): cap for cap in captures}
        # 1. Remove what is gone, from the bottom up, in runs.
        removed = sorted(row for key, row in self._row_of.items() if key not in wanted)
        while removed:
            first = last = removed.pop()
            while removed and removed[-1] == first - 1:
                first = removed.pop()
            self._remove_rows(first, last)
        # 2. Update what changed; 3. append what is new.
        new: list[tuple[str, CaptureInfo]] = []
        index = self._row_of
        for key, cap in wanted.items():
            at = index.get(key)
            if at is None:
                new.append((key, cap))
            elif self._rows[at] != cap:
                self._replace(at, cap)
        if new:
            self._append_rows(new)

    def _append_rows(self, rows: list[tuple[str, CaptureInfo]]) -> None:
        first = len(self._rows)
        self.beginInsertRows(QModelIndex(), first, first + len(rows) - 1)
        index = self._row_of
        for key, capture in rows:
            index[key] = len(self._rows)
            self._rows.append(capture)
        self.endInsertRows()

    def upsert(self, capture: CaptureInfo) -> None:
        """Add ``capture``, or update the row of its file."""
        key = _path_key(capture.path)
        at = self._row_of.get(key)
        if at is None:
            self._append_rows([(key, capture)])
        elif self._rows[at] != capture:
            self._replace(at, capture)

    def remove(self, path: str | Path) -> None:
        """Drop the row of ``path``, if it has one."""
        at = self._row_of.get(_path_key(path))
        if at is None:
            return
        self._remove_rows(at, at)

    def _remove_rows(self, first: int, last: int) -> None:
        self.beginRemoveRows(QModelIndex(), first, last)
        del self._rows[first : last + 1]
        self._row_index = None
        self.endRemoveRows()

    def captures(self) -> list[CaptureInfo]:
        """The records behind the rows, in row order."""
        return list(self._rows)

    def capture_at(self, row: int) -> CaptureInfo | None:
        if 0 <= row < len(self._rows):
            return self._rows[row]
        return None

    def path_at(self, row: int) -> Path | None:
        cap = self.capture_at(row)
        return Path(cap.path) if cap else None

    def row_of(self, path: str | Path) -> int:
        """Row of the file ``path``, ``-1`` if it is not listed."""
        return self._row_of.get(_path_key(path), -1)

    @property
    def _row_of(self) -> dict[str, int]:
        # Rebuild once after a batch of removals, or sooner if a slot
        # queries the new row numbers from inside rowsRemoved.
        if self._row_index is None:
            self._row_index = {_path_key(cap.path): row for row, cap in enumerate(self._rows)}
        return self._row_index

    def _replace(self, row: int, capture: CaptureInfo) -> None:
        self._rows[row] = capture
        self.dataChanged.emit(self.index(row, 0), self.index(row, len(_COLUMNS) - 1))

    # ------------------------------------------------------------------
    # QAbstractTableModel
    # ------------------------------------------------------------------

    def rowCount(
        self,
        parent: QModelIndex | QPersistentModelIndex = QModelIndex(),  # noqa: B008 - Qt override signature
    ) -> int:
        return 0 if parent.isValid() else len(self._rows)

    def columnCount(
        self,
        parent: QModelIndex | QPersistentModelIndex = QModelIndex(),  # noqa: B008 - Qt override signature
    ) -> int:
        return 0 if parent.isValid() else len(_COLUMNS)

    def headerData(
        self,
        section: int,
        orientation: Qt.Orientation,
        role: int = Qt.ItemDataRole.DisplayRole,
    ) -> Any:
        if role != Qt.ItemDataRole.DisplayRole:
            return None
        if orientation == Qt.Orientation.Horizontal:
            return _headers()[section]
        return section + 1

    def data(
        self,
        index: QModelIndex | QPersistentModelIndex,
        role: int = Qt.ItemDataRole.DisplayRole,
    ) -> Any:
        if not index.isValid():
            return None
        cap = self._rows[index.row()]
        col = _COLUMNS[index.column()]
        if role == Qt.ItemDataRole.DisplayRole:
            text = self._render(cap, col.key)
            if col.key == "file" and self.is_reference(cap.path):
                return f"{REFERENCE_MARK} {text}"
            return text
        if role == Qt.ItemDataRole.TextAlignmentRole:
            return int(col.align)
        if role == self.SortRole:
            return self._sort_value(cap, col.key)
        if role == self.PathRole:
            return str(cap.path)
        if role == Qt.ItemDataRole.ToolTipRole:
            tip = self._tooltip(cap)
            if self.is_reference(cap.path):
                tip += "\n" + tr("Reference lap for this car and track.")
            return tip
        return None

    # ------------------------------------------------------------------
    # Reference laps
    # ------------------------------------------------------------------

    def set_reference_paths(self, paths: Sequence[str | Path]) -> None:
        """Mark these files as the laps fixed as reference (a star by their name)."""
        new = frozenset(_path_key(p) for p in paths)
        if new == self._references:
            return
        changed = new ^ self._references
        self._references = new
        for row, cap in enumerate(self._rows):
            if _path_key(cap.path) in changed:
                cell = self.index(row, 0)
                self.dataChanged.emit(cell, cell)

    def is_reference(self, path: str | Path) -> bool:
        return _path_key(path) in self._references

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def folder_text(self, folder: Path) -> str:
        """``folder`` from the workspace on, as the "Folder" column says it."""
        try:
            inside = folder.relative_to(self._root)
        except ValueError:
            return str(folder)
        return str(inside) if inside.parts else ""

    def _render(self, cap: CaptureInfo, key: str) -> str:
        if key == "file":
            return Path(cap.path).name
        if key == "folder":
            return self.folder_text(Path(cap.path).parent)
        if key == "kind":
            return kind_text(cap)
        if key == "car":
            return cap.car or ""
        if key == "track":
            return cap.track or ""
        if key == "samples":
            return f"{cap.samples:,}" if cap.samples else ""
        if key == "lap_time_s":
            return "" if cap.lap_time_s is None else f"{cap.lap_time_s:.3f}"
        if key == "distance_m":
            return "" if cap.distance_m is None else f"{cap.distance_m:.1f}"
        if key == "size_kb":
            return f"{cap.file_size_bytes / 1024.0:.1f}"
        return ""

    def _sort_value(self, cap: CaptureInfo, key: str) -> float | int | str:
        """What a cell is sorted by. A cell without a value goes last."""
        last = float("inf")
        if key == "file":
            return Path(cap.path).name.lower()
        if key == "folder":
            return self.folder_text(Path(cap.path).parent).lower()
        if key == "kind":
            # Sessions first, then the laps by their number.
            if cap.kind == KIND_SESSION:
                return -1.0
            return last if cap.lap_index is None else float(cap.lap_index)
        if key == "car":
            return (cap.car or "").lower()
        if key == "track":
            return (cap.track or "").lower()
        if key == "samples":
            return int(cap.samples)
        if key == "lap_time_s":
            return last if cap.lap_time_s is None else float(cap.lap_time_s)
        if key == "distance_m":
            return last if cap.distance_m is None else float(cap.distance_m)
        if key == "size_kb":
            return int(cap.file_size_bytes)
        return ""

    @staticmethod
    def _tooltip(cap: CaptureInfo) -> str:
        lines = [str(cap.path)]
        if cap.pending:
            lines.append(tr("Reading this capture…"))
        elif cap.is_session:
            lines.append(tr("Session file: everything recorded in one run, not a lap."))
        elif not cap.complete:
            lines.append(tr("Not a whole lap: left out of averages and trends."))
        elif cap.lap_time_s is not None:
            lines.append(
                tr("Lap time reported by LFS.")
                if cap.lap_time_official
                else tr("Lap time measured in the file (LFS reported none).")
            )
        return "\n".join(lines)


__all__ = ["CapturesTableModel", "kind_text"]
