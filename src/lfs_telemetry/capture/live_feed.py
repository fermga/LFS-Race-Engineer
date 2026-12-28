"""The live side of a capture: lap clock, delta, prediction, fuel, snapshot.

:class:`LiveFeed` is told what the session sees (a sample, the car armed, a
lap completed, the lap count reset) and turns the newest sample and the
InSim context into the snapshot the overlay reads
(:mod:`lfs_telemetry.telemetry.live_publisher`).

When a snapshot is written is not up to the samples: the capture command
calls :meth:`LiveFeed.publish` on a timer, :data:`PUBLISH_INTERVAL_S`
apart, from the moment it starts. The file therefore exists, and keeps
changing, while the capture waits for LFS, while the car stands on the
grid before the capture is armed, in the garage and on pause (no samples
arrive then, but the standings still do). Its ``ts`` field is the
heartbeat: it differs in every snapshot, so even a capture with nothing
new to say rewrites a file that is not the one before. A reader may take
a file that stopped changing for a capture that stopped.

When the capture ends it writes one last snapshot that says so
(``capture_ended``) and holds no values, so that nothing of the session
is left on show; a file left by an earlier capture is deleted at the
start (:meth:`LiveFeed.remove_stale_files`).

What moves of the car (its place, the revs, the pedals...) is also told with
every sample, a hundred times a second, outside the file:
:class:`~lfs_telemetry.telemetry.car_now.CarNow`.
"""

from __future__ import annotations

import contextlib
import math
from collections import deque
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any

from ..telemetry import live_publisher
from ..telemetry.car_now import CarNow
from ..telemetry.frames import world_to_car
from ..telemetry.fuel_tracker import FuelTracker
from ..telemetry.lap_slicer import NEW_STINT, LapRecord
from ..telemetry.live import ContextSnapshot, TelemetrySample
from ..telemetry.live_gaps import PassageBook
from ..telemetry.node_delta import LapDeltaTracker, NodeDeltaTracker
from ..telemetry.predict import SplitPredictor
from ..telemetry.protocol.insim import RaceContext
from ..telemetry.protocol.packets import DL_PITSPEED, WHEEL_ORDER
from ..telemetry.track.loader import load_node_distances
from ..telemetry.tyre_laps import TyreLaps, WheelSample
from ..telemetry.tyre_state import classify, grip_in_hand, slip_in_peaks
from .status import StatusReporter

#: Seconds between two snapshots.
PUBLISH_INTERVAL_S = 0.1
#: A sample older than this (seconds) is no longer the state of the car:
#: LFS stopped sending (the garage, a pause, an outside view). The values
#: of the car are then left out of the snapshot instead of being frozen.
SAMPLE_FRESH_S = 1.0
#: Milliseconds of LFS's clock, after a finish crossing, during which the
#: fuel margin of before it is kept.
FUEL_MARGIN_HOLD_MS = 1000


_Owner = tuple[int, str | None, int | None, str | None]


def _owner(ctx: RaceContext | ContextSnapshot) -> _Owner:
    """Identity of the car and race, either at sample arrival or right now."""
    if isinstance(ctx, ContextSnapshot):
        return ctx.session_generation, ctx.track, ctx.view_plid, ctx.view_car
    plid = ctx.view_player_id
    player = ctx.players.get(plid) if plid is not None else None
    return ctx.session_generation, ctx.track, plid, player.car_name if player else None


def _speed_ms(sample: TelemetrySample) -> float | None:
    if sample.outsim is None:
        return None
    vx, vy, vz = sample.outsim.vel
    return float((vx * vx + vy * vy + vz * vz) ** 0.5)


def _fuel_pct(sample: TelemetrySample) -> float | None:
    """Fuel on board (percent of the tank), from the dashboard packet."""
    og = sample.outgauge
    return og.fuel * 100.0 if og is not None else None


def _wheel_samples(wheels: Sequence[Any]) -> list[WheelSample]:
    """The wheels of a sample for the trend of the tyres: grip in hand and air, by corner."""
    return [
        (
            corner,
            grip_in_hand(
                {
                    "slip_frac": float(wheel.slip_fraction),
                    "touching": wheel.touching,
                    "load_n": wheel.vertical_load_n,
                }
            ),
            float(wheel.air_temp_c),
        )
        for corner, wheel in zip(WHEEL_ORDER, wheels, strict=True)
    ]


