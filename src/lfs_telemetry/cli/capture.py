"""``lfs-telemetry capture`` subcommand.

The command opens the connections to LFS and hands the samples to a
:class:`~lfs_telemetry.capture.CaptureSession`, which holds everything a
capture does with them.

How it ends, and with which exit code:

* a stop that was asked for (Ctrl+C, the stop file, the lap limit, the
  time limit once something was recorded): the files are closed, 0;
* an error (a UDP port that is taken, InSim refusing the connection, a
  failure while it ran): what was captured is still written, then 1;
* options that cannot be used: 2, nothing is started;
* the time limit passed and not a sample was recorded (LFS is not
  running, or not sending): 3.

The time limit, the stop file and the live snapshot do not depend on
samples arriving: each runs on a clock of its own from the start of the
command.
"""

from __future__ import annotations

import argparse
import asyncio
import contextlib
import logging
import sys
from dataclasses import dataclass
from pathlib import Path

from ..capture import CaptureOptions, CaptureSession, StatusReporter
from ..capture.live_feed import PUBLISH_INTERVAL_S
from ..telemetry.live import LiveTelemetry
from ..telemetry.protocol.packets_outsim import OSO_DISTANCE
from . import _state
from ._common import EXIT_FAILED, EXIT_NO_DATA, EXIT_OK, EXIT_USAGE, udp_port_error

#: Seconds between two looks at the stop file.
STOP_FILE_POLL_S = 0.25
#: How long after the cars are at their places a snapshot is written, seconds: LFS
#: sends them with its next picture.
JUST_AFTER_S = 0.02


def _enable_insim_log() -> None:
    logging.basicConfig(level=logging.INFO, format="[insim-log] %(message)s")
    logging.getLogger("lfs_telemetry.telemetry.protocol.insim").setLevel(logging.DEBUG)


@dataclass(frozen=True, slots=True)
class _Asked:
    """The options the rules below look at."""

    seconds: float
    laps: int
    warmup: int
    per_lap: bool
    lap_stem: bool
    lap_folders: bool
    trim: bool
    include_out_lap: bool
    no_aggregate: bool
    no_csv: bool
    live_file: bool
    insim: bool
    ruler: bool

    @classmethod
    def of(cls, args: argparse.Namespace) -> _Asked:
        return cls(
            seconds=float(args.seconds),
            laps=int(args.laps),
            warmup=int(getattr(args, "warmup_laps", 0) or 0),
            per_lap=bool(args.per_lap),
            lap_stem=bool(getattr(args, "lap_stem", None)),
            lap_folders=bool(getattr(args, "lap_folders", False)),
            trim=bool(getattr(args, "trim_out_lap", False)),
            include_out_lap=bool(getattr(args, "include_out_lap", False)),
            no_aggregate=bool(getattr(args, "no_aggregate", False)),
            no_csv=bool(getattr(args, "no_csv", False)),
            live_file=getattr(args, "live_file", None) is not None,
            insim=bool(args.insim_host),
            ruler=bool(int(args.outsim_opts) & OSO_DISTANCE),
        )

    @property
    def discards(self) -> str:
        """The option that discards the start of the capture, if one was given."""
        if self.warmup > 0:
            return "--warmup-laps"
        return "--trim-out-lap" if self.trim else ""


def _negative_limit(asked: _Asked) -> str | None:
    limits = (("--seconds", asked.seconds), ("--laps", asked.laps), ("--warmup-laps", asked.warmup))
    for name, value in limits:
        if value < 0:
            return f"{name} cannot be negative"
    return None


def _overlay_only(asked: _Asked) -> str | None:
    if not asked.no_csv:
        return None
    if not asked.live_file:
        return "--no-csv writes no file at all, so it needs --live-file: there would be nothing"
    about_files = {
        "--per-lap": asked.per_lap,
        "--lap-stem": asked.lap_stem,
        "--lap-folders": asked.lap_folders,
        "--no-aggregate": asked.no_aggregate,
        "--include-out-lap": asked.include_out_lap,
        "--trim-out-lap": asked.trim,
        "--warmup-laps": asked.warmup > 0,
    }
    given = [name for name, used in about_files.items() if used]
    if given:
        return f"--no-csv writes no file, and {', '.join(given)} is about the files to write"
    return None


