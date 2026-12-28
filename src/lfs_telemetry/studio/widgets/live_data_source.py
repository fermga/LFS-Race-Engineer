"""Central poller for ``live.json``.

A single :class:`LiveDataSource` is shared by every overlay module *and*
by the race dashboard (:func:`shared_live_source`), so the JSON file is
read and parsed once per snapshot and broadcast via Qt signals. This
keeps the radar, delta bar, lap-info and gear/RPM modules fully
independent — each one can be toggled on/off and dragged to its own
screen position without affecting the others.

The file is only polled while somebody is looking: every view registers
as a *viewer* while it is on screen (:meth:`LiveDataSource.add_viewer`)
and the timer stops when the last one leaves.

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

What moves
----------
A view that moves says so (:meth:`LiveDataSource.set_mover`), and is then
called for every picture of the screen (:mod:`._beat`). Between two snapshots
it has what the capture tells of the observed car a hundred times a second
(:attr:`LiveDataSource.car`), and how old each thing is in the picture that is
being made. The file is looked at with the same beat, so that a new snapshot
does not ask for a picture of its own.
"""

from __future__ import annotations

import contextlib
import json
import math
import time
import weakref
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any

from PySide6.QtCore import QObject, QTimer, Signal

from ...telemetry.car_now import CarNow
from ...telemetry.clocks import ClockMap
from ...telemetry.finite import finite
from ...telemetry.line_share import LineShare
from ._beat import Beat

#: Milliseconds between two looks at the file. The capture writes about
#: every 100 ms; looking at the same rate makes the two clocks beat (a
#: snapshot is shown up to 100 ms late, and now and then one is skipped).
#: A look that finds the file unchanged is a single ``stat``.
POLL_INTERVAL_MS = 40
#: Seconds without a new snapshot after which the data are no longer live.
STALE_AFTER_S = 1.5
#: Seconds between two questions to the path provider (which file is live).
PATH_POLL_S = 0.5
#: Seconds without a word of the car itself after which only the snapshot counts.
CAR_SILENT_S = 0.25
#: The longest a car is taken on from its last reading, seconds: one that comes
#: a hundred times a second, and one that comes ten.
CAR_AHEAD_S = 0.06
SNAPSHOT_AHEAD_S = 0.25

# ---------------------------------------------------------------------------
# Reading the snapshot
# ---------------------------------------------------------------------------
#
# Facts about the published snapshot that more than one view needs. They
# live next to the reader so that the overlay and the dashboard cannot
# answer the same question in two ways.


def snapshot_car_count(snap: Mapping[str, Any]) -> int:
    """Cars in the session (``traffic.num_cars``); 0 while it is not known.

    ``traffic`` is published whenever the observed car is known, which
    is also the only time a position can be shown next to this count.
    """
    traffic = snap.get("traffic")
    if isinstance(traffic, Mapping):
        n = traffic.get("num_cars")
        if isinstance(n, int) and not isinstance(n, bool) and n > 0:
            return n
    return 0


def snapshot_track(snap: Mapping[str, Any]) -> str:
    """Code of the track in capitals; empty while there is none, or it is not one."""
    track = snap.get("track")
    code = track.strip().upper() if isinstance(track, str) else ""
    return code if code.isascii() and code.isalnum() else ""


def snapshot_observed_row(snap: Mapping[str, Any]) -> Mapping[str, Any] | None:
    """The row of the observed car in ``standings`` (the one marked ``view``)."""
    standings = snap.get("standings")
    if not isinstance(standings, list):
        return None
    for row in standings:
        if isinstance(row, Mapping) and row.get("view"):
            return row
    return None


def snapshot_fuel_margin(snap: Mapping[str, Any]) -> object:
    """Keep the finish estimate only while the scheduled distance applies."""
    margin = snap.get("fuel_margin_laps")
    if margin is None or snap.get("insim_connected") is False or snap.get("capture_ended"):
        return None
    own = snapshot_observed_row(snap)
    if not own or own.get("in_pit") or own.get("laps_down") or own.get("finished"):
        return None
    return margin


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
    lap = finite(row.get("lap")) if row is not None else None
    return None if lap is None else int(lap)


