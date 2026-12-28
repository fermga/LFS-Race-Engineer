"""Cutting a capture into laps: one rule, used live and offline.

A capture is a stream of samples. :class:`LapTracker` reads it one sample
at a time and says where each lap begins and ends. The live capture feeds
it as the samples arrive; ``reslice`` feeds it the rows of a session file.
Both therefore cut at the same samples and give the laps the same numbers.

Where a lap ends
----------------
A *boundary* is one of:

1. **A finish crossing on the track ruler.** The sample at which
   ``indexed_distance_m`` wraps, found by
   :func:`lfs_telemetry.telemetry.lap_position.finish_crossings`: that
   sample is the first of the next lap. The one before it is at most
   :data:`LINE_STEP_MS` older: after a longer silence the car can be
   anywhere (LFS says nothing in the garage, and puts it back in its box),
   and the ruler that dropped says nothing about the line.
   ``current_lap_dist_m`` is never used (LFS does not move it during the
   whole first lap of a race).
2. **An IS_LAP that no crossing accounts for.** LFS counts the laps and
   times them (InSim ``IS_LAP``). The packet of a lap arrives a moment
   before or after the sample of its crossing; within
   :data:`LAP_PACKET_BEFORE_MS` / :data:`LAP_PACKET_AFTER_MS` the two are
   one event, and the packet gives the lap its official time. An IS_LAP
   with no crossing near it ends the lap by itself. In a capture without
   the ruler that is at the sample where it was seen. With one (a timing
   line that is not where the ruler wraps) it is when that wait ends, so
   the lap also has the first :data:`LAP_PACKET_BEFORE_MS` of the next.
3. **A new stint.** The session changed (``session_generation`` of the
   InSim context: a race restart or a reconnection), the viewed car
   changed or left, the track changed, or the lap count went back. The
   lap in progress ends incomplete. The next one starts as it would in
   a fresh capture.

Without InSim, the ruler detects finish crossings. A change of car
reported by OutGauge still starts a new stint.

How laps are numbered
---------------------
The pieces between boundaries are numbered in the order they are driven,
from 0, and the number is never reused within a capture:

* ``lap00`` is what was driven before the first boundary: the run from the
  pits, or from the grid to the line. It is never a complete lap.
* ``lap01`` starts at the first boundary, ``lap02`` at the next, and so on.
* After a new stint (rule 3) the count simply goes on: the next piece is
  again a run to the line, with the next number.

A piece is ``complete`` when it begins and ends at a finish boundary (1 or
2), the ruler does not jump inside it (:data:`RULER_GAP_M`: a teleport to
the pits, or samples missing) and it covers the ruler
(:data:`RULER_COVERAGE`). The piece before the first crossing, the one cut
short by the end of the capture and the one abandoned at a new stint are
not complete. In a race started from the grid the first complete lap runs
from the line to the line, while the time LFS reports for it counts from
the green light: its ``lap_time_ms`` is longer than the time its rows span.

Which pieces get a file is a separate choice (:func:`lap_gets_file`): the
complete laps always; the others only on request, and only if they last at
least :data:`MIN_FRAGMENT_MS`. Leaving a piece out never changes the
number of the others.
"""

from __future__ import annotations

import csv
import math
import struct
from collections.abc import Iterable, Iterator, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING

from .constants import timed_ms
from .csv_meta import KIND_LAP, SCHEMA_PREFIX, read_preamble
from .lap_position import finish_crossings
from .replay import write_csv_replay

if TYPE_CHECKING:
    from .live import ContextSnapshot, TelemetrySample

