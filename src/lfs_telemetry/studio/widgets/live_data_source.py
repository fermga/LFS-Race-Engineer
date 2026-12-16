"""Central poller for ``live.json``.

A single :class:`LiveDataSource` is shared by every overlay module so we
read the JSON file once per tick and broadcast the snapshot via Qt
signals. This keeps the radar, delta bar, lap-info and gear/RPM modules
fully independent — each one can be toggled on/off and dragged to its
own screen position without affecting the others.

Live or not
-----------
The capture rewrites the file about ten times a second. The reader only
calls *live* what it has seen arrive:

* a file that is already there when the reader starts looking (the last
  frame of an earlier session, for instance) is not shown; it is shown
  once it changes;
* when the file stops changing for :data:`STALE_AFTER_S` (capture
  stopped, paused or dead), or disappears, the data are dropped: the
  views get an empty snapshot and :attr:`LiveDataSource.stale_changed`.

"Changing" is judged from the file itself (identity, size, modification
time) against the reader's own clock. The ``ts`` field of the snapshot
is the producer's ``time.monotonic()``: it cannot be compared with a
clock of this process.
"""

from __future__ import annotations

import json
import time
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any

from PySide6.QtCore import QObject, QTimer, Signal

#: Seconds without a new snapshot after which the data are no longer live.
STALE_AFTER_S = 1.5

# ---------------------------------------------------------------------------
# Reading the snapshot
# ---------------------------------------------------------------------------
#
# Facts about the published snapshot that more than one view needs. They
# live next to the reader so that the overlay and the dashboard cannot
# answer the same question in two ways.


def snapshot_car_count(snap: Mapping[str, Any]) -> int:
    """Cars in the session: ``traffic.num_cars``, else the length of ``cars``."""
    traffic = snap.get("traffic")
    if isinstance(traffic, Mapping):
        n = traffic.get("num_cars")
        if isinstance(n, int) and not isinstance(n, bool) and n > 0:
            return n
    cars = snap.get("cars")
    return len(cars) if isinstance(cars, list) else 0


def snapshot_observed_row(snap: Mapping[str, Any]) -> Mapping[str, Any] | None:
    """The row of the observed car in ``standings`` (the one marked ``view``)."""
    standings = snap.get("standings")
    if not isinstance(standings, list):
        return None
    for row in standings:
        if isinstance(row, Mapping) and row.get("view"):
            return row
    return None


def snapshot_observed_lap(snap: Mapping[str, Any]) -> int | None:
    """The lap the observed car is on, taken from its own row.

    ``standings[].lap`` is ``CompCar.Lap`` (the lap in progress) for every
    car, the observed one included, so a header that shows this number
    always agrees with the row below it. The top-level ``view_lap`` is a
    different quantity (laps *completed* since InSim connected: one less
    during a race, and unrelated to the race lap when the capture starts
    mid-race), which is why no view reads it.
    """
    row = snapshot_observed_row(snap)
    if row is None:
        return None
    lap = row.get("lap")
    if isinstance(lap, bool) or not isinstance(lap, int | float):
        return None
    return int(lap)


