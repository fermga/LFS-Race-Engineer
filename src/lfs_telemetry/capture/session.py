"""One capture, from the first sample to the files on disk.

:class:`CaptureSession` receives the fused samples one at a time
(:meth:`CaptureSession.handle_sample`) and is told when the capture is over
(:meth:`CaptureSession.finish`). It needs no socket and no event loop: the
``capture`` command feeds it from the network with :meth:`CaptureSession.run`,
a test feeds it samples it made up.
"""

from __future__ import annotations

import argparse
import asyncio
import enum
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

from ..telemetry.constants import SPEED_MS_TO_KMH
from ..telemetry.lap_slicer import (
    LAP_COUNT_BACK,
    NEW_STINT,
    SESSION_CHANGED,
    LapEvent,
    LapObservation,
    LapRecord,
    LapTracker,
)
from ..telemetry.live import ContextSnapshot, TelemetrySample
from ..telemetry.protocol.insim import RaceContext
from .live_feed import LiveFeed
from .status import StatusReporter
from .store import CaptureFiles

if TYPE_CHECKING:
    from ..telemetry.live import LiveTelemetry

#: Speed (m/s, about 10.8 km/h) from which a car counts as moving when the
#: capture waits for it (``--wait-on-track``).
ARM_SPEED_MS = 3.0
#: Samples between two progress lines.
PROGRESS_EVERY = 200
#: Seconds between two ``--debug-insim`` heartbeats.
HEARTBEAT_S = 5.0


@dataclass(slots=True)
class CaptureOptions:
    """What a capture was asked to do (the options of the command)."""

    output: Path
    laps: int = 0
    warmup_laps: int = 0
    trim_out_lap: bool = False
    per_lap: bool = False
    no_aggregate: bool = False
    include_out_lap: bool = False
    wait_on_track: bool = False
    no_csv: bool = False
    seconds: float = 0.0
    debug_insim: bool = False
    live_file: Path | None = None
    lap_stem: str | None = None
    lap_folders: bool = False

    @classmethod
    def from_args(cls, args: argparse.Namespace) -> CaptureOptions:
        """Read the options from the parsed command line.

        ``--include-out-lap`` means "keep every piece that is driven": it
        waits for the car to move, and nothing is discarded (the command
        line refuses it together with ``--warmup-laps`` or
        ``--trim-out-lap``). A session file without an extension gets
        ``.csv``.
        """
        output = Path(args.output)
        if not output.suffix:
            # ``capture stint`` used to write a session file called
            # ``stint``, which no catalog lists, next to ``stint_lap01.csv``.
            output = output.with_name(output.name + ".csv")
        options = cls(
            output=output,
            laps=int(args.laps),
            warmup_laps=int(getattr(args, "warmup_laps", 0) or 0),
            trim_out_lap=bool(getattr(args, "trim_out_lap", False)),
            per_lap=bool(args.per_lap),
            no_aggregate=bool(getattr(args, "no_aggregate", False)),
            include_out_lap=bool(getattr(args, "include_out_lap", False)),
            wait_on_track=bool(getattr(args, "wait_on_track", False)),
            no_csv=bool(getattr(args, "no_csv", False)),
            seconds=float(args.seconds),
            debug_insim=bool(getattr(args, "debug_insim", False)),
            live_file=getattr(args, "live_file", None),
            lap_stem=getattr(args, "lap_stem", None),
            lap_folders=bool(getattr(args, "lap_folders", False)),
        )
        if options.include_out_lap:
            options.trim_out_lap = False
            options.warmup_laps = 0
            options.wait_on_track = True
        return options

    @property
    def use_laps(self) -> bool:
        """The capture ends after a number of laps."""
        return self.laps > 0

    @property
    def follows_laps(self) -> bool:
        """Laps matter to what is recorded (a lap limit or per-lap files)."""
        return self.use_laps or self.per_lap

    @property
    def laps_to_discard(self) -> int | None:
        """How the start of the capture is discarded, if it is.

        ``None`` records everything. A number ``n`` starts recording at the
        lap after the first ``n`` laps that begin at the finish line:
        ``--trim-out-lap`` gives 0 (start at the first crossing), each
        warm-up lap one more. Both only apply when laps matter
        (``follows_laps``). Once recording has started, everything is
        recorded.
        """
        if not self.follows_laps:
            return None
        if self.warmup_laps > 0:
            return self.warmup_laps
        return 0 if self.trim_out_lap else None