class LiveDataSource(QObject):
    """Polls ``live.json`` every :data:`POLL_INTERVAL_MS` and emits the parsed dict."""

    # ``Signal(object)``, not ``Signal(dict)``: Qt would turn a ``dict``
    # argument into a QVariantMap and back, a fresh deep copy of the whole
    # snapshot for every connected slot (2 ms per snapshot with sixteen
    # views and an eleven-car grid). As an object it is the same dict for
    # everybody: the views must not modify it.
    snapshot_changed = Signal(object)
    """Emitted with every new snapshot (a dict), and with ``{}`` when the data are lost."""

    available_changed = Signal(bool)
    """Emitted when the file appears or disappears."""

    stale_changed = Signal(bool)
    """``True`` when there is no live data (any more), ``False`` when it arrives."""

    def __init__(
        self,
        interval_ms: int = POLL_INTERVAL_MS,
        parent: QObject | None = None,
        *,
        stale_after_s: float = STALE_AFTER_S,
        clock: Callable[[], float] = time.perf_counter,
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
        # Who is on screen (by id): the file is polled while there is one.
        self._viewers: set[int] = set()
        # Viewers whose ``destroyed`` signal is already connected.
        self._hooked: set[int] = set()
        # Optional callable that names the live file (see set_path_provider).
        self._path_provider: Callable[[], Path | None] | None = None
        self._path_asked_at: float | None = None
        #: Times the file has been read and parsed (diagnostics, tests).
        self.reads = 0
        #: How much of the lap was driven on the theoretical line. One count
        #: for every view that shows it: they bring it each snapshot.
        self.line_share = LineShare()
        # Who moves, by id, and what is called for each picture.
        self._movers: dict[int, Callable[[], None]] = {}
        self._beat = Beat(self._on_beat, clock=clock, parent=self)
        # The car between two snapshots: where it is told, what was told last,
        # when that was so and when we heard of it.
        self._car_now: CarNow | None = None
        self._car: dict[str, Any] = {}
        self._car_at = self._car_heard_at = 0.0
        self._lfs_clock = ClockMap()
        # When the snapshot was made, how old the places of the cars were
        # already, and how fast the game goes.
        self._capture_clock = ClockMap()
        self._snap_at = self._cars_late_s = 0.0
        self._pace = 1.0
        self._timer = QTimer(self)
        self._timer.setInterval(int(interval_ms))
        self._timer.timeout.connect(self._on_timer)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    @property
    def is_running(self) -> bool:
        """Is the file being polled (is anybody looking)?"""
        return self._timer.isActive()

    @property
    def has_viewers(self) -> bool:
        return bool(self._viewers)

    def add_viewer(self, viewer: object) -> None:
        """*viewer* is on screen and shows live data.

        The file is polled from the first viewer to the last. Adding a
        viewer twice is the same as adding it once.
        """
        key = id(viewer)
        if key in self._viewers:
            return
        self._viewers.add(key)
        if isinstance(viewer, QObject) and viewer is not self and key not in self._hooked:
            # A viewer deleted without having been hidden must not keep
            # the reader running for ever.
            self._hooked.add(key)
            viewer.destroyed.connect(lambda *_args, k=key: self._viewer_destroyed(k))
        if len(self._viewers) == 1:
            self._resume()

    def remove_viewer(self, viewer: object) -> None:
        """*viewer* left the screen. With nobody looking the reader pauses."""
        self.set_mover(viewer, None)
        self._viewers.discard(id(viewer))
        if not self._viewers:
            self._pause()

    def set_mover(self, viewer: object, move: Callable[[], None] | None) -> None:
        """Call *move* for every picture of the screen, until it is ``None``.

        For a *viewer* that shows something in movement now. Without any the
        screen is not followed.
        """
        if move is None:
            self._movers.pop(id(viewer), None)
        else:
            self._movers[id(viewer)] = move
        self._run_beat()

    def _run_beat(self) -> None:
        on = bool(self._movers)
        if on == self._beat.is_running:
            return
        self._forget_car()
        self._beat.run(on)

    def _viewer_destroyed(self, key: int) -> None:
        self._hooked.discard(key)
        if self._movers.pop(key, None) is not None:
            with contextlib.suppress(RuntimeError):  # see below
                self._run_beat()
        if key not in self._viewers:
            return  # it had left the screen first, as it should
        self._viewers.discard(key)
        if not self._viewers:
            # Only stop: telling the views that the data are gone would
            # call into the object that is being destroyed. They are told
            # when the reader resumes. At application exit the timer may
            # already have been destroyed.
            with contextlib.suppress(RuntimeError):
                self._timer.stop()

    def set_path_provider(self, provider: Callable[[], Path | None] | None) -> None:
        """Let *provider* name the live file instead of :meth:`set_path`.

        It is asked when the reader resumes and every :data:`PATH_POLL_S`
        while it runs: the capture names a new file for each session.
        """
        self._path_provider = provider
        self._path_asked_at = None
        if self._timer.isActive():
            self._ask_path()

    def shutdown(self) -> None:
        """Forget every viewer and stop the timer. Idempotent."""
        self._viewers.clear()
        self._movers.clear()
        self._run_beat()
        self._pause()

    @property
    def snapshot(self) -> dict[str, Any]:
        """The live snapshot; empty while :attr:`is_stale`."""
        return self._last_snap

    @property
    def is_stale(self) -> bool:
        """``True`` while there is no live data to show."""
        return self._stale

    @property
    def moment(self) -> float:
        """The time the picture that is being made is of."""
        return self._beat.at if self._beat.is_running else self._clock()

    @property
    def car(self) -> Mapping[str, Any]:
        """The observed car since the last snapshot, under the same keys.

        Its speed, revs, gear, pedals, steering, place and acceleration. Empty
        when nothing newer than the snapshot is known.
        """
        return self._car

    @property
    def pose_age_s(self) -> float:
        """How long the observed car has gone on from its ``view_pose``, in this picture.

        In seconds of the race: none go by in a pause, and few in a slow replay.
        """
        if self._car.get("view_pose") is not None:
            # The beat can be a little ahead of what we hear of the car.
            return max(-0.02, min(CAR_AHEAD_S, self._pace * (self.moment - self._car_at)))
        return self._snapshot_age_s(0.0)

    @property
    def cars_age_s(self) -> float:
        """The same of the cars from their places in the snapshot, which InSim gives."""
        return self._snapshot_age_s(self._cars_late_s)

    def _snapshot_age_s(self, late_s: float) -> float:
        age = self._pace * (self.moment - self._snap_at + late_s)
        return max(0.0, min(SNAPSHOT_AHEAD_S, age))

    def note_work(self, seconds: float) -> None:
        """A view has taken this long to draw itself."""
        self._beat.note_work(seconds)

    def set_path(self, path: Path | None) -> None:
        new_path = Path(path) if path else None
        if new_path == self._path:
            return
        self._path = new_path
        self._last_stat = None
        self._baseline_taken = False
        self._forget_car()
        self._lose_data()
        self._update_available(False)

    def feed(self, snap: dict[str, Any]) -> None:
        """Publish *snap* as if it had just been read from the file.

        For tests and demonstrations: the views cannot tell it from a
        snapshot of a running capture.
        """
        self._accept(snap)

    def start(self) -> None:
        """Poll whether or not a view is on screen (the caller is the viewer)."""
        self.add_viewer(self)

    def stop(self) -> None:
        """Undo :meth:`start`; the reader pauses unless a view is on screen."""
        self.remove_viewer(self)

    def _resume(self) -> None:
        if self._timer.isActive():
            return
        # Whatever was on show, and whatever is on disk now, dates from
        # before anybody looked.
        self._lose_data()
        self._last_stat = None
        self._baseline_taken = False
        self._ask_path()
        self._timer.start()

    def _pause(self) -> None:
        self._timer.stop()
        self._last_stat = None
        self._baseline_taken = False
        self._lose_data()
        self._update_available(False)

    def _ask_path(self) -> None:
        if self._path_provider is None:
            return
        self._path_asked_at = self._clock()
        try:
            path = self._path_provider()
        except Exception:
            return
        self.set_path(path)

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
        self._fresh_at = now = self._clock()
        made = finite(snap.get("ts"))
        self._snap_at = now if made is None else self._capture_clock.ours(made, now)
        self._cars_late_s = max(0.0, finite(snap.get("cars_age_s")) or 0.0)
        pace = finite(snap.get("game_pace"))
        pace = 1.0 if pace is None else max(0.0, pace)
        if pace != self._pace:
            # LFS's clock goes as fast as the game: from here on it is another one.
            self._pace = pace
            self._lfs_clock = ClockMap()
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
        self._car = {}
        self.stale_changed.emit(True)
        self.snapshot_changed.emit(self._last_snap)

    def _check_stale(self) -> None:
        if (
            not self._stale
            and self._fresh_at is not None
            and self._clock() - self._fresh_at >= self._stale_after_s
        ):
            self._lose_data()

    def _forget_car(self) -> None:
        self._car = {}
        self._car_heard_at = -math.inf
        if self._car_now is not None:
            self._car_now.close()
            self._car_now = None

    def _read_car(self) -> None:
        """What the capture has told of the observed car since the last picture."""
        now = self._clock()
        if self._car_now is None:
            if self._path is None or now - self._car_heard_at < PATH_POLL_S:
                return
            self._car_heard_at = now
            with contextlib.suppress(OSError, ValueError):  # the snapshots remain
                self._car_now = CarNow(self._path)
            return
        told = self._car_now.read()
        if told is not None:
            time_ms, self._car = told
            self._car_heard_at = now
            self._car_at = self._lfs_clock.ours(time_ms / 1000.0 / (self._pace or 1.0), now)
        elif now - self._car_heard_at > CAR_SILENT_S:
            self._car = {}

    def _on_beat(self) -> None:
        """The next picture of the screen: what is new first, and then who moves."""
        self._read_car()
        self._tick()
        for move in tuple(self._movers.values()):
            move()

    def _on_timer(self) -> None:
        if not self._beat.is_running:
            self._tick()

    def _tick(self) -> None:
        if self._path_provider is not None and (
            self._path_asked_at is None or self._clock() - self._path_asked_at >= PATH_POLL_S
        ):
            self._ask_path()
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
        self.reads += 1
        self._last_stat = stat_key
        try:
            snap = json.loads(raw.decode("utf-8"))
        except ValueError:
            snap = None
        if not isinstance(snap, dict):
            self._check_stale()
            return
        self._accept(snap)


# ---------------------------------------------------------------------------
# One reader per capture
# ---------------------------------------------------------------------------

# runner -> its reader. Weak keys: a reader does not keep its runner alive
# (and the provider below only holds a weak reference to it).
_SHARED: weakref.WeakKeyDictionary[Any, LiveDataSource] = weakref.WeakKeyDictionary()


def shared_live_source(runner: Any) -> LiveDataSource:
    """The one :class:`LiveDataSource` that follows *runner*'s live file.

    The Live tab and the race dashboard are built on the same
    ``CaptureRunner``; asking here gives both the same reader, so the
    file is read once however many views show it. The reader asks the
    runner which file is live (``status()["live_file"]``).
    """
    source = _SHARED.get(runner)
    if source is None:
        source = LiveDataSource()
        runner_ref = weakref.ref(runner)

        def live_file() -> Path | None:
            current = runner_ref()
            if current is None:
                return None
            name = current.status().get("live_file") or ""
            return Path(name) if name else None

        source.set_path_provider(live_file)
        _SHARED[runner] = source
    return source


__all__ = [
    "CAR_AHEAD_S",
    "CAR_SILENT_S",
    "PATH_POLL_S",
    "POLL_INTERVAL_MS",
    "SNAPSHOT_AHEAD_S",
    "STALE_AFTER_S",
    "LiveDataSource",
    "shared_live_source",
    "snapshot_car_count",
    "snapshot_fuel_margin",
    "snapshot_observed_lap",
    "snapshot_observed_row",
    "snapshot_track",
]
