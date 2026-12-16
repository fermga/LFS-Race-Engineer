"""Workspace state for the Studio: the captures of a folder and loaded laps.

Wraps :func:`discover_captures` with a small in-memory cache of loaded
laps, so selecting the same capture again does not reload it. The cache
is bounded (least recently used laps are dropped) and keyed by the
file's identity, so a capture rewritten on disk is loaded afresh.
Methods are safe to call from the lap-loader worker threads.
"""

from __future__ import annotations

import threading
from collections import OrderedDict
from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path

from ..telemetry import (
    CaptureInfo,
    LapTelemetry,
    StintTelemetry,
    discover_captures,
)
from ..telemetry.catalog import CatalogScan, scan_captures


@dataclass
class WorkspaceState:
    """In-memory view of a captures folder + lap cache."""

    workspace: Path
    pattern: str = "*.csv"
    recursive: bool = True
    _captures: list[CaptureInfo] = field(default_factory=list)
    #: Loaded laps kept in memory. Each one holds its raw and enriched frames
    #: (about 25 MB for a two-minute lap), so the cache is small and LRU.
    max_cached_laps: int = 12
    _lap_cache: OrderedDict[tuple[Path, int, int], LapTelemetry] = field(
        default_factory=OrderedDict
    )
    _lock: threading.Lock = field(default_factory=threading.Lock, repr=False)
    #: One gate per file being loaded right now (see :meth:`load_lap`).
    _loading: dict[tuple[Path, int, int], threading.Lock] = field(default_factory=dict, repr=False)

    # ------------------------------------------------------------------
    # Catalog
    # ------------------------------------------------------------------

    def scan(self) -> CatalogScan:
        """List the workspace without reading any capture: safe on a GUI thread.

        Returns what the catalog knows now (placeholders for captures it
        has not read yet) and the files that still have to be read with
        :func:`lfs_telemetry.telemetry.catalog.index_captures`, which
        belongs in a worker thread.
        """
        scan = scan_captures(self.workspace, self.pattern, recursive=self.recursive)
        with self._lock:
            self._captures = list(scan.captures)
        return scan

    def refresh(self) -> list[CaptureInfo]:
        """Re-scan the workspace and return the catalog.

        Reads every capture the catalog does not know yet, which can take
        a while on a folder of old captures: interactive code uses
        :meth:`scan` instead.
        """
        with self._lock:
            self._captures = discover_captures(
                self.workspace, self.pattern, recursive=self.recursive
            )
            return list(self._captures)

    @property
    def captures(self) -> list[CaptureInfo]:
        if not self._captures:
            return self.refresh()
        return list(self._captures)

    def find(self, path: str | Path) -> CaptureInfo | None:
        target = Path(path).resolve()
        for info in self.captures:
            if Path(info.path).resolve() == target:
                return info
        return None

    # ------------------------------------------------------------------
    # Lap loading (cached)
    # ------------------------------------------------------------------

    def load_lap(self, path: str | Path) -> LapTelemetry:
        """Return :class:`LapTelemetry` for ``path``, caching the result.

        Two threads that ask for the same file at the same time get the
        same object: the second one waits for the first instead of parsing
        the file again.
        """
        resolved = Path(path).resolve()
        try:
            st = resolved.stat()
            key = (resolved, st.st_mtime_ns, st.st_size)
        except OSError:
            key = (resolved, 0, 0)
        with self._lock:
            cached = self._lap_cache.get(key)
            if cached is not None:
                self._lap_cache.move_to_end(key)
                return cached
            gate = self._loading.setdefault(key, threading.Lock())
        with gate:
            try:
                with self._lock:
                    cached = self._lap_cache.get(key)
                    if cached is not None:  # loaded while this thread waited at the gate
                        self._lap_cache.move_to_end(key)
                        return cached
                lap = LapTelemetry.from_csv(resolved)
                with self._lock:
                    self._lap_cache[key] = lap
                    self._lap_cache.move_to_end(key)
                    # An older version of the same file is never wanted again.
                    for stale in [k for k in self._lap_cache if k[0] == resolved and k != key]:
                        del self._lap_cache[stale]
                    while len(self._lap_cache) > max(1, self.max_cached_laps):
                        self._lap_cache.popitem(last=False)
            finally:
                with self._lock:
                    self._loading.pop(key, None)
        return lap

    def load_laps(self, paths: Iterable[str | Path]) -> list[LapTelemetry]:
        return [self.load_lap(p) for p in paths]

    def stint(self, paths: Iterable[str | Path]) -> StintTelemetry:
        return StintTelemetry.from_laps(self.load_laps(paths))

    def clear_cache(self) -> None:
        """Drop the catalog and the laps held in memory.

        Called when the user switches workspace folder so that the
        next access re-scans from disk. The on-disk lap cache is a
        separate thing: see :func:`lfs_telemetry.telemetry.lap_cache.clear`.
        """
        with self._lock:
            self._lap_cache.clear()
            self._captures = []

    # ------------------------------------------------------------------
    # Catalog rendering helpers (used by callbacks)
    # ------------------------------------------------------------------

    def catalog_rows(self) -> list[dict]:
        """Rows for the captures DataTable."""
        rows: list[dict] = []
        for info in self.captures:
            rows.append(
                {
                    "path": str(info.path),
                    "file": Path(info.path).name,
                    "car": info.car or "",
                    "track": info.track or "",
                    "samples": info.samples,
                    "lap_time_s": (
                        round(info.lap_time_s, 3) if info.lap_time_s is not None else None
                    ),
                    "distance_m": (
                        round(info.distance_m, 1) if info.distance_m is not None else None
                    ),
                    "size_kb": round(info.file_size_bytes / 1024.0, 1),
                }
            )
        return rows
