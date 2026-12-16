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
from ..telemetry.live import TelemetrySample
from ..telemetry.protocol.insim import RaceContext
from .laps import CounterReset, LapCompleted, PlayerLapWatch, Tracking
from .live_feed import LiveFeed
from .status import StatusReporter
from .store import SampleStore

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
    #: ``--warmup-laps`` was given and ``--include-out-lap`` cancelled it.
    warmup_overridden: bool = False

    @classmethod
    def from_args(cls, args: argparse.Namespace) -> CaptureOptions:
        """Read the options from the parsed command line.

        ``--include-out-lap`` means "keep every sample": it switches the
        warm-up laps and the trimming of the out-lap off and waits for the
        car to move.
        """
        options = cls(
            output=args.output,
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
        )
        if options.include_out_lap:
            options.warmup_overridden = options.warmup_laps > 0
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
        self.store = SampleStore(options.output, self.status)
        self.live_feed = LiveFeed(options.live_file, self.status)
        self.watch = PlayerLapWatch()
        #: ``False`` while the capture waits for the car to move.
        self.armed = not options.wait_on_track
        #: The out-lap is over: what is recorded now are flying laps.
        self.flying = False
        self.completed_laps = 0
        self.warmup_left = max(0, options.warmup_laps)
        self._debug_lap_counts: dict[int, int] = {}
        self._last_heartbeat: float | None = None

    # -- one sample -------------------------------------------------------

    def handle_sample(
        self,
        sample: TelemetrySample,
        *,
        live_context: RaceContext | None = None,
        now: float | None = None,
    ) -> Verdict:
        """Take one fused sample.

        ``live_context`` is the context the snapshot is built from; left
        out, it is the one of the sample.
        """
        now = self.clock() if now is None else now
        if not self.armed and not self._arm(sample, now):
            return Verdict.WAITING
        if not self.options.no_csv:
            self.store.append(sample)
        rc = sample.race_context
        if rc is not None:
            if self.options.debug_insim:
                self._debug(rc, now)
            if self._follow_laps(sample, rc, now):
                return Verdict.FINISHED
        if len(self.store) % PROGRESS_EVERY == 0:
            self.status.say(f"{len(self.store)} samples", "progress", samples=len(self.store))
        self.live_feed.publish(
            sample,
            live_context if live_context is not None else rc,
            armed=self.armed,
            samples_count=len(self.store),
            now=now,
        )
        return Verdict.RECORDED

    def _arm(self, sample: TelemetrySample, now: float) -> bool:
        """Start recording once the car moves; samples before that are dropped."""
        speed = 0.0
        if sample.outsim is not None:
            vx, vy, vz = sample.outsim.vel
            speed = (vx * vx + vy * vy + vz * vz) ** 0.5
        if speed < ARM_SPEED_MS:
            return False  # standing in the pits, on the grid or in the countdown
        self.armed = True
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

    def _follow_laps(self, sample: TelemetrySample, rc: RaceContext, now: float) -> bool:
        """Apply what changed for the followed car; ``True`` ends the capture."""
        for event in self.watch.poll(rc):
            if isinstance(event, Tracking):
                self._on_tracking(sample, event)
            elif isinstance(event, CounterReset):
                self._on_counter_reset(sample, event)
            elif isinstance(event, LapCompleted) and self._on_lap_completed(sample, event, now):
                return True
        return False

    def _restart_window(self, sample: TelemetrySample) -> None:
        """``sample`` is the first of a lap: forget (or keep) what came before."""
        if self.options.trim_out_lap:
            self.store.restart_from(sample)
        else:
            self.store.start_lap_at_last_sample()

    def _on_tracking(self, sample: TelemetrySample, event: Tracking) -> None:
        if event.guessed:
            # No IS_NPL arrived, so the car is known only after its first
            # IS_LAP: that lap was the out-lap, flying laps start here.
            if self.options.follows_laps:
                self._restart_window(sample)
                self.flying = True
            self.status.say(
                f"tracking PLID {event.plid} "
                f"(no IS_NPL; assuming first {event.lap_count} "
                f"lap(s) were out-lap, starting flying now)",
                "tracking",
                plid=event.plid,
            )
        elif event.previous is None:
            self.status.say(
                f"tracking PLID {event.plid} (via view_plid, lap_count={event.lap_count})",
                "tracking",
                plid=event.plid,
            )
        else:
            self.status.say(
                f"view_plid changed {event.previous} -> {event.plid} "
                f"(lap_count={event.lap_count}); resyncing",
                "tracking",
                plid=event.plid,
            )

    def _on_counter_reset(self, sample: TelemetrySample, event: CounterReset) -> None:
        self.status.say(
            f"lap counter reset detected ({event.previous} -> {event.current}); resyncing",
            "session_reset",
        )
        if self.options.follows_laps:
            # The lap in progress is orphaned: the window starts again here
            # and the next lap completed is an out-lap again.
            self._restart_window(sample)
            self.flying = False
        self.live_feed.on_counter_reset()

    def _on_lap_completed(self, sample: TelemetrySample, event: LapCompleted, now: float) -> bool:
        """A lap ended; the newest sample is the first of the next one."""
        self.live_feed.on_lap_completed(sample, event.lap_ms, now)
        options = self.options
        if not options.follows_laps:
            return False
        if not self.flying:
            self._end_out_lap(sample, event.lap_ms)
            return False
        if self.warmup_left > 0:
            self.warmup_left -= 1
            self.store.restart_from(sample)
            self.status.say(f"warmup lap done, {self.warmup_left} more to skip", "warmup_lap")
            return False
        if options.per_lap:
            self.store.close_lap(self.completed_laps + 1, event.lap_ms)
        self.completed_laps += 1
        of_total = f"/{options.laps}" if options.use_laps else ""
        duration = f" ({event.lap_ms / 1000.0:.3f}s)" if event.lap_ms else ""
        self.status.say(
            f"flying lap {self.completed_laps}{of_total} complete{duration}",
            "lap_completed",
            lap=self.completed_laps,
            lap_time_ms=event.lap_ms,
        )
        return options.use_laps and self.completed_laps >= options.laps

    def _end_out_lap(self, sample: TelemetrySample, lap_ms: int | None) -> None:
        """The first lap completed ends the out-lap; flying laps start."""
        options = self.options
        out_lap = self.store.samples[: len(self.store) - 1]
        if options.per_lap and options.include_out_lap and out_lap:
            # Written before the window moves, so that it can be looked at
            # while the capture goes on.
            self.store.write_lap(0, list(out_lap), lap_ms)
        self._restart_window(sample)
        self.flying = True
        self.status.say(
            f"out-lap complete, starting flying laps "
            f"(skipping {self.warmup_left} warmup, recording {options.laps or 'all'})",
            "out_lap_completed",
        )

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
        after each recorded sample.
        """
        loop = asyncio.get_running_loop()
        seconds = self.options.seconds
        deadline = None if seconds <= 0 else loop.time() + seconds
        async for sample in live.samples():
            verdict = self.handle_sample(sample, live_context=live.race_context, now=loop.time())
            if verdict is Verdict.WAITING:
                continue
            if verdict is Verdict.FINISHED:
                break
            if deadline is not None and loop.time() >= deadline:
                break
            if stop_requested():
                self.status.say("stop flag set, ending capture loop", "stop_requested")
                break

    def finish(self) -> None:
        """The capture is over: write what is still to be written."""
        options = self.options
        if options.follows_laps and not self.flying:
            self.status.say(
                "WARNING: no IS_LAP packet received. Drove past "
                "start/finish? In LFS use S1 lap mode, not /restart loops.",
                "no_lap_packet",
            )
        if options.no_csv:
            self.status.say("overlay-only mode: no CSV written.", "overlay_only")
            return
        self.store.flush(
            per_lap=options.per_lap,
            include_out_lap=options.include_out_lap,
            aggregate=not (options.per_lap and options.no_aggregate),
        )
