"""Shared, ordered lap selections for comparison and whole-stint views."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QObject, Signal

from ...telemetry import LapTelemetry

# A comparison of A and B plus a separate reference can be used as each
# lap arrives. For a full stint, rebuilding every prefix costs quadratic work.
_PREVIEW_LIMIT = 3


class LapSet(QObject):
    """Keep charts and exports on the same selection throughout a load.

    Only the outstanding files of this selection can delay its next redraw.
    The loader's global batch may also include files from a previous folder.
    Each new selection immediately drops obsolete data and can reuse results
    that arrived before the previous batch finished.
    """

    changed = Signal(list)  # Published laps in selection order.
    progress = Signal(int, int)  # Outstanding files and total files.

    def __init__(
        self, loader, signals, parent: QObject | None = None, *, compare: bool = True
    ) -> None:
        super().__init__(parent)
        self._loader = loader
        self.paths: list[Path] = []
        self.loaded: dict[Path, LapTelemetry] = {}
        self.failed: dict[Path, str] = {}
        self._waiting: set[Path] = set()
        self._incoming: dict[Path, LapTelemetry] = {}
        selection = signals.laps_compared if compare else signals.laps_selected
        selection.connect(self._on_selected)
        loader.lap_loaded.connect(self._on_loaded)
        loader.lap_failed.connect(self._on_failed)

    def laps(self) -> list[LapTelemetry]:
        """The selection as drawn, including any pinned reference first."""
        return [self.loaded[path] for path in self.paths if path in self.loaded]

    def pending(self) -> int:
        """Selected files still awaiting a result, excluding failures."""
        return len(self._waiting)

    @property
    def grouped(self) -> bool:
        """Publish a complete stint in one update."""
        return len(self.paths) > _PREVIEW_LIMIT

    def _on_selected(self, paths: list[Path]) -> None:
        self.paths = [Path(path) for path in paths]
        wanted = set(self.paths)
        self.loaded.update(self._incoming)
        self._incoming.clear()
        for path in self.loaded.keys() - wanted:
            del self.loaded[path]
        self.failed.clear()
        self._waiting = wanted.difference(self.loaded)
        if self.grouped and self._waiting:
            # A retained lap must not become a temporary reference or appear
            # as a partial export while the requested reference is loading.
            self._incoming.update(self.loaded)
            self.loaded.clear()
        for path in self.paths:
            if path in self._waiting:
                self._loader.request(path)
        self.changed.emit(self.laps())
        self.progress.emit(self.pending(), len(self.paths))

    def _on_loaded(self, path: Path, lap: LapTelemetry) -> None:
        path = Path(path)
        if path not in self._waiting and path not in self.paths:
            return
        self.failed.pop(path, None)
        self._incoming[path] = lap
        self._finish(path)

    def _on_failed(self, path: Path, message: str) -> None:
        path = Path(path)
        if path not in self._waiting:
            return
        self.failed[path] = message
        self._finish(path)

    def _finish(self, path: Path) -> None:
        self._waiting.discard(path)
        if not self._waiting or not self.grouped:
            self.loaded.update(self._incoming)
            self._incoming.clear()
            self.changed.emit(self.laps())
        self.progress.emit(self.pending(), len(self.paths))


__all__ = ["LapSet"]