class Verdict(enum.Enum):
    """What :meth:`CaptureSession.handle_sample` did with a sample."""

    #: Not recorded: the capture waits for the car to move.
    WAITING = "waiting"
    #: Recorded; the capture goes on.
    RECORDED = "recorded"
    #: Recorded, and it completed the last lap asked for: the capture is over.
    FINISHED = "finished"


class CaptureSession:
    """The state of one capture and what each sample does to it.

    The laps are cut by a :class:`~lfs_telemetry.telemetry.lap_slicer.LapTracker`
    (``tracker``), the same rule ``reslice`` applies to a session file: the
    per-lap files written while the capture runs, the ones written when it
    stops and the ones ``reslice`` makes afterwards are the same files.

    ``clock`` gives the time (seconds, monotonic) used for the snapshot
    rate and the lap clock fallback when :meth:`handle_sample` is not given
    one.
    """

    def __init__(
        self,
        options: CaptureOptions,
        *,
        status: StatusReporter | None = None,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.options = options
        self.status = status if status is not None else StatusReporter()
        self.clock = clock
        #: Where the samples go; ``None`` in overlay-only mode (``--no-csv``).
        self.files: CaptureFiles | None = None
        if not options.no_csv:
            self.files = CaptureFiles(
                options.output,
                self.status,
                session_file=not (options.per_lap and options.no_aggregate),
                per_lap=options.per_lap,
                include_incomplete=options.include_out_lap,
                lap_stem=options.lap_stem,
                lap_folders=options.lap_folders,
            )
        self.live_feed = LiveFeed(options.live_file, self.status)
        self.tracker = LapTracker()
        #: ``False`` while the capture waits for the car to move.
        self.armed = not options.wait_on_track
        #: Samples taken since the capture was armed.
        self.samples_seen = 0
        #: When the time limit started to count (see :meth:`begin`):
        #: ``None`` while the capture waits for the car to move.
        self.armed_at: float | None = None
        #: The capture ended because its time limit was reached.
        self.reached_time_limit = False
        #: Complete laps recorded so far.
        self.completed_laps = 0
        #: The car the capture follows: the one LFS reports as viewed.
        self.view_plid: int | None = None
        #: Number of the first lap that is recorded; ``None`` until recording
        #: starts (a capture that discards its first laps).
        self.first_recorded_lap: int | None = None
        self._warmup_left = options.laps_to_discard
        self._warmup_done = 0
        self._last_lap_index = -1
        self._debug_lap_counts: dict[int, int] = {}
        self._last_heartbeat: float | None = None

    # -- one sample -------------------------------------------------------

    def begin(self, now: float | None = None) -> None:
        """The capture starts now: its time limit counts from here.

        For a capture that waits for the car to move it counts from that
        moment instead (``--seconds 600 --wait-on-track`` records ten
        minutes of driving, however long the wait was). Called by whoever
        runs the capture before the first sample; a capture that is never
        told starts its clock at its first sample.
        """
        if self.armed and self.armed_at is None:
            self.armed_at = self.clock() if now is None else now

    def time_is_up(self, now: float | None = None) -> bool:
        """Whether the time limit (``--seconds``) has been reached.

        It can be asked at any moment, samples or not: a capture that
        receives nothing still ends on time.
        """
        seconds = self.options.seconds
        if seconds <= 0 or self.armed_at is None:
            return False
        if (self.clock() if now is None else now) - self.armed_at >= seconds:
            self.reached_time_limit = True
        return self.reached_time_limit

    def handle_sample(self, sample: TelemetrySample, *, now: float | None = None) -> Verdict:
        """Take one fused sample."""
        now = self.clock() if now is None else now
        self.begin(now)
        self.live_feed.take(sample, now)
        if not self.armed and not self._arm(sample, now):
            return Verdict.WAITING
        self.samples_seen += 1
        rc = sample.race_context
        if rc is not None and self.options.debug_insim:
            self._debug(rc, now)
        context = sample.recorded_context
        if context is not None:
            self._follow_view(context)
        lap = self.tracker.feed(LapObservation.from_sample(sample, context))
        self.live_feed.observe(sample, lap)
        if self._recording(lap) and self.files is not None:
            self.files.add(sample, lap.index, new_stint=lap.begins == NEW_STINT and lap.rows == 1)
        if self._apply(self.tracker.drain(), sample, now):
            return Verdict.FINISHED
        if self.samples_seen % PROGRESS_EVERY == 0:
            self.status.say(f"{self.samples_seen} samples", "progress", samples=self.samples_seen)
        return Verdict.RECORDED

    def publish(self, context: RaceContext | None, *, now: float | None = None) -> bool:
        """Write the live snapshot of the capture as it is now.

        ``context`` is the InSim context of the capture (``None`` without
        InSim). Not called by :meth:`handle_sample`: the snapshot is due
        whether or not samples arrive, so whoever runs the capture calls
        this on a timer (the ``capture`` command does, ten times a second).
        """
        return self.live_feed.publish(
            context,
            armed=self.armed,
            samples_count=self.samples_seen,
            now=self.clock() if now is None else now,
        )

    def _arm(self, sample: TelemetrySample, now: float) -> bool:
        """Start recording once the car moves; samples before that are dropped."""
        speed = 0.0
        if sample.outsim is not None:
            vx, vy, vz = sample.outsim.vel
            speed = (vx * vx + vy * vy + vz * vz) ** 0.5
        if speed < ARM_SPEED_MS:
            return False  # standing in the pits, on the grid or in the countdown
        self.armed = True
        self.armed_at = now
        self.live_feed.on_armed(sample, now)
        self.status.say(
            f"armed: car moving ({speed * SPEED_MS_TO_KMH:.1f} km/h) — recording starts now",
            "armed",
            speed_ms=speed,
        )
        return True

    def _debug(self, rc: RaceContext, now: float) -> None:
        for plid, count in rc.lap_count.items():
            if count != self._debug_lap_counts.get(plid, 0):
                self.status.debug(
                    f"IS_LAP plid={plid} laps={count} last={rc.last_lap_ms.get(plid)}ms"
                )
                self._debug_lap_counts[plid] = count
        if self._last_heartbeat is None:
            self._last_heartbeat = now
        if now - self._last_heartbeat >= HEARTBEAT_S:
            self._last_heartbeat = now
            self.status.debug(
                f"hb view_plid={rc.view_player_id} "
                f"track={rc.track} race_in_progress={rc.race_in_progress} "
                f"players={list(rc.players.keys())} "
                f"lap_count={dict(rc.lap_count)}"
            )

    # -- laps -------------------------------------------------------------

    def _follow_view(self, context: ContextSnapshot) -> None:
        """Say which car is followed: always the one LFS reports as viewed.

        The car is never guessed from lap counts: while LFS names no viewed
        car, no car is followed and no IS_LAP is taken for a lap of ours.
        """
        plid = context.view_plid
        if plid is None or plid == self.view_plid:
            return
        previous, self.view_plid = self.view_plid, plid
        if previous is None:
            self.status.say(
                f"tracking PLID {plid} (via view_plid, lap_count={context.view_lap_count})",
                "tracking",
                plid=plid,
            )
        else:
            self.status.say(
                f"view_plid changed {previous} -> {plid} "
                f"(lap_count={context.view_lap_count}); resyncing",
                "tracking",
                plid=plid,
            )

    def _apply(self, events: list[LapEvent], sample: TelemetrySample | None, now: float) -> bool:
        """Act on what the tracker noticed; ``True`` ends the capture."""
        finished = False
        for event in events:
            if event.kind == "new_stint":
                self._on_new_stint(event)
            elif event.kind == "lap_packet" and sample is not None:
                self.live_feed.on_lap_completed(sample, event.lap_time_ms, now)
            elif event.kind == "closed" and event.lap is not None:
                self.live_feed.on_lap_closed(event.lap, sample)
                self._on_lap_closed(event.lap)
            elif event.kind == "sealed" and event.lap is not None:
                self.live_feed.on_lap_sealed(event.lap)
                finished = self._on_lap_sealed(event.lap) or finished
        return finished

    def _on_new_stint(self, event: LapEvent) -> None:
        if event.reason == LAP_COUNT_BACK:
            self.status.say(
                f"lap counter reset detected ({event.before} -> {event.after}); resyncing",
                "new_stint",
                reason=event.reason,
            )
        elif event.reason == SESSION_CHANGED:
            self.status.say(
                "new session detected; the lap in progress is closed as incomplete",
                "new_stint",
                reason=event.reason,
            )
        # A change of the viewed car is reported by _follow_view.
        self.live_feed.on_counter_reset()

    def _recording(self, lap: LapRecord) -> bool:
        """Whether the sample just fed, of ``lap``, is recorded.

        Recording starts at the first sample, or at the finish line once
        the laps to discard are over (``CaptureOptions.laps_to_discard``).
        """
        if self.first_recorded_lap is not None:
            return True
        if lap.index != self._last_lap_index:
            self._last_lap_index = lap.index
            if self._warmup_left is None:
                self.first_recorded_lap = lap.index
            elif lap.started_at_line:
                if self._warmup_left == 0:
                    self.first_recorded_lap = lap.index
                else:
                    self._warmup_left -= 1
        return self.first_recorded_lap is not None

    def _counted(self, lap: LapRecord) -> bool:
        """Whether ``lap`` is one of the laps the capture keeps (not discarded)."""
        first = self.first_recorded_lap
        return first is not None and lap.index >= first

    def _on_lap_closed(self, lap: LapRecord) -> None:
        """A lap ended at this sample (its time may still be on its way)."""
        options = self.options
        if not options.follows_laps or not lap.ended_at_line:
            return
        if not lap.started_at_line:
            self.status.say(
                f"out-lap complete, starting flying laps "
                f"(skipping {options.warmup_laps} warmup, recording {options.laps or 'all'})",
                "out_lap_completed",
                lap_index=lap.index,
            )
        elif self.first_recorded_lap is None or lap.index < self.first_recorded_lap:
            self._warmup_done += 1
            left = max(0, options.warmup_laps - self._warmup_done)
            self.status.say(f"warmup lap done, {left} more to skip", "warmup_lap")

    def _on_lap_sealed(self, lap: LapRecord) -> bool:
        """A lap is final: name its file; ``True`` if it was the last one asked for."""
        options = self.options
        if not options.follows_laps or not self._counted(lap):
            return False
        if self.files is not None:
            self.files.seal(lap)
        if not lap.complete:
            return False
        self.completed_laps += 1
        of_total = f"/{options.laps}" if options.use_laps else ""
        duration = f" ({lap.lap_time_ms / 1000.0:.3f}s)" if lap.lap_time_ms else ""
        self.status.say(
            f"flying lap {self.completed_laps}{of_total} complete{duration}",
            "lap_completed",
            lap=self.completed_laps,
            lap_index=lap.index,
            lap_time_ms=lap.lap_time_ms,
        )
        return options.use_laps and self.completed_laps >= options.laps

    # -- the whole capture -------------------------------------------------

    async def run(
        self,
        live: LiveTelemetry,
        *,
        stop_requested: Callable[[], bool] = lambda: False,
    ) -> None:
        """Take samples from ``live`` until the capture is over.

        It is over when the laps asked for are done, when the time limit
        has passed or when ``stop_requested()`` says so. Both are looked at
        after each recorded sample; a caller that wants the time limit to
        hold while no samples arrive asks :meth:`time_is_up` on a timer
        and cancels this (the ``capture`` command does).
        """
        loop = asyncio.get_running_loop()
        self.begin(loop.time())
        async for sample in live.samples():
            verdict = self.handle_sample(sample, now=loop.time())
            if verdict is Verdict.WAITING:
                continue
            if verdict is Verdict.FINISHED:
                break
            if self.time_is_up(loop.time()):
                self.status.say(
                    f"time limit of {self.options.seconds:g} s reached",
                    "time_limit",
                    seconds=self.options.seconds,
                )
                break
            if stop_requested():
                self.status.say("stop flag set, ending capture loop", "stop_requested")
                break

    def finish(self) -> None:
        """The capture is over: write what is still to be written.

        Never raises: a capture that is being interrupted must not lose the
        files it can still close. Errors are reported instead. The last
        thing written is the final live snapshot: whoever watches it sees
        the capture end once its files are complete.
        """
        try:
            self._finish()
        except Exception as exc:
            self.status.say(f"flush failed: {type(exc).__name__}: {exc}", "write_failed")
        self.live_feed.close(samples_count=self.samples_seen, now=self.clock())

    def _finish(self) -> None:
        options = self.options
        try:
            self.tracker.finish()
            self._apply(self.tracker.drain(), None, self.clock())
            if options.follows_laps and self.tracker.boundaries == 0:
                self.status.say(
                    "WARNING: no IS_LAP packet received. Drove past "
                    "start/finish? In LFS use S1 lap mode, not /restart loops.",
                    "no_lap_boundary",
                )
            if self.files is None:
                self.status.say("overlay-only mode: no CSV written.", "overlay_only")
        finally:
            if self.files is not None:
                self.files.close()