#: An IS_LAP seen up to this long (LFS time) after the sample of a finish
#: crossing is the packet of that crossing. Measured on a real capture:
#: about 0.2 s. The margin is wide on purpose: a packet that came later than
#: this would be taken for a lap of its own and cut the lap in progress,
#: while waiting costs nothing when the packet does come. A crossing that
#: gets no packet (the first one after a start) is final after this long.
LAP_PACKET_AFTER_MS = 10_000
#: An IS_LAP seen up to this long before the sample of a finish crossing is
#: the packet of that crossing (the samples can lag behind InSim).
LAP_PACKET_BEFORE_MS = 2000
#: The samples on both sides of a crossing are at most this far apart (LFS
#: time). They are 10 ms apart in real captures, and lost datagrams can make
#: it some tenths; the shortest visit to the garage takes seconds.
LINE_STEP_MS = 1000
#: A step of the ruler of more than this between two samples, other than
#: the wrap at the line, is a hole in the lap: it cannot be complete.
RULER_GAP_M = 100.0
#: Share of the ruler a complete lap covers at least.
RULER_COVERAGE = 0.95
#: A piece that is not a complete lap gets a file only if it lasts this long.
MIN_FRAGMENT_MS = 1000
#: While less ruler than this has been seen, a wrap is a drop of half of this.
_MIN_TRACK_M = 2.0 * RULER_GAP_M

# The columns of a session file the tracker reads.
_COL_TIME = "time_ms"
_COL_RULER = "indexed_distance_m"
_COL_SESSION = "ctx_session_generation"
_COL_PLID = "ctx_view_plid"
_COL_LAP_COUNT = "ctx_view_lap_count"
_COL_LAST_LAP = "ctx_view_last_lap_ms"
_FLOAT32 = struct.Struct("<f")

# How a lap began or ended.
START = "start"  # the capture started
FINISH = "finish"  # a finish crossing on the ruler
LAP_PACKET = "lap_packet"  # an IS_LAP without a crossing
NEW_STINT = "new_stint"  # new session, another car viewed, lap count back
END = "end"  # the capture stopped
_AT_THE_LINE = (FINISH, LAP_PACKET)

# Why a new stint began (``LapEvent.reason``).
SESSION_CHANGED = "session"
VIEW_CHANGED = "view"
LAP_COUNT_BACK = "lap_count"


@dataclass(frozen=True, slots=True)
class LapObservation:
    """What the tracker needs to know about one sample.

    Every value is also a column of the session file, which is what makes
    ``reslice`` cut where the live capture did.
    """

    time_ms: int
    #: ``indexed_distance_m``; ``None`` when the capture has no ruler.
    ruler_m: float | None = None
    #: ``session_generation`` of the InSim context; ``None`` without InSim.
    session: int | None = None
    #: The viewed car (``ctx_view_plid``), its lap count and last lap time.
    plid: int | None = None
    lap_count: int = 0
    last_lap_ms: int | None = None
    car: str | None = None
    track: str | None = None

    @classmethod
    def from_sample(
        cls, sample: TelemetrySample, context: ContextSnapshot | None = None
    ) -> LapObservation:
        """Observe ``sample``; ``context`` defaults to the one recorded with it."""
        if context is None:
            context = sample.recorded_context
        ruler = sample.outsim2.indexed_distance_m if sample.outsim2 is not None else None
        if ruler is not None and not math.isfinite(ruler):
            ruler = None
        car = sample.outgauge.car if sample.outgauge else None
        if context is None:
            return cls(time_ms=sample.time_ms, ruler_m=ruler, car=car or None)
        return cls(
            time_ms=sample.time_ms,
            ruler_m=ruler,
            session=context.session_generation,
            plid=context.view_plid,
            lap_count=context.view_lap_count,
            last_lap_ms=context.view_last_lap_ms,
            car=car or None,
            track=context.track or None,
        )


def _cell(cells: Sequence[str], index: int | None) -> str:
    return cells[index] if index is not None and index < len(cells) else ""