def _lap_files(asked: _Asked) -> str | None:
    if asked.per_lap:
        return None
    if asked.lap_stem:
        return "--lap-stem needs --per-lap"
    if asked.lap_folders:
        return "--lap-folders needs --per-lap: it says where the lap files go"
    if asked.no_aggregate:
        return "--no-aggregate needs --per-lap: without the session file nothing would be written"
    if asked.include_out_lap:
        return "--include-out-lap needs --per-lap: it says which lap files are written"
    return None


def _discarded_start(asked: _Asked) -> str | None:
    discards = asked.discards
    if not discards:
        return None
    if asked.include_out_lap:
        return (
            f"--include-out-lap keeps every piece that is driven and {discards} discards the "
            "first ones: use one or the other"
        )
    if not (asked.per_lap or asked.laps > 0):
        return f"{discards} only acts on a capture that follows the laps: add --per-lap or --laps"
    return None


def _lap_limit(asked: _Asked) -> str | None:
    if asked.insim or asked.ruler:
        return None
    # Without InSim the laps are counted where the track ruler of OutSim
    # wraps; without the ruler either, nothing tells a lap.
    how = (
        "give --insim-host, or have the distance block in --outsim-opts "
        f"(0x{OSO_DISTANCE:x}; the default 1ff has it)"
    )
    if asked.laps > 0:
        return f"--laps needs to know where a lap ends: {how}"
    if asked.per_lap and asked.no_aggregate and not asked.include_out_lap:
        # The whole drive would be one piece that is not a lap, and such a
        # piece is removed when the capture ends.
        return (
            "--per-lap --no-aggregate needs to know where a lap ends, or it would write "
            f"nothing: {how}"
        )
    return None


_RULES = (_negative_limit, _overlay_only, _lap_files, _discarded_start, _lap_limit)


def check_arguments(args: argparse.Namespace) -> str | None:
    """Why the capture cannot start with these options, or ``None``.

    Every option that would be ignored in silence, and every pair that
    contradicts itself, is refused with the reason: the command does what
    its help says, or it does not start. The command line reports the
    problem as a usage error (exit code 2).
    """
    asked = _Asked.of(args)
    for rule in _RULES:
        problem = rule(asked)
        if problem is not None:
            return problem
    return udp_port_error(args)


def _announce(args: argparse.Namespace, options: CaptureOptions, status: StatusReporter) -> None:
    """Say what the capture is going to do."""
    if options.seconds <= 0 and not options.use_laps:
        status.say(
            "no stop condition — capturing until Ctrl-C. "
            "Use --seconds N or --laps N to set a limit.",
            "no_stop_condition",
        )
    status.say(
        f"OutSim={args.outsim_port}, OutGauge={args.outgauge_port}, "
        f"OutSimOpts=0x{args.outsim_opts:x}, "
        f"InSim={args.insim_host or 'off'}:{args.insim_port}. "
        f"laps={options.laps or 'off'} seconds={args.seconds or 'off'} "
        f"per-lap={'on' if options.per_lap else 'off'}.",
        "starting",
    )


async def _watch_stop_file(path: Path, target: asyncio.Task | None, status: StatusReporter) -> None:
    """Stop the capture when the file ``path`` appears.

    The capture task is cancelled, so that it stops whatever it is waiting
    for: LFS to accept the InSim connection, the car to move, samples that
    do not come. The command then writes its files as usual. The watch
    starts with the command, before anything else that can take time.
    """
    while not _state.STOP_REQUESTED:
        try:
            found = path.exists()  # noqa: ASYNC240 — a cheap stat in a polling loop
        except OSError:
            found = False
        if found:
            _state.STOP_REQUESTED = True
            status.say(f"stop-file detected: {path}", "stop_file")
            if target is not None and not target.done():
                target.cancel()
            return
        await asyncio.sleep(STOP_FILE_POLL_S)


class _InSimWatch:
    """Reports when the InSim connection comes up and when it drops."""

    def __init__(self, status: StatusReporter) -> None:
        self.status = status
        self._connected = False

    def look(self, live: LiveTelemetry) -> None:
        context = live.race_context
        connected = bool(context is not None and context.connected)
        if connected == self._connected:
            return
        self._connected = connected
        if connected:
            self.status.say("InSim connected", "insim_connected")
        else:
            self.status.say("InSim connection lost; the capture goes on", "insim_lost")


class _Ending:
    """Why the capture task was cancelled, when it was not the user."""

    def __init__(self, task: asyncio.Task[int] | None) -> None:
        self._task = task
        self.time_is_up = False

    def at_the_time_limit(self) -> None:
        if self.time_is_up:
            return
        self.time_is_up = True
        if self._task is not None and not self._task.done():
            self._task.cancel()


