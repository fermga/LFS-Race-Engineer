"""The laps of the selection, loaded and in order, for whoever draws them.

Every analysis tab does the same three things with the bus and the
loader: note which files are selected, ask for the ones not loaded yet,
and redraw when one arrives. :class:`LapSet` does them once. A page asks
it for :meth:`laps` and listens to :attr:`changed`; several pages can
share one set.
"""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QObject, Signal

from ...telemetry import LapTelemetry


class LapSet(QObject):
    """The selected laps that are loaded, the reference lap first.

    ``loader`` only needs ``request(path)`` and the ``lap_loaded`` signal;
    ``signals`` the ``laps_compared`` one.
    """

    #: The laps to draw changed: ``list[LapTelemetry]`` in selection order.
    changed = Signal(list)

    def __init__(self, loader, signals, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._loader = loader
        self._requested: list[Path] = []
        self._loaded: dict[Path, LapTelemetry] = {}
        # The selection with the reference lap in front (see the bus).
        signals.laps_compared.connect(self._on_selected)
        loader.lap_loaded.connect(self._on_loaded)

    def laps(self) -> list[LapTelemetry]:
        """The selected laps that have arrived, in the order of the selection."""
        return [self._loaded[path] for path in self._requested if path in self._loaded]

    def pending(self) -> int:
        """Selected laps still being loaded."""
        return sum(1 for path in self._requested if path not in self._loaded)

    def _on_selected(self, paths: list[Path]) -> None:
        self._requested = [Path(path) for path in paths]
        wanted = set(self._requested)
        self._loaded = {path: lap for path, lap in self._loaded.items() if path in wanted}
        for path in self._requested:
            if path not in self._loaded:
                self._loader.request(path)
        self.changed.emit(self.laps())

    def _on_loaded(self, path: Path, lap: LapTelemetry) -> None:
        path = Path(path)
        if path not in self._requested:
            return
        self._loaded[path] = lap
        self.changed.emit(self.laps())


__all__ = ["LapSet"]