class RowObserver:
    """Makes the :class:`LapObservation` of each row of a session file.

    ``columns`` is the header of the file. The observation of a row is the
    one the live capture made of the sample the row was written from, so
    the tracker cuts the file where it cut the capture.
    """

    def __init__(self, columns: Sequence[str]) -> None:
        index = {name: position for position, name in enumerate(columns)}
        if _COL_TIME not in index:
            raise ValueError("not a telemetry CSV: no time_ms column")
        self._time = index[_COL_TIME]
        self._ruler = index.get(_COL_RULER)
        self._session = index.get(_COL_SESSION)
        self._plid = index.get(_COL_PLID)
        self._lap_count = index.get(_COL_LAP_COUNT)
        self._last_lap = index.get(_COL_LAST_LAP)
        self._car = index.get("car")
        self._track = index.get("ctx_track")

    def observe(self, cells: Sequence[str]) -> LapObservation:
        """Observe a row given as its cells; ``ValueError`` if it cannot be read."""
        ruler: float | None = None
        text = _cell(cells, self._ruler)
        if text:
            # The ruler is a 32-bit float on the wire, and the capture saw
            # exactly that value whatever the number of digits in the file.
            ruler = _FLOAT32.unpack(_FLOAT32.pack(float(text)))[0]
            if not math.isfinite(ruler):
                ruler = None
        lap_count = _cell(cells, self._lap_count)
        car = _cell(cells, self._car) or None
        track = _cell(cells, self._track) or None
        if not lap_count:
            # No race context in this row: a capture without InSim.
            return LapObservation(
                time_ms=int(float(cells[self._time])), ruler_m=ruler, car=car, track=track
            )
        session = _cell(cells, self._session)
        plid = _cell(cells, self._plid)
        last_lap = _cell(cells, self._last_lap)
        return LapObservation(
            time_ms=int(float(cells[self._time])),
            ruler_m=ruler,
            # Files written before the column existed: one session.
            session=int(float(session)) if session else 0,
            plid=int(float(plid)) if plid else None,
            lap_count=int(float(lap_count)),
            last_lap_ms=int(float(last_lap)) if last_lap else None,
            car=car,
            track=track,
        )


@dataclass(slots=True)
class LapRecord:
    """One piece of a capture between two boundaries.

    ``start_row`` and ``end_row`` count the samples fed to the tracker:
    the lap is ``[start_row, end_row)``. ``end_row`` is ``None`` while the
    lap is in progress. ``sealed`` is set once nothing about the lap can
    change any more: it has ended and its IS_LAP has arrived, or can no
    longer arrive.
    """

    index: int
    start_row: int
    begins: str
    end_row: int | None = None
    ends: str | None = None
    #: The time LFS gave for the lap (IS_LAP), when it gave one.
    lap_time_ms: int | None = None
    complete: bool = False
    sealed: bool = False
    rows: int = 0
    first_time_ms: int | None = None
    last_time_ms: int | None = None
    #: Time of the sample that ended the lap (the first of the next one).
    end_time_ms: int | None = None
    ruler_min_m: float | None = None
    ruler_max_m: float | None = None
    has_gap: bool = False

    @property
    def started_at_line(self) -> bool:
        return self.begins in _AT_THE_LINE

    @property
    def ended_at_line(self) -> bool:
        return self.ends in _AT_THE_LINE

    @property
    def span_ms(self) -> int:
        """Time covered by the rows of the lap."""
        if self.first_time_ms is None or self.last_time_ms is None:
            return 0
        return self.last_time_ms - self.first_time_ms

    @property
    def duration_s(self) -> float:
        """From its first sample to the boundary that ended it."""
        if self.first_time_ms is None:
            return 0.0
        end = self.end_time_ms if self.ended_at_line else self.last_time_ms
        if end is None or end < self.first_time_ms:
            end = self.last_time_ms if self.last_time_ms is not None else self.first_time_ms
        return (end - self.first_time_ms) / 1000.0

    @property
    def ruler_span_m(self) -> float:
        """Metres of ruler between the lowest and the highest position."""
        if self.ruler_min_m is None or self.ruler_max_m is None:
            return 0.0
        return self.ruler_max_m - self.ruler_min_m

    def _take(self, obs: LapObservation) -> None:
        self.rows += 1
        if self.first_time_ms is None:
            self.first_time_ms = obs.time_ms
        self.last_time_ms = obs.time_ms
        ruler = obs.ruler_m
        if ruler is not None:
            if self.ruler_min_m is None or ruler < self.ruler_min_m:
                self.ruler_min_m = ruler
            if self.ruler_max_m is None or ruler > self.ruler_max_m:
                self.ruler_max_m = ruler