def _ruler_m(sample: TelemetrySample) -> float | None:
    """Position of the car on the track ruler, when the sample has one."""
    os2 = sample.outsim2
    ruler = os2.indexed_distance_m if os2 is not None else None
    if ruler is None or not math.isfinite(ruler):
        return None
    return float(ruler)


class LiveFeed:
    """Keeps the per-lap trackers and publishes the live snapshot.

    ``live_file`` is where the snapshot goes; with ``None`` nothing is
    published, but the trackers still follow the laps.
    """

    def __init__(self, live_file: Path | None, status: StatusReporter) -> None:
        self.live_file = live_file
        self.status = status
        self._car_now: CarNow | None = None
        if live_file is not None:
            try:
                self._car_now = CarNow(live_file)
            except (OSError, ValueError) as exc:
                # The layers then move from one snapshot to the next.
                status.say(f"no shared memory for the live layers: {type(exc).__name__}: {exc}")
        #: Delta to the best lap by the track ruler (every sample has it with
        #: the extended OutSim packet), and its stand-in by path node for a
        #: capture without the ruler.
        self.lap_delta = LapDeltaTracker()
        self.node_delta = NodeDeltaTracker()
        # Number of the lap in progress if the ruler tracker follows it: a
        # lap that began at the finish line, in a capture with the ruler.
        self._delta_lap: int | None = None
        #: Best segments and lap projection; ``None`` until the number of
        #: splits of the track is known (``RaceContext.num_splits``).
        self.split_predictor: SplitPredictor | None = None
        self.fuel = FuelTracker(window=3)
        self._bests_of: _Owner | None = None
        self._driver_connection: int | None = None
        # LFS's own clock (OutGauge time_ms) when the lap in progress began.
        # Preferred over the wall clock: it has neither the jitter of the
        # InSim connection nor the latency of the event loop.
        self._lap_start_og_ms: int | None = None
        # Wall-clock fallback for a capture without OutGauge.
        self._lap_started_at: float | None = None
        # The newest sample received, recorded or not, and when it came.
        self._newest: TelemetrySample | None = None
        self._newest_at = 0.0
        # The last write failed: said once, not ten times a second.
        self._write_failing = False
        # Distance from the finish line of each path node of the track, so
        # that gaps are measured along the track and not in a straight line.
        self._track: str | None = None
        self._node_to_s_m: list[float] = []
        self._track_length_m = 0.0
        # Where each car was at the last snapshot, for the standings of a
        # race while a car is between the finish node and the timing line.
        self._seam = live_publisher.FinishLineSeam()
        # When each car was at each place of the track, for the gaps.
        self._passages = PassageBook()
        # The best time of each sector, of each car and of them all, kept
        # lap after lap for the sectors the standings show.
        self._sector_book = live_publisher.SectorBook()
        # The fuel margin of a race, and LFS's clock until which the one
        # shown is kept: the lap is cut by the track ruler a moment before
        # InSim counts it, and in between there is one lap too many to go.
        self._fuel_margin: float | None = None
        self._fuel_margin_hold_ms: int | None = None
        # What each tyre did since the last snapshot: [locked, spun, slid,
        # highest slip fraction, highest excess of an event]. A snapshot
        # shows one sample in ten, and a lock-up can be shorter than the
        # tenth of a second between two.
        self._tyre_window: dict[str, list[Any]] = {}
        # Two laps can be eligible at once: the crossing sample starts the
        # next lap just before the previous lap closes. Each one counts its
        # wheel readings and adds up the air temperature of the four tyres.
        self._observer_laps: dict[int, list[int]] = {}
        # Mean temperature of each tyre over the last whole laps, newest last.
        self._tyre_laps: deque[dict[str, float]] = deque(maxlen=3)
        # The grip each tyre kept in hand and the air inside it by sector, over
        # the laps of the picture of the pace. A visit to the pits leaves a
        # hole in them; another driver or session starts them again.
        self._tyre_trend = TyreLaps()
        # The splits LFS had counted when each of those laps began: its notice
        # of the lap that ended, which empties them, can come some samples late.
        self._splits_before: dict[int, int] = {}
        self._recent_times: deque[int] = deque(maxlen=3)
        self._awaiting_time: int | None = None
        self._pit_stops: int | None = None

    # -- what the session tells -------------------------------------------

    def take(self, sample: TelemetrySample, now: float) -> None:
        """``sample`` is the newest one received, whether it is recorded or not.

        The snapshot shows it (the revs, the gear, the fuel...) also while
        the capture waits for the car to move.
        """
        # A change between two publications must also split the tyre window.
        self._check_owner(sample.context or sample.race_context, sample.race_context)
        ctx, gauge = sample.race_context, sample.outgauge
        if ctx is not None and gauge is not None and gauge.player_id == ctx.view_player_id:
            previous = self._newest.outgauge if self._newest is not None else None
            lights = (
                previous.show_lights if previous and previous.player_id == gauge.player_id else 0
            )
            if (lights ^ gauge.show_lights) & DL_PITSPEED:
                ctx.alert_changed.set()
        self._newest = sample
        self._newest_at = now
        self._note_tyres(sample)
        if self._car_now is not None:
            live = ctx is None or ctx.connected
            values = live_publisher.car_values(live=live, **self._car_values(sample, ctx))
            self._car_now.write(sample.time_ms, values)

    def _note_tyres(self, sample: TelemetrySample) -> None:
        """Add what the tyres of ``sample`` do to the window of the next snapshot."""
        os2 = sample.outsim2
        if os2 is None or not os2.wheels:
            return
        speed_ms = _speed_ms(sample) or 0.0
        for corner, wheel in zip(WHEEL_ORDER, os2.wheels, strict=True):
            lock, spin, slide = classify(
                wheel.slip_fraction,
                wheel.slip_ratio,
                wheel.tan_slip_angle,
                wheel.vertical_load_n,
                wheel.touching,
                speed_ms,
            )
            seen = self._tyre_window.setdefault(corner, [False, False, False, 0.0, 0.0])
            seen[0] = seen[0] or bool(lock)
            seen[1] = seen[1] or bool(spin)
            seen[2] = seen[2] or bool(slide)
            if lock or spin or slide:
                excess = float(slip_in_peaks(wheel.slip_ratio, wheel.tan_slip_angle))
                seen[4] = max(seen[4], excess)
            fraction = float(wheel.slip_fraction)
            if wheel.touching and math.isfinite(fraction):
                seen[3] = max(seen[3], fraction)

    def _take_tyre_window(self, values: dict[str, Any]) -> None:
        """Put the window into the tyre rows of ``values`` and start a new one."""
        window, self._tyre_window = self._tyre_window, {}
        for row in values.get("last_sample_tyres") or ():
            seen = window.get(row["corner"])
            if seen is None:
                continue
            row["lock"], row["spin"], row["slide"] = seen[0], seen[1], seen[2]
            row["slip_excess"] = float(seen[4])
            row["slip_frac_peak"] = max(float(seen[3]), float(row["slip_frac"]))

    def on_armed(self, sample: TelemetrySample, now: float) -> None:
        """Recording starts: the lap clock starts with it.

        Without this the clock would be unknown until the first IS_LAP, no
        node would be recorded during the first lap and the delta would
        only work from the third lap on.
        """
        og = sample.outgauge
        if og is not None and self._lap_start_og_ms is None:
            self._lap_start_og_ms = int(og.time_ms)
            self._lap_started_at = now

    def on_counter_reset(self) -> None:
        """The lap count went back (a restart): the lap in progress is void."""
        self._reset_observer_laps()
        self._tyre_trend.reset()
        self._lap_started_at = None
        self._lap_start_og_ms = None
        self._reset_lap()

    def on_lap_completed(self, sample: TelemetrySample, lap_ms: int | None, now: float) -> None:
        """The followed car completed a lap with the time ``lap_ms``."""
        self._lap_started_at = now
        og = sample.outgauge
        self._lap_start_og_ms = int(og.time_ms) if og is not None else None
        if lap_ms is None:
            self._reset_lap()
            return
        self.node_delta.complete_lap(int(lap_ms))
        self._observe_lap_time(sample.race_context, int(lap_ms))

    def observe(self, sample: TelemetrySample, lap: LapRecord) -> None:
        """Take a recorded sample, which belongs to ``lap`` of the capture.

        Called for every sample, not only when a snapshot is due: the best
        lap is kept at the full rate of OutSim, which is what makes the
        delta exact between two snapshots.
        """
        if sample is not self._newest:
            self._check_owner(sample.context or sample.race_context, sample.race_context)
        self._track_observer_lap(sample, lap)
        self.fuel.observe_fuel(_fuel_pct(sample))
        ruler = _ruler_m(sample)
        if ruler is None or not lap.started_at_line or lap.has_gap:
            # No ruler, or a lap that began somewhere on the track (its
            # clock does not start at the line), or one with a jump in it
            # (a teleport to the pits, the line crossed backwards): what
            # it took to get here says nothing about the pace.
            if self._delta_lap is not None:
                self.lap_delta.discard(self._delta_lap)
            self._delta_lap = None
            return
        self._delta_lap = lap.index
        self.lap_delta.record(lap.index, ruler, sample.time_ms, _speed_ms(sample))

    def _track_observer_lap(self, sample: TelemetrySample, lap: LapRecord) -> None:
        """Track uninterrupted laps from the line, even without wheel data."""
        ctx = sample.race_context
        plid = sample.context.view_plid if sample.context else None
        if plid is None and ctx is not None:
            plid = ctx.view_player_id
        in_pit = (
            ctx is not None
            and plid is not None
            and (ctx.pit_lane.get(plid, 0) != 0 or plid in ctx.tele_pits)
        )
        stops = sample.context.view_pit_stop_count if sample.context else None
        stopped = self._pit_stops is not None and stops is not None and stops != self._pit_stops
        if in_pit or stopped or lap.has_gap:
            # A pit visit can span two laps or replace the tyres. The lap
            # under way has no air any more, and is closed as not whole.
            self._reset_observer_laps()
            self._pit_stops = stops
            return
        self._pit_stops = stops
        crossed = len(ctx.current_lap_splits(plid)) if ctx is not None and plid else 0
        if lap.started_at_line and lap.rows == 1:
            self._observer_laps[lap.index] = [0] * (1 + len(WHEEL_ORDER))
            self._tyre_trend.begin(lap.index)
            self._splits_before = {lap.index: crossed}
        air = self._observer_laps.get(lap.index)
        os2 = sample.outsim2
        if air is not None and os2 is not None and os2.wheels:
            air[0] += 1
            for i, wheel in enumerate(os2.wheels, 1):
                air[i] += wheel.air_temp_c
            # The sector is the one LFS has timed the car into: as many
            # splits as it has crossed on this lap. Fewer than when the lap
            # began: LFS has closed the lap before, and counts this one.
            if crossed < self._splits_before.get(lap.index, 0):
                self._splits_before[lap.index] = 0
            sector = crossed - self._splits_before.get(lap.index, 0)
            self._tyre_trend.take(lap.index, sector, _wheel_samples(os2.wheels))

    def _close_observer_lap(self, lap: LapRecord) -> None:
        """Keep only whole laps observed for this driver, and how warm their tyres were."""
        air = self._observer_laps.pop(lap.index, None)
        self._tyre_trend.close(lap.index, whole=air is not None and lap.complete)
        if air is None or not lap.complete:
            self._awaiting_time = None
            self._recent_times.clear()
            self._tyre_laps.clear()
            return
        self._awaiting_time = lap.index
        readings, *totals = air
        if not readings:
            # The mean is of laps one after another.
            self._tyre_laps.clear()
            return
        means = (total / readings for total in totals)
        self._tyre_laps.append(dict(zip(WHEEL_ORDER, means, strict=True)))

    def _tyre_summary(self) -> dict[str, Any] | None:
        """How warm the tyres ran over the last whole laps, up to three.

        The air inside a tyre moves one to three degrees along a lap, so
        which end and which side of the car run warmer is told by the mean
        of whole laps, which stays still along the lap. How the air goes
        from lap to lap is in the trend of the tyres (:mod:`..telemetry.tyre_laps`).
        """
        laps = self._tyre_laps
        if not laps:
            return None
        return {
            "laps": len(laps),
            "mean_c": {c: round(sum(lap[c] for lap in laps) / len(laps), 1) for c in WHEEL_ORDER},
        }

    def _trend_number(self, lap: LapRecord) -> int | None:
        """The number LFS gave ``lap``, which is the one the pace is drawn with.

        It is looked up by the time of the lap among the last ones LFS
        counted for this car: a lap that went through the pits is not there.
        """
        ctx = self._newest.race_context if self._newest is not None else None
        if ctx is None or not lap.lap_time_ms or ctx.view_player_id is None:
            return None
        for number, time_ms in reversed(ctx.recent_laps(ctx.view_player_id)):
            if time_ms == lap.lap_time_ms:
                return number
        return None

    def _reset_observer_laps(self) -> None:
        self._observer_laps.clear()
        self._tyre_laps.clear()
        self._recent_times.clear()
        self._awaiting_time = None
        self._pit_stops = None

    def on_lap_closed(self, lap: LapRecord, sample: TelemetrySample | None) -> None:
        """``lap`` ended at ``sample``, the first one of the lap that follows.

        The fuel on board at a finish crossing is where the burn of one lap
        ends and that of the next begins; only a whole lap enters the mean
        (``LapRecord.complete``: the run to the first crossing does not).
        A new stint (a new session, another car viewed, a restart) starts
        the fuel estimate again.
        """
        self._close_observer_lap(lap)
        if lap.ends == NEW_STINT:
            self.fuel.reset()
            self._fuel_margin = None
            self._fuel_margin_hold_ms = None
        elif lap.ended_at_line and sample is not None:
            self.fuel.observe_lap(_fuel_pct(sample), complete=lap.complete)
            self._fuel_margin_hold_ms = int(sample.time_ms) + FUEL_MARGIN_HOLD_MS

    def on_lap_sealed(self, lap: LapRecord) -> None:
        """``lap`` is final: it is the new reference if it is the best so far.

        Only a complete lap can be one (``LapRecord.complete``): started
        and ended at the line, with the whole ruler covered and no hole.
        """
        self.lap_delta.end_lap(lap.index, lap.lap_time_ms, complete=lap.complete)
        self._tyre_trend.seal(lap.index, self._trend_number(lap))
        # IS_LAP can arrive after the crossing. Use its official time only.
        if lap.index == self._awaiting_time:
            self._awaiting_time = None
            if lap.lap_time_ms is not None and lap.lap_time_ms > 0:
                self._recent_times.append(lap.lap_time_ms)
            else:
                self._recent_times.clear()

    def _reset_lap(self) -> None:
        self.node_delta.reset_lap()
        if self.split_predictor is not None:
            self.split_predictor.reset_lap()

    # -- publishing -------------------------------------------------------

    def remove_stale_files(self) -> None:
        """Delete the snapshot an earlier capture left at ``live_file``.

        A reader would otherwise find the last moment of that capture
        there until this one has something to publish. The temporary
        files of a capture that was killed while writing go too.
        """
        if self.live_file is None:
            return
        leftovers = [self.live_file]
        with contextlib.suppress(OSError):
            leftovers += self.live_file.parent.glob(f"{self.live_file.name}.*.tmp")
        for path in leftovers:
            with contextlib.suppress(OSError):
                path.unlink()

    def publish(
        self,
        ctx: RaceContext | None,
        *,
        armed: bool,
        samples_count: int,
        now: float,
    ) -> bool:
        """Write a snapshot of the state now; return whether one was written.

        It is built from the newest sample if that one is fresh
        (:data:`SAMPLE_FRESH_S`), and without the values of the car
        otherwise: what InSim reports (track, standings, traffic) is
        published whether or not samples arrive.
        """
        if self.live_file is None:
            return False
        self._check_owner(ctx)
        sample = self._newest
        if sample is not None and now - self._newest_at > SAMPLE_FRESH_S:
            sample = None
        self._refresh_track(ctx.track if ctx is not None else None)
        return self._write(
            lambda: self.snapshot(sample, ctx, armed=armed, samples_count=samples_count, now=now)
        )

    def close(self, *, samples_count: int, now: float) -> bool:
        """The capture is over: write the last snapshot, which says so.

        It holds none of the values of the session: a reader that shows it
        shows nothing, at once, instead of the last moment of the capture.
        """
        if self._car_now is not None:
            self._car_now.clear()
            self._car_now.close()
            self._car_now = None
        if self.live_file is None:
            return False
        return self._write(
            lambda: live_publisher.build_snapshot(
                None, armed=False, samples_count=samples_count, monotonic_ts=now, ended=True
            )
        )

    def _write(self, build: Callable[[], dict[str, Any]]) -> bool:
        assert self.live_file is not None
        try:
            live_publisher.write_snapshot_atomic(self.live_file, build())
        except Exception as exc:
            if not self._write_failing:
                self._write_failing = True
                self.status.say(
                    f"live snapshot write failed: {type(exc).__name__}: {exc}", "live_write_failed"
                )
            return False
        self._write_failing = False
        return True

    def snapshot(
        self,
        sample: TelemetrySample | None,
        ctx: RaceContext | None,
        *,
        armed: bool,
        samples_count: int,
        now: float,
    ) -> dict[str, Any]:
        """The snapshot for ``sample``; also feeds the trackers with it.

        Without a sample (none is fresh) the values of the car, its lap
        clock and what is derived from them are left out.
        """
        self._check_owner(ctx)
        # InSim can switch cameras or restart a race before another UDP
        # sample arrives. Standings are current even when the pedals are not.
        if (
            sample is not None
            and sample.context is not None
            and ctx is not None
            and (
                _owner(sample.context) != self._bests_of
                # The same PLID and car can pass from AI or a remote
                # driver to the local player while the sample is queued.
                or sample.context.view_local_driver != ctx.viewing_local_driver
            )
        ):
            sample = None
        if sample is None:
            self._tyre_window.clear()
            _predicted, spb_ms = self._prediction(ctx, None)
            return live_publisher.build_snapshot(
                ctx,
                armed=armed,
                samples_count=samples_count,
                monotonic_ts=now,
                spb_ms=spb_ms,
                node_to_s_m=self._node_to_s_m,
                track_length_m=self._track_length_m,
                seam=self._seam,
                sector_book=self._sector_book,
                passages=self._passages,
            )
        lap_ms = self._current_lap_ms(sample, ctx, now)
        delta_ms, speed_delta = self._delta(sample, ctx, lap_ms)
        predicted_ms, spb_ms = self._prediction(ctx, lap_ms)
        fuel_pct = _fuel_pct(sample)
        values = self._sample_values(sample, ctx)
        self._take_tyre_window(values)
        return live_publisher.build_snapshot(
            ctx,
            armed=armed,
            samples_count=samples_count,
            current_lap_ms=lap_ms,
            monotonic_ts=now,
            delta_to_best_ms=delta_ms,
            predicted_lap_ms=predicted_ms,
            spb_ms=spb_ms,
            fuel_laps_remaining=self.fuel.laps_remaining(fuel_pct),
            fuel_margin_laps=self._fuel_margin_now(sample, ctx),
            fuel_burn_pct_per_lap=self.fuel.avg_burn_pct_per_lap if fuel_pct is not None else None,
            tyre_laps=self._tyre_summary(),
            tyre_trend=self._tyre_trend.summary(),
            pace_3_ms=(
                round(sum(self._recent_times) / 3)
                if len(self._recent_times) == 3 and self._awaiting_time is None
                else None
            ),
            speed_delta_ms_vs_best=speed_delta,
            node_to_s_m=self._node_to_s_m,
            track_length_m=self._track_length_m,
            seam=self._seam,
            sector_book=self._sector_book,
            passages=self._passages,
            **values,
        )

    def _fuel_margin_now(self, sample: TelemetrySample, ctx: RaceContext | None) -> float | None:
        """Laps of fuel over at the flag; ``None`` when it does not apply."""
        hold = self._fuel_margin_hold_ms
        if hold is not None and 0 <= hold - int(sample.time_ms) <= FUEL_MARGIN_HOLD_MS:
            return self._fuel_margin  # just past the line: InSim may not have counted the lap
        self._fuel_margin_hold_ms = None
        plid = ctx.view_player_id if ctx is not None else None
        self._fuel_margin = self.fuel.margin_laps(live_publisher.race_laps_to_go(ctx, plid))
        return self._fuel_margin

    def _refresh_track(self, track: str | None) -> None:
        """Load the node distances of ``track`` the first time it is seen."""
        if not track or track == self._track:
            return
        self._track = track
        self._node_to_s_m = []
        self._track_length_m = 0.0
        self._seam = live_publisher.FinishLineSeam()
        try:
            # The table is indexed by raw node id; the length is the real
            # lap length, closing segment included.
            table = load_node_distances(track)
        except Exception as exc:
            self.status.say(
                f"racing-line load failed for {track}: {type(exc).__name__}: {exc}",
                "racing_line_failed",
                track=track,
            )
            return
        if table is not None:
            self._node_to_s_m = list(table.s_m)
            self._track_length_m = table.lap_length_m

    def _current_lap_ms(
        self, sample: TelemetrySample, ctx: RaceContext | None, now: float
    ) -> int | None:
        """Time into the lap in progress, or ``None`` when it is not known."""
        if ctx is None or ctx.view_player_id is None:
            return None
        og = sample.outgauge
        if self._lap_start_og_ms is not None and og is not None:
            # LFS's clock is an unsigned 32-bit count of milliseconds.
            return int(og.time_ms - self._lap_start_og_ms) & 0xFFFFFFFF
        if self._lap_started_at is not None:
            return int((now - self._lap_started_at) * 1000.0)
        return None

    def _delta(
        self, sample: TelemetrySample, ctx: RaceContext | None, lap_ms: int | None
    ) -> tuple[int | None, float | None]:
        """Delta to the best lap and speed delta for ``sample``."""
        ruler = _ruler_m(sample)
        if ruler is None:
            return self._node_delta(ctx, lap_ms)
        if self._delta_lap is None:
            return None, None
        speed = _speed_ms(sample)
        return (
            self.lap_delta.delta_ms(self._delta_lap, ruler, sample.time_ms),
            self.lap_delta.speed_delta_ms(ruler, speed) if speed is not None else None,
        )

    def _node_delta(
        self, ctx: RaceContext | None, lap_ms: int | None
    ) -> tuple[int | None, float | None]:
        """The same from the path node of IS_MCI, for a capture without the ruler.

        LFS numbers the nodes from anywhere on the track and says which one
        is the finish line (IS_RST): without it there is no telling where a
        lap begins.
        """
        if lap_ms is None or ctx is None or ctx.last_mci is None or ctx.view_player_id is None:
            return None, None
        size, finish = ctx.num_nodes, ctx.finish_node
        if not size or finish is None or not 0 <= finish < size:
            return None, None
        plid = ctx.view_player_id
        car = next((c for c in ctx.last_mci.cars if c.player_id == plid), None)
        if car is None or not 0 <= car.node < size:
            return None, None
        node = (car.node - finish) % size
        speed = float(car.speed_ms)
        self.node_delta.record(node=node, elapsed_ms=lap_ms, speed_ms=speed)
        return (
            self.node_delta.delta_ms(node=node, elapsed_ms=lap_ms),
            self.node_delta.speed_delta_ms(node=node, speed_ms=speed),
        )

    def _check_owner(
        self, ctx: RaceContext | ContextSnapshot | None, live: RaceContext | None = None
    ) -> None:
        """Only keep telemetry and references for this car in this session."""
        if ctx is None:
            return
        owner = _owner(ctx)
        # A driver handover (IS_TOC) keeps the same PLID. The connection
        # belongs to the live player list, not the frozen sample context.
        if isinstance(ctx, RaceContext):
            live = ctx
        plid = owner[2]
        player = live.players.get(plid) if live is not None and plid is not None else None
        connection = player.connection_id if player is not None else None
        if owner == self._bests_of:
            if connection is None:
                return
            if self._driver_connection in (None, connection):
                self._driver_connection = connection
                return
        self._driver_connection = connection
        previous, self._bests_of = self._bests_of, owner
        if previous is None:
            return  # nothing was held for anybody else
        if previous[:2] != owner[:2]:  # the grid changed, not just the camera
            self._seam = live_publisher.FinishLineSeam()
        self._newest = None
        if self._car_now is not None:
            self._car_now.clear()
        self._tyre_window.clear()
        self._reset_observer_laps()
        self._tyre_trend.reset()
        self._lap_started_at = None
        self._lap_start_og_ms = None
        self.split_predictor = None
        self.lap_delta = LapDeltaTracker()
        self.node_delta = NodeDeltaTracker()
        self._delta_lap = None
        self.fuel.reset()
        self._fuel_margin = None
        self._fuel_margin_hold_ms = None

    def _predictor_for(self, ctx: RaceContext) -> SplitPredictor | None:
        """The predictor of the viewed car on this track, or ``None``.

        The number of splits is a fact of the track configuration, which
        LFS tells in IS_RST (asked for at connect). While it is not known
        there is no predictor: one built for the wrong number of splits
        never gives a sum of best segments.
        """
        self._check_owner(ctx)
        n_splits = ctx.num_splits
        if n_splits is None:
            return self.split_predictor
        if self.split_predictor is None or self.split_predictor.n_splits != n_splits:
            self.split_predictor = SplitPredictor(n_splits=n_splits)
        return self.split_predictor

    def _observe_lap_time(self, ctx: RaceContext | None, lap_ms: int) -> None:
        """The viewed car completed a lap in ``lap_ms``: tell the predictor.

        The splits of that lap are taken from the context once more, so
        that the last segment gets its time even if no snapshot was built
        between the last split and the line.
        """
        if ctx is None or ctx.view_player_id is None:
            return
        predictor = self._predictor_for(ctx)
        if predictor is None:
            return
        laps = ctx.split_times_ms.get(ctx.view_player_id)
        if laps:
            for index, split_ms in sorted(laps[-1].items()):
                predictor.observe_split(index, split_ms)
        predictor.observe_lap(lap_ms)

    def _prediction(
        self, ctx: RaceContext | None, lap_ms: int | None
    ) -> tuple[int | None, int | None]:
        """Predicted lap time and sum of best segments, from the IS_SPX seen.

        Only the splits of the lap in progress are fed
        (``RaceContext.current_lap_splits``): ``last_split_ms`` still holds
        those of the lap before, which are not splits of this one.
        """
        if ctx is None or ctx.view_player_id is None:
            return None, None
        predictor = self._predictor_for(ctx)
        if predictor is None:
            return None, None
        for index, split_ms in sorted(ctx.current_lap_splits(ctx.view_player_id).items()):
            predictor.observe_split(index, split_ms)
        predicted = predictor.predicted_lap_ms(elapsed_ms=lap_ms) if lap_ms is not None else None
        return predicted, predictor.spb_ms()

    @staticmethod
    def _of_the_viewed_car(sample: TelemetrySample, ctx: RaceContext | None) -> bool:
        """Is ``sample`` surely of the car on show?

        A UDP packet from the previous car may arrive after an InSim camera
        switch or a garage jump. Normal pit stops keep the car. The OutGauge
        packet identifies the owner of the paired OutSim one, which carries
        no player ID.
        """
        og = sample.outgauge
        if og is None:
            return False
        if ctx is None:
            return sample.context is None and sample.race_context is None
        return (
            og.player_id > 0
            and og.player_id == ctx.view_player_id
            and og.player_id not in ctx.tele_pits
        )

    @staticmethod
    def _car_values(sample: TelemetrySample, ctx: RaceContext | None) -> dict[str, Any]:
        """What moves of the car in ``sample``, for :func:`.live_publisher.car_values`."""
        og, os2, body = sample.outgauge, sample.outsim2, sample.outsim
        values: dict[str, Any] = {"last_sample_speed_ms": _speed_ms(sample)}
        if og is not None:
            values.update(last_sample_rpm=og.rpm, last_sample_gear=og.gear)
            if LiveFeed._of_the_viewed_car(sample, ctx):
                values.update(
                    last_sample_throttle=og.throttle,
                    last_sample_brake=og.brake,
                    last_sample_clutch=og.clutch,
                    last_sample_steer_rad=os2.input_steer if os2 is not None else None,
                )
                if body is not None:
                    values["last_sample_pose"] = {
                        "x": body.pos[0],
                        "y": body.pos[1],
                        "heading_rad": body.heading,
                        "vx_ms": body.vel[0],
                        "vy_ms": body.vel[1],
                        "yaw_rate": body.ang_vel[2],
                    }
        if body is not None:
            # OutSim gives the acceleration in world axes: the G-meter wants
            # it along the car and to its right, whatever way the car points.
            ax, ay, _az = body.accel
            lon, lat = world_to_car(ax, ay, body.heading)
            values.update(
                last_sample_accel_lat_ms2=float(lat), last_sample_accel_lon_ms2=float(lon)
            )
        return values

    @staticmethod
    def _sample_values(sample: TelemetrySample, ctx: RaceContext | None) -> dict[str, Any]:
        """The ``last_sample_*`` arguments of the snapshot for ``sample``."""
        og, os2 = sample.outgauge, sample.outsim2
        values = LiveFeed._car_values(sample, ctx)
        if og is not None:
            values["last_sample_fuel_pct"] = og.fuel * 100.0
            if LiveFeed._of_the_viewed_car(sample, ctx):
                values.update(
                    last_sample_pit_limiter=bool(og.show_lights & DL_PITSPEED),
                    last_sample_show_lights=og.show_lights,
                )
        if os2 is not None and os2.wheels:
            values.update(LiveFeed._wheel_values(os2.wheels))
        return values

    @staticmethod
    def _wheel_values(wheels: list[Any]) -> dict[str, Any]:
        return {
            "last_sample_tyres": [
                {
                    "corner": corner,
                    "temp_c": float(w.air_temp_c),
                    "slip_frac": float(w.slip_fraction),
                    "slip_ratio": float(w.slip_ratio),
                    "load_n": float(w.vertical_load_n),
                    "tan_slip": float(w.tan_slip_angle),
                    "fx_n": float(w.x_force_n),
                    "fy_n": float(w.y_force_n),
                    "touching": bool(w.touching),
                }
                for corner, w in zip(WHEEL_ORDER, wheels, strict=True)
            ],
        }