def _next_snapshot(due: float, now: float, cars_at: float | None) -> float:
    """When to write the snapshot after the one that was *due* and is written *now*.

    InSim gives the places of the cars, last of *cars_at*, as often as a
    snapshot is written but on a clock of its own. Written once they are sure
    to have come, a snapshot tells them fresh, and not up to an interval late.
    """
    if cars_at is not None:
        fresh = cars_at + PUBLISH_INTERVAL_S + JUST_AFTER_S
        if now < fresh <= now + PUBLISH_INTERVAL_S + JUST_AFTER_S:
            return fresh
    return due + PUBLISH_INTERVAL_S


async def _keep_house(
    session: CaptureSession, live: LiveTelemetry, insim: _InSimWatch, ending: _Ending
) -> None:
    """What the command does ten times a second, whatever else happens.

    It runs from the start of the command to its end, on its own clock:
    while the capture waits for LFS, while it waits for the car to move,
    and while no samples arrive (the garage, a pause). It writes the live
    snapshot (when the capture has a live file), reports the state of the
    InSim connection and ends the capture at its time limit. ``live``
    gives the InSim context as soon as there is one.
    """
    loop = asyncio.get_running_loop()
    due = loop.time()
    complained = False
    while True:
        if not session.reached_time_limit and session.time_is_up(loop.time()):
            # ``--seconds`` used to be looked at when a sample arrived:
            # with LFS silent the capture never ended.
            ending.at_the_time_limit()
        try:
            insim.look(live)
            if session.options.live_file is not None:
                session.publish(live.race_context, now=loop.time())
        except Exception as exc:
            # The time limit runs on this timer: nothing here may end it.
            if not complained:
                complained = True
                session.status.say(f"live snapshot failed: {type(exc).__name__}: {exc}")
        ctx, now = live.race_context, loop.time()
        due = _next_snapshot(due, now, ctx.cars_seen_at if ctx is not None else None)
        delay = due - now
        if delay < 0.0:  # the loop was held up: do not make up for it in a burst
            due, delay = now, 0.0
        if ctx is None or session.options.live_file is None or delay <= 0:
            await asyncio.sleep(delay)
            continue
        # The snapshot above already includes all events received up to
        # this point. Only new warnings should interrupt the next 100 ms.
        ctx.alert_changed.clear()
        try:
            async with asyncio.timeout(delay):
                await ctx.alert_changed.wait()
        except TimeoutError:
            continue
        due = loop.time()


async def _end_task(task: asyncio.Task[None] | None) -> None:
    """Cancel a helper task of the command and wait until it is gone."""
    if task is None:
        return
    task.cancel()
    with contextlib.suppress(asyncio.CancelledError, Exception):
        await task


async def _finish(session: CaptureSession) -> None:
    """Let the session write what is left, without holding the loop.

    The session waits for its writer thread, so it runs in a thread itself.
    A second stop request while it works (Stop pressed twice, Ctrl+C again)
    cancels this task again: the files are closed all the same.
    """
    closing = asyncio.ensure_future(asyncio.to_thread(session.finish))
    while not closing.done():
        try:
            await asyncio.shield(closing)
        except asyncio.CancelledError:
            continue


async def _cmd_capture(args: argparse.Namespace) -> int:
    # A stop asked of an earlier capture in this process is not for this one.
    _state.STOP_REQUESTED = False
    loop = asyncio.get_running_loop()
    _state.CAPTURE_LOOP = loop
    _state.CAPTURE_TASK = asyncio.current_task()
    try:
        return await _capture(args, loop)
    finally:
        _state.CAPTURE_LOOP = None
        _state.CAPTURE_TASK = None


def _listener(args: argparse.Namespace, options: CaptureOptions) -> LiveTelemetry:
    """The connections to LFS the options ask for (nothing is opened yet)."""
    return LiveTelemetry(
        args.outsim_port,
        args.outgauge_port,
        bind_host=getattr(args, "bind_host", None),
        outsim_opts=args.outsim_opts,
        insim_host=args.insim_host,
        insim_port=args.insim_port,
        insim_admin_password=args.insim_admin,
        insim_connect_retry_interval_s=2.0 if options.wait_on_track else 0.0,
        # IS_MCI feeds the traffic and radar of the live overlay and is
        # cheap. It comes as often as a snapshot is written.
        insim_request_mci=True,
        insim_mci_interval_ms=round(PUBLISH_INTERVAL_S * 1000),
        forward_outsim=getattr(args, "forward_outsim", None) or (),
        forward_outgauge=getattr(args, "forward_outgauge", None) or (),
    )