@dataclass(frozen=True, slots=True)
class LapEvent:
    """Something the tracker noticed while reading a sample.

    ``kind`` is one of:

    * ``"closed"``: ``lap`` ended at this sample;
    * ``"sealed"``: ``lap`` is final (see :class:`LapRecord`);
    * ``"lap_packet"``: an IS_LAP of the viewed car was seen, with the time
      ``lap_time_ms``;
    * ``"new_stint"``: a new stint began, for ``reason`` (``"session"``,
      ``"view"`` or ``"lap_count"``); ``before`` and ``after`` are the
      PLIDs for a change of view and the lap counts otherwise.
    """

    kind: str
    lap: LapRecord | None = None
    lap_time_ms: int | None = None
    reason: str = ""
    before: int | None = None
    after: int | None = None


def lap_gets_file(lap: LapRecord, *, include_incomplete: bool) -> bool:
    """Whether ``lap`` is written as a per-lap file (see the module docstring)."""
    if lap.rows == 0:
        return False
    if lap.complete:
        return True
    return include_incomplete and lap.span_ms >= MIN_FRAGMENT_MS


@dataclass(slots=True)
class LapTracker:
    """Reads a capture sample by sample and cuts it into laps.

    ``first_lap_index`` and ``starts_at_line`` describe a stream that does
    not begin where the capture began but at a boundary (a capture that
    discards its first laps): its first sample then starts lap
    ``first_lap_index`` at the line.
    """

    first_lap_index: int = 0
    starts_at_line: bool = False
    #: Every lap so far, in order; the last one is in progress.
    laps: list[LapRecord] = field(default_factory=list)
    #: Finish boundaries seen (crossings and unmatched IS_LAP).
    boundaries: int = 0
    _events: list[LapEvent] = field(default_factory=list)
    _rows: int = 0
    _session: int | None = None
    _plid: int | None = None
    _lap_count: int = 0
    _prev_ruler: float | None = None
    _prev_ruler_ms: int = 0
    _max_ruler: float = 0.0
    _car: str | None = None
    _track: str | None = None
    # The lap that ended at a crossing and still waits for its IS_LAP.
    _awaiting: LapRecord | None = None
    _awaiting_since_ms: int = 0
    # An IS_LAP seen with no crossing yet: (when, lap time).
    _pending: tuple[int, int | None] | None = None
    # Time of the first sample of a stream that starts at the line: the
    # IS_LAP of that crossing may still come, and belongs to no lap of ours.
    _line_start_ms: int | None = None
    _finished: bool = False

    # -- reading ------------------------------------------------------------

    @property
    def current(self) -> LapRecord | None:
        """The lap in progress (``None`` before the first sample)."""
        return self.laps[-1] if self.laps and not self._finished else None

    def feed(self, obs: LapObservation) -> LapRecord:
        """Read one sample; return the lap it belongs to."""
        row = self._rows
        self._rows += 1
        if not self.laps:
            begins = FINISH if self.starts_at_line else START
            self.laps.append(LapRecord(self.first_lap_index, row, begins))
            self._session, self._plid, self._lap_count = obs.session, obs.plid, obs.lap_count
            if self.starts_at_line:
                self._line_start_ms = obs.time_ms
            cut = True
        else:
            cut = self._new_stint(obs, row)
        # A late identification fills a gap without splitting the lap.
        self._car = obs.car or self._car
        self._track = obs.track or self._track
        lap_packet = self._lap_packet(obs)
        gap = False
        if obs.ruler_m is not None:
            crossed, gap = self._ruler_step(obs.ruler_m, obs.time_ms)
            if crossed:
                self._finish_crossing(obs, row)
                cut = True
        if lap_packet is not None:
            cut = self._on_lap_packet(obs, row, lap_packet.lap_time_ms) or cut
        cut = self._expire(obs, row, cut) or cut
        lap = self.laps[-1]
        if gap and not cut:
            lap.has_gap = True
        lap._take(obs)
        return lap

    def finish(self) -> None:
        """The stream is over: end the lap in progress and seal everything."""
        if self._finished or not self.laps:
            self._finished = True
            return
        self._seal_awaiting()
        lap = self.laps[-1]
        if self._pending is not None:
            # Stopped between the IS_LAP and the sample of its crossing.
            lap.lap_time_ms = self._pending[1]
            self._pending = None
            self._close(lap, self._rows, LAP_PACKET, lap.last_time_ms)
        else:
            self._close(lap, self._rows, END, lap.last_time_ms)
        self._seal(lap)
        self._finished = True

    def drain(self) -> list[LapEvent]:
        """The events since the last call, in the order they happened."""
        events, self._events = self._events, []
        return events

    # -- boundaries -----------------------------------------------------------

    def _new_stint(self, obs: LapObservation, row: int) -> bool:
        """Start a new stint if the session, the view or the lap count say so."""
        reason, before, after = self._stint_change(obs)
        if obs.session is not None:
            self._session = obs.session
        if reason is None:
            if obs.plid is not None and self._plid is None:
                # The viewed car is known now: its laps are counted from here.
                self._plid, self._lap_count = obs.plid, obs.lap_count
            return False
        self._seal_awaiting()
        self._pending = None
        lap = self.laps[-1]
        self._close(lap, row, NEW_STINT, obs.time_ms)
        self._seal(lap)
        self._events.append(LapEvent("new_stint", reason=reason, before=before, after=after))
        self.laps.append(LapRecord(lap.index + 1, row, NEW_STINT))
        self._plid, self._lap_count = obs.plid, obs.lap_count
        self._car = None
        if reason == SESSION_CHANGED:
            # Only the previous circuit knew its length. Carrying it forward
            # can hide crossings or invalidate every lap on a shorter layout.
            self._track = None
            self._max_ruler = 0.0
        # The car is somewhere else now: the step from the last position
        # is neither a crossing nor a gap.
        self._prev_ruler = None
        return True

    def _stint_change(self, obs: LapObservation) -> tuple[str | None, int | None, int | None]:
        # IS_STA can identify a new circuit before a race restart, and
        # LFS can reuse a driver slot for another car.
        if self._track and obs.track and self._track != obs.track:
            return SESSION_CHANGED, self._lap_count, obs.lap_count
        if obs.session is not None and self._session is not None and obs.session != self._session:
            return SESSION_CHANGED, self._lap_count, obs.lap_count
        if self._car and obs.car and self._car != obs.car:
            return VIEW_CHANGED, self._plid, obs.plid
        if obs.session is None:
            return None, None, None  # no InSim: nothing to go by
        if self._plid is not None and obs.plid != self._plid:
            return VIEW_CHANGED, self._plid, obs.plid
        if obs.plid is not None and obs.lap_count < self._lap_count:
            return LAP_COUNT_BACK, self._lap_count, obs.lap_count
        return None, None, None

    def _lap_packet(self, obs: LapObservation) -> LapEvent | None:
        """A new IS_LAP still marks a crossing when LFS did not time the lap."""
        if obs.plid is None or obs.plid != self._plid or obs.lap_count <= self._lap_count:
            return None
        self._lap_count = obs.lap_count
        packet = LapEvent("lap_packet", lap_time_ms=timed_ms(obs.last_lap_ms))
        self._events.append(packet)
        return packet

    def _ruler_step(self, ruler: float, time_ms: int) -> tuple[bool, bool]:
        """Take the next ruler value; return ``(crossed the line, gap)``."""
        prev = self._prev_ruler
        together = self._within(time_ms - self._prev_ruler_ms, LINE_STEP_MS)
        self._prev_ruler, self._prev_ruler_ms = ruler, time_ms
        crossed = gap = False
        if prev is not None:
            step = ruler - prev
            # The wrap is a drop of more than half the track, and the track
            # is taken to be at least _MIN_TRACK_M long: a smaller drop
            # cannot be one, and the detector need not be asked.
            if together and step < -0.5 * _MIN_TRACK_M:
                length = max(self._max_ruler, _MIN_TRACK_M)
                crossed = finish_crossings((prev, ruler), track_length_m=length).size > 0
            gap = not crossed and abs(step) > RULER_GAP_M
        if ruler > self._max_ruler:
            self._max_ruler = ruler
        return crossed, gap

    def _finish_crossing(self, obs: LapObservation, row: int) -> None:
        """This sample is the first after the line."""
        self._seal_awaiting()
        lap = self.laps[-1]
        self._close(lap, row, FINISH, obs.time_ms)
        self.boundaries += 1
        self.laps.append(LapRecord(lap.index + 1, row, FINISH))
        if self._pending is not None:
            # Its IS_LAP came first.
            lap.lap_time_ms = self._pending[1]
            self._pending = None
            self._seal(lap)
        elif obs.session is None:
            self._seal(lap)  # no InSim: no IS_LAP will come
        else:
            self._awaiting, self._awaiting_since_ms = lap, obs.time_ms

    def _on_lap_packet(self, obs: LapObservation, row: int, lap_time_ms: int | None) -> bool:
        """Give the IS_LAP to its crossing; return whether it cut a lap itself."""
        awaiting = self._awaiting
        if awaiting is not None:
            awaiting.lap_time_ms = lap_time_ms
            self._seal_awaiting()
            return False
        if self._line_start_ms is not None:
            started, self._line_start_ms = self._line_start_ms, None
            if self._within(obs.time_ms - started, LAP_PACKET_AFTER_MS):
                return False  # the packet of the crossing the stream starts at
        if obs.ruler_m is None:
            # No ruler in this capture: the packet is all there is.
            self._cut_at_lap_packet(obs, row, lap_time_ms)
            return True
        self._pending = (obs.time_ms, lap_time_ms)
        return False

    def _expire(self, obs: LapObservation, row: int, cut: bool) -> bool:
        """Stop waiting for what did not come in time."""
        if self._awaiting is not None and not self._within(
            obs.time_ms - self._awaiting_since_ms, LAP_PACKET_AFTER_MS
        ):
            self._seal_awaiting()
        pending = self._pending
        if pending is None or self._within(obs.time_ms - pending[0], LAP_PACKET_BEFORE_MS):
            return False
        # The IS_LAP had no crossing: the lap ends here.
        self._pending = None
        if cut:
            return False  # a lap already begins at this sample
        self._cut_at_lap_packet(obs, row, pending[1])
        return True

    @staticmethod
    def _within(elapsed_ms: int, limit_ms: int) -> bool:
        # A negative time is LFS's clock starting again: the wait is over.
        return 0 <= elapsed_ms <= limit_ms

    def _cut_at_lap_packet(self, obs: LapObservation, row: int, lap_time_ms: int | None) -> None:
        self._seal_awaiting()
        lap = self.laps[-1]
        lap.lap_time_ms = lap_time_ms
        self._close(lap, row, LAP_PACKET, obs.time_ms)
        self._seal(lap)
        self.boundaries += 1
        self.laps.append(LapRecord(lap.index + 1, row, LAP_PACKET))

    # -- closing --------------------------------------------------------------

    def _close(self, lap: LapRecord, row: int, ends: str, time_ms: int | None) -> None:
        lap.end_row = row
        lap.ends = ends
        lap.end_time_ms = time_ms
        lap.complete = (
            lap.started_at_line
            and lap.ended_at_line
            and not lap.has_gap
            and (lap.ruler_max_m is None or lap.ruler_span_m >= RULER_COVERAGE * self._max_ruler)
        )
        self._events.append(LapEvent("closed", lap=lap))

    def _seal(self, lap: LapRecord) -> None:
        lap.sealed = True
        self._events.append(LapEvent("sealed", lap=lap, lap_time_ms=lap.lap_time_ms))

    def _seal_awaiting(self) -> None:
        if self._awaiting is not None:
            lap, self._awaiting = self._awaiting, None
            self._seal(lap)