class LiveDataSource(QObject):
    """Polls ``live.json`` at a fixed interval and emits the parsed dict."""

    snapshot_changed = Signal(dict)
    """Emitted with every new snapshot, and with ``{}`` when the data are lost."""

    available_changed = Signal(bool)
    """Emitted when the file appears or disappears."""

    stale_changed = Signal(bool)
    """``True`` when there is no live data (any more), ``False`` when it arrives."""

    def __init__(
        self,
        interval_ms: int = 100,
        parent: QObject | None = None,
        *,
        stale_after_s: float = STALE_AFTER_S,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        super().__init__(parent)
        self._path: Path | None = None
        self._available = False
        self._last_snap: dict[str, Any] = {}
        self._stale_after_s = float(stale_after_s)
        self._clock = clock
        # No live data until a snapshot has been seen to arrive.
        self._stale = True
        self._fresh_at: float | None = None
        # Identity of the file as last seen: (mtime_ns, size, inode). The
        # writer replaces the file, so the inode changes with every
        # snapshot even on a file system with a coarse clock. ``None``
        # means "no file".
        self._last_stat: tuple[int, int, int] | None = None
        # Has the file been looked at since we started looking? Until
        # then nothing is known about how old its content is.
        self._baseline_taken = False
        self._timer = QTimer(self)
        self._timer.setInterval(int(interval_ms))
        self._timer.timeout.connect(self._tick)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    @property
    def snapshot(self) -> dict[str, Any]:
        """The live snapshot; empty while :attr:`is_stale`."""
        return self._last_snap

    @property
    def is_stale(self) -> bool:
        """``True`` while there is no live data to show."""
        return self._stale

    def set_path(self, path: Path | None) -> None:
        new_path = Path(path) if path else None
        if new_path == self._path:
            return
        self._path = new_path
        self._last_stat = None
        self._baseline_taken = False
        self._lose_data()
        self._update_available(False)

    def feed(self, snap: dict[str, Any]) -> None:
        """Publish *snap* as if it had just been read from the file.

        For tests and demonstrations: the views cannot tell it from a
        snapshot of a running capture.
        """
        self._accept(snap)

    def start(self) -> None:
        if not self._timer.isActive():
            # Whatever is on disk now was written while nobody looked.
            self._last_stat = None
            self._baseline_taken = False
            self._timer.start()

    def stop(self) -> None:
        if self._timer.isActive():
            self._timer.stop()
        self._last_stat = None
        self._baseline_taken = False
        self._lose_data()
        self._update_available(False)

    # ------------------------------------------------------------------
    # Internal
    # ------------------------------------------------------------------

    def _update_available(self, value: bool) -> None:
        if value != self._available:
            self._available = value
            self.available_changed.emit(value)

    def _accept(self, snap: dict[str, Any]) -> None:
        """A snapshot has just arrived: it is live."""
        self._last_snap = snap
        self._fresh_at = self._clock()
        if self._stale:
            self._stale = False
            self.stale_changed.emit(False)
        self.snapshot_changed.emit(snap)

    def _lose_data(self) -> None:
        """Nothing live to show any more: empty the views, once."""
        self._fresh_at = None
        if self._stale:
            return
        self._stale = True
        self._last_snap = {}
        self.stale_changed.emit(True)
        self.snapshot_changed.emit(self._last_snap)

    def _check_stale(self) -> None:
        if (
            not self._stale
            and self._fresh_at is not None
            and self._clock() - self._fresh_at >= self._stale_after_s
        ):
            self._lose_data()

    def _tick(self) -> None:
        path = self._path
        if path is None:
            # No capture has named a file yet (leaving a file drops the
            # data at once, in ``set_path``).
            self._update_available(False)
            self._check_stale()
            return
        try:
            st = path.stat()
        except FileNotFoundError:
            # No file. What a capture writes from now on is new by
            # construction, and nothing older can be on show.
            self._last_stat = None
            self._baseline_taken = True
            self._update_available(False)
            self._lose_data()
            return
        except OSError:
            # The writer is replacing the file, or an antivirus holds it:
            # not a reason to blank the views. If it lasts, they go stale.
            self._check_stale()
            return
        self._update_available(True)
        stat_key = (st.st_mtime_ns, st.st_size, st.st_ino)
        if not self._baseline_taken:
            # The file was already there when we started looking: it may
            # be the last frame of a session that ended long ago. Note
            # what it looks like and show it only if it changes.
            self._baseline_taken = True
            self._last_stat = stat_key
            return
        if stat_key == self._last_stat:
            # File untouched since the last read; nothing to parse.
            self._check_stale()
            return
        try:
            # Read in one call and decode afterwards: the handle is held
            # as briefly as possible, since an open reader makes the
            # writer's replace fail on Windows.
            with open(path, "rb") as fh:
                raw = fh.read()
        except OSError:
            self._check_stale()
            return
        self._last_stat = stat_key
        try:
            snap = json.loads(raw.decode("utf-8"))
        except ValueError:
            snap = None
        if not isinstance(snap, dict):
            self._check_stale()
            return
        self._accept(snap)


__all__ = [
    "STALE_AFTER_S",
    "LiveDataSource",
    "snapshot_car_count",
    "snapshot_observed_lap",
    "snapshot_observed_row",
]