async def _capture(args: argparse.Namespace, loop: asyncio.AbstractEventLoop) -> int:
    # The event channel: one JSON line per event on standard output, for
    # the program that started the capture (see capture.status).
    status = StatusReporter(events=sys.stdout if getattr(args, "status_events", False) else None)
    options = CaptureOptions.from_args(args)
    if args.debug_insim:
        _enable_insim_log()
    # The command line has refused these already; a program that builds
    # the options itself is told the same way.
    problem = check_arguments(args)
    if problem is not None:
        status.say(problem, "bad_arguments")
        return EXIT_USAGE
    _announce(args, options, status)

    session = CaptureSession(options, status=status)
    # The time limit counts from here (or, for a capture that waits for
    # the car, from the moment it moves), not from the first sample.
    session.begin(loop.time())
    # What an earlier capture left in the live file is not the state of
    # this one: a reader must not show it while this capture starts.
    session.live_feed.remove_stale_files()
    try:
        live = _listener(args, options)
    except ValueError as exc:  # options the listener cannot work with
        status.say(str(exc), "bad_arguments")
        return EXIT_USAGE
    ending = _Ending(_state.CAPTURE_TASK)
    housekeeper = asyncio.create_task(_keep_house(session, live, _InSimWatch(status), ending))
    # Watched from here, not from the moment LFS answers: a capture that
    # waits for LFS (for ever, if LFS is not running) must still obey Stop.
    stop_watcher: asyncio.Task[None] | None = None
    stop_file = getattr(args, "stop_file", None)
    if stop_file is not None:
        stop_watcher = asyncio.create_task(_watch_stop_file(stop_file, _state.CAPTURE_TASK, status))
    try:
        if args.insim_host:
            status.say(
                f"waiting for LFS InSim on {args.insim_host}:{args.insim_port}",
                "insim_waiting",
                host=args.insim_host,
                port=args.insim_port,
            )
        async with live:
            if options.wait_on_track:
                status.say(
                    "InSim ready. Waiting for car to start "
                    "moving (race start / pit exit) before recording...",
                    "insim_ready",
                )
            await session.run(live, stop_requested=lambda: _state.STOP_REQUESTED)
    except KeyboardInterrupt:
        status.say("stopped by user", "stopped")
    except asyncio.CancelledError:
        if ending.time_is_up and not _state.STOP_REQUESTED:
            _say_time_is_up(session, status)
        else:
            status.say("stopped by user (cancelled)", "stopped")
    except Exception as exc:
        # A port that is taken, a network error...: say so and go on to
        # write what was captured. Four laps must not be lost because the
        # fifth was interrupted. The exit code tells that it went wrong.
        status.say(f"aborted: {type(exc).__name__}: {exc}", "aborted", error=type(exc).__name__)
    except BaseException:
        # The interpreter is going down (SystemExit, a closed coroutine):
        # nothing can be awaited any more, but the files can be closed.
        session.finish()
        raise
    finally:
        await _end_task(stop_watcher)
        # The session writes the last snapshot itself, when its files are
        # closed: nothing else may write the live file from here on.
        await _end_task(housekeeper)

    await _finish(session)
    return _report_end(session, status, _exit_code(session, status))


def _say_time_is_up(session: CaptureSession, status: StatusReporter) -> None:
    seconds = session.options.seconds
    status.say(f"time limit of {seconds:g} s reached", "time_limit", seconds=seconds)


def _exit_code(session: CaptureSession, status: StatusReporter) -> int:
    """The exit code of a capture that has closed its files."""
    if status.failed:
        return EXIT_FAILED
    if session.reached_time_limit and session.samples_seen == 0:
        # Asked to capture for so long, and there is nothing: whoever
        # started it (a script, Studio) must be able to tell.
        status.say(
            "the time limit passed and no telemetry was received: is LFS running, with the "
            "car on track, and sending OutSim and OutGauge to these ports?",
            "no_data",
        )
        return EXIT_NO_DATA
    return EXIT_OK


def _report_end(session: CaptureSession, status: StatusReporter, exit_code: int) -> int:
    """Say the last word of the capture; return ``exit_code``."""
    status.say(
        f"capture finished: {session.samples_seen} samples, "
        f"{session.completed_laps} complete lap(s) (exit code {exit_code})",
        "finished",
        exit_code=exit_code,
        samples=session.samples_seen,
        laps=session.completed_laps,
    )
    return exit_code