# ---------------------------------------------------------------------------
# Slicing a list of samples
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class LapSlice:
    """One lap of a buffer of samples.

    ``lap_index`` is the number of the lap in the capture (see the module
    docstring; 0 is the run before the first finish crossing). ``samples``
    are ``[start_idx, end_idx)`` of the buffer. ``lap_ms`` is the time LFS
    reported (IS_LAP) when it reported one. ``distance_m`` is the stretch
    of track ruler the lap covers and ``duration_s`` the time from its
    first sample to the boundary that ended it.
    """

    lap_index: int
    samples: list[TelemetrySample]
    start_idx: int
    end_idx: int
    duration_s: float
    distance_m: float
    lap_ms: int | None = None
    complete: bool = True


def track_laps(samples: Iterable[TelemetrySample]) -> list[LapRecord]:
    """Run the tracker over ``samples``; return every lap, all of them sealed."""
    tracker = LapTracker()
    for sample in samples:
        tracker.feed(LapObservation.from_sample(sample))
    tracker.finish()
    return tracker.laps


def slice_into_laps(
    samples: Sequence[TelemetrySample],
    *,
    include_out_lap: bool = False,
) -> list[LapSlice]:
    """Slice ``samples`` into laps with the rule of this module.

    Only the complete laps are returned, unless ``include_out_lap`` is set:
    then also the pieces that are not complete laps (the run before the
    first crossing, the lap cut by the end of the buffer...), when they
    last at least :data:`MIN_FRAGMENT_MS`. The numbers of the laps are the
    same either way.
    """
    slices: list[LapSlice] = []
    for lap in track_laps(samples):
        if not lap_gets_file(lap, include_incomplete=include_out_lap):
            continue
        assert lap.end_row is not None
        slices.append(
            LapSlice(
                lap_index=lap.index,
                samples=list(samples[lap.start_row : lap.end_row]),
                start_idx=lap.start_row,
                end_idx=lap.end_row,
                duration_s=lap.duration_s,
                distance_m=lap.ruler_span_m,
                lap_ms=lap.lap_time_ms,
                complete=lap.complete,
            )
        )
    return slices


