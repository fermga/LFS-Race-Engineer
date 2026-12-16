"""``lfs-telemetry capture`` subcommand.

The command opens the connections to LFS and hands the samples to a
:class:`~lfs_telemetry.capture.CaptureSession`, which holds everything a
capture does with them.
"""

from __future__ import annotations

import argparse
import asyncio
import contextlib
import logging
import sys
from pathlib import Path

from ..capture import CaptureOptions, CaptureSession, StatusReporter
from ..capture.live_feed import PUBLISH_INTERVAL_S
from ..telemetry.live import LiveTelemetry
from . import _state

#: Seconds between two looks at the stop file.
STOP_FILE_POLL_S = 0.25


def _enable_insim_log() -> None:
    logging.basicConfig(level=logging.INFO, format="[insim-log] %(message)s")
    logging.getLogger("lfs_telemetry.telemetry.protocol.insim").setLevel(logging.INFO)


def _check_arguments(args: argparse.Namespace, options: CaptureOptions) -> str | None:
    """Why the capture cannot start with these options, or ``None``."""
    if options.use_laps and not args.insim_host:
        return "--laps requires --insim-host (need IS_LAP packets)"
    # --per-lap works without InSim: the laps are then cut where the track
    # ruler of OutSim wraps, and have no official time.
    return None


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


async def _keep_house(session: CaptureSession, live: LiveTelemetry, insim: _InSimWatch) -> None:
    """What the command does ten times a second, whatever else happens.

    It runs from the start of the command to its end, on its own clock:
    while the capture waits for LFS, while it waits for the car to move,
    and while no samples arrive (the garage, a pause). It writes the live
    snapshot (when the capture has a live file) and reports the state of
    the InSim connection. ``live`` gives the InSim context as soon as
    there is one.
    """
    loop = asyncio.get_running_loop()
    due = loop.time()
    while True:
        insim.look(live)
        if session.options.live_file is not None:
            session.publish(live.race_context, now=loop.time())
        due += PUBLISH_INTERVAL_S
        delay = due - loop.time()
        if delay < 0.0:  # the loop was held up: do not make up for it in a burst
            due, delay = loop.time(), 0.0
        await asyncio.sleep(delay)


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
    _state.CAPTURE_LOOP = asyncio.get_running_loop()
    _state.CAPTURE_TASK = asyncio.current_task()
    # The event channel: one JSON line per event on standard output, for
    # the program that started the capture (see capture.status).
    status = StatusReporter(events=sys.stdout if getattr(args, "status_events", False) else None)
    options = CaptureOptions.from_args(args)
    if options.warmup_overridden:
        status.say(
            "--include-out-lap overrides --warmup-laps; every completed lap will be kept.",
            "warmup_overridden",
        )
    if args.debug_insim:
        _enable_insim_log()
    problem = _check_arguments(args, options)
    if problem is not None:
        status.say(problem, "bad_arguments")
        return 2
    _announce(args, options, status)

    session = CaptureSession(options, status=status)
    # What an earlier capture left in the live file is not the state of
    # this one: a reader must not show it while this capture starts.
    session.live_feed.remove_stale_files()
    try:
        live = LiveTelemetry(
            args.outsim_port,
            args.outgauge_port,
            bind_host=getattr(args, "bind_host", None),
            outsim_opts=args.outsim_opts,
            insim_host=args.insim_host,
            insim_port=args.insim_port,
            insim_admin_password=args.insim_admin,
            insim_connect_retry_interval_s=2.0 if options.wait_on_track else 0.0,
            # IS_MCI feeds the traffic and radar of the live overlay and is
            # cheap (one packet per 100 ms).
            insim_request_mci=True,
            insim_mci_interval_ms=100,
        )
    except ValueError as exc:  # options the listener cannot work with
        status.say(str(exc), "bad_arguments")
        return 2
    housekeeper = asyncio.create_task(_keep_house(session, live, _InSimWatch(status)))
    # Watched from here, not from the moment LFS answers: a capture that
    # waits for LFS (for ever, if LFS is not running) must still obey Stop.
    stop_watcher: asyncio.Task[None] | None = None
    stop_file = getattr(args, "stop_file", None)
    if stop_file is not None:
        stop_watcher = asyncio.create_task(
            _watch_stop_file(stop_file, asyncio.current_task(), status)
        )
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
        status.say("stopped by user (cancelled)", "stopped")
    except BaseException as exc:
        # Anything else (a network error...): say so and go on to write
        # what was captured. Four laps must not be lost because the fifth
        # was interrupted.
        status.say(f"aborted: {type(exc).__name__}: {exc}", "aborted")
    finally:
        await _end_task(stop_watcher)
        # The session writes the last snapshot itself, when its files are
        # closed: nothing else may write the live file from here on.
        await _end_task(housekeeper)

    await _finish(session)
    return _report_end(session, status, 0)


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