def lap_file_path(out_dir: Path, stem: str, session_tag: str, lap_index: int, suffix: str) -> Path:
    """``<out_dir>/<stem>[_<session_tag>]_lapNN<suffix>``."""
    tag = f"_{session_tag}" if session_tag else ""
    return out_dir / f"{stem}{tag}_lap{lap_index:02d}{suffix}"


def write_per_lap_files(
    samples: Sequence[TelemetrySample],
    *,
    out_dir: Path,
    stem: str,
    suffix: str = ".csv",
    session_tag: str = "",
    include_out_lap: bool = False,
    skip_lap_indices: Iterable[int] = (),
) -> list[tuple[Path, LapSlice, int]]:
    """Slice ``samples`` and write one CSV per lap.

    Returns ``(path, LapSlice, rows_written)`` for every lap of
    :func:`slice_into_laps`. A lap listed in ``skip_lap_indices`` is
    reported with ``rows_written=0`` and its file is left as it is.
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    written: list[tuple[Path, LapSlice, int]] = []
    skip = frozenset(int(i) for i in skip_lap_indices)
    for lap in slice_into_laps(samples, include_out_lap=include_out_lap):
        path = lap_file_path(out_dir, stem, session_tag, lap.lap_index, suffix)
        if lap.lap_index in skip:
            written.append((path, lap, 0))
            continue
        meta = {
            "kind": KIND_LAP,
            "lap_index": lap.lap_index,
            "lap_time_ms": lap.lap_ms,
            "complete": lap.complete,
        }
        rows = write_csv_replay(path, lap.samples, meta=meta)
        written.append((path, lap, rows))
    return written


def _split_row(line: str) -> list[str]:
    """The cells of one CSV line."""
    if '"' not in line:
        return line.rstrip("\r\n").split(",")
    return next(csv.reader([line]))


class _SessionFile:
    """A session file opened for reslicing: its head, then its rows."""

    def __init__(self, src_csv: Path) -> None:
        self.path = src_csv
        self.schema_line = ""
        self.header_line = ""
        self._fp = src_csv.open("r", newline="", encoding="utf-8-sig")
        try:
            for line in self._fp:
                if not line.startswith("#"):
                    self.header_line = line
                    break
                if line.startswith(SCHEMA_PREFIX):
                    self.schema_line = line
            if not self.header_line.strip():
                raise ValueError("not a telemetry CSV: no column header")
        except BaseException:
            # A file that is not text raises while it is read: no file may
            # stay open behind an error.
            self._fp.close()
            raise
        self.columns = _split_row(self.header_line)

    def rows(self) -> Iterator[tuple[str, list[str]]]:
        """``(line, cells)`` of every data row, the line as it is in the file.

        A last row that was cut short (a capture that was killed) is left
        out.
        """
        for line in self._fp:
            if not line.endswith("\n"):
                break  # the file ends in the middle of a row
            cells = _split_row(line)
            if len(cells) == len(self.columns):
                yield line, cells

    def close(self) -> None:
        self._fp.close()


def reslice_csv(
    src_csv: Path,
    *,
    out_dir: Path | None = None,
    stem: str | None = None,
    suffix: str = ".csv",
    session_tag: str = "",
    include_out_lap: bool = False,
) -> list[tuple[Path, LapSlice, int]]:
    """Cut a session file into the per-lap files of its capture.

    The rows are read with the rule of this module and copied as they are,
    so each lap file has every column of the session file, and the files
    are the ones the capture wrote (or would have written) while it ran:
    the complete laps, and with ``include_out_lap`` also the pieces that
    are not complete laps.

    ``out_dir`` defaults to ``src_csv.parent``; ``stem`` defaults to
    ``src_csv.stem``. The original file is left untouched. Returns
    ``(path, LapSlice, rows)`` per file written; the slices carry no
    samples (``samples`` is empty), only the facts of each lap.
    """
    from .lap_files import LapFileSet  # it imports this module

    src_csv = Path(src_csv)
    # A capture that discarded its first laps says where its file starts.
    first_lap = read_preamble(src_csv).meta.get("first_lap_index")
    first_lap = first_lap if isinstance(first_lap, int) and first_lap > 0 else 0
    source = _SessionFile(src_csv)
    try:
        observer = RowObserver(source.columns)
    except ValueError:
        source.close()
        raise
    tracker = LapTracker(first_lap_index=first_lap, starts_at_line=first_lap > 0)
    files = LapFileSet(
        out_dir if out_dir is not None else src_csv.parent,
        stem if stem is not None else src_csv.stem,
        suffix=suffix,
        session_tag=session_tag,
        schema_line=source.schema_line,
        header_line=source.header_line,
        include_incomplete=include_out_lap,
    )

    def seal_laps() -> None:
        for event in tracker.drain():
            if event.kind == "sealed" and event.lap is not None:
                files.seal(event.lap)

    try:
        for line, cells in source.rows():
            try:
                obs = observer.observe(cells)
            except ValueError:
                continue  # a row with a number cut in the middle
            # Each lap file says the car and the track of its own rows.
            files.car = obs.car
            files.track = obs.track
            files.write(tracker.feed(obs).index, line)
            seal_laps()
        tracker.finish()
        seal_laps()
    finally:
        files.close()
        source.close()
    return [
        (
            path,
            LapSlice(
                lap_index=lap.index,
                samples=[],
                start_idx=lap.start_row,
                end_idx=lap.end_row if lap.end_row is not None else lap.start_row + lap.rows,
                duration_s=lap.duration_s,
                distance_m=lap.ruler_span_m,
                lap_ms=lap.lap_time_ms,
                complete=lap.complete,
            ),
            count,
        )
        for path, lap, count in files.written
    ]


__all__ = [
    "LAP_PACKET_AFTER_MS",
    "LAP_PACKET_BEFORE_MS",
    "LINE_STEP_MS",
    "MIN_FRAGMENT_MS",
    "RULER_COVERAGE",
    "RULER_GAP_M",
    "LapEvent",
    "LapObservation",
    "LapRecord",
    "LapSlice",
    "LapTracker",
    "RowObserver",
    "lap_file_path",
    "lap_gets_file",
    "reslice_csv",
    "slice_into_laps",
    "track_laps",
    "write_per_lap_files",
]
