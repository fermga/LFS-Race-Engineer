"""Command-line interface for lfs-telemetry.

Subcommands:
    capture          Listen to LFS UDP and write a CSV stint capture.
    calibrate        Auto-measure car mass + weight distribution from rest.
    reslice          Re-slice an aggregate capture CSV into per-lap CSVs.
    raf-import       Convert an LFS RAF replay file into per-lap CSVs.

Exit codes (the same for every subcommand; see :mod:`._common`):

    0    done
    1    it ended on an error (what could be written was written)
    2    the options cannot be used
    3    ``capture``: the time limit passed and not a sample was recorded
    130  interrupted with Ctrl+C (``capture`` stops cleanly instead: 0)
"""

from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path

from ._common import (
    EXIT_INTERRUPTED,
    _add_lfs_flags,
    _ResilientTextStream,
    protected_std_streams,
    stop_signals,
)
from .calibrate import _cmd_calibrate
from .capture import _cmd_capture
from .raf_import import _cmd_raf_import
from .reslice import _cmd_reslice

__all__ = ["_ResilientTextStream", "main"]


def main(argv: list[str] | None = None) -> int:
    """Run the command line ``argv`` (default: the process's); return the exit code."""
    # In every mode, not only in the packaged executable: the program that
    # started the command may close its end of the pipe at any moment.
    with protected_std_streams():
        return _main(argv)


def _main(argv: list[str] | None) -> int:
    parser = argparse.ArgumentParser(prog="lfs-telemetry")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_cap = sub.add_parser("capture", help="record LFS UDP telemetry to CSV")
    p_cap.add_argument("output", type=Path, help="output CSV path")
    _add_lfs_flags(p_cap)
    p_cap.add_argument(
        "--seconds", type=float, default=0.0, help="stop after N seconds (0 = no time limit)"
    )
    p_cap.add_argument(
        "--laps",
        type=int,
        default=0,
        help="stop after N completed flying laps (0 = no lap limit). "
        "Requires --insim-host. The lap that's already in progress when "
        "capture starts is skipped (treated as out-lap).",
    )
    p_cap.add_argument(
        "--warmup-laps",
        type=int,
        default=0,
        help="extra full laps to discard at the start (in addition to the "
        "in-progress out-lap). Useful for tyre warm-up.",
    )
    p_cap.add_argument(
        "--trim-out-lap",
        action="store_true",
        default=False,
        help="discard samples taken before the first lap completion. "
        "OFF by default: the out-lap is kept so the user decides "
        "later which data to use.",
    )
    p_cap.add_argument(
        "--per-lap",
        action="store_true",
        help="also write one CSV per lap next to the aggregate output. "
        "Files are tagged with capture timestamp + car + track to avoid "
        "overwriting earlier sessions, e.g. "
        "stint_20260514-153012_FBM_BL1_lap01.csv. "
        "Laps are cut where the car crosses the finish line (the track "
        "ruler of OutSim); with --insim-host each lap also carries the "
        "time LFS gave it.",
    )
    p_cap.add_argument(
        "--no-aggregate", action="store_true", help="with --per-lap, skip writing the combined CSV."
    )
    p_cap.add_argument(
        "--include-out-lap",
        action="store_true",
        help="with --per-lap, also write the out-lap (from capture start "
        "to first start/finish crossing) as _lap00.csv. Disables "
        "--warmup-laps so every completed lap is preserved.",
    )
    p_cap.add_argument(
        "--wait-on-track",
        action="store_true",
        help="keep retrying the InSim TCP connection until LFS is up, "
        "and discard incoming samples until the car actually starts "
        "moving (>3 m/s) so the recording is aligned with race "
        "start / pit exit. Implied by --include-out-lap.",
    )
    p_cap.add_argument(
        "--debug-insim",
        action="store_true",
        help="log every InSim packet (state, lap, npl, mci...) to stderr "
        "and emit a heartbeat with current RaceContext every 5 s.",
    )
    p_cap.add_argument(
        "--stop-file",
        type=Path,
        default=None,
        help="path to a sentinel file; when it appears, capture stops "
        "cleanly (used by the Studio Capture tab to stop the "
        "child process when the parent has no console).",
    )
    p_cap.add_argument(
        "--status-events",
        action="store_true",
        help="write one line of JSON per status event (connected, armed, "
        "lap written, stopped...) to standard output, for a program that "
        "supervises the capture (the Studio Capture tab). The text on "
        "standard error stays as it is.",
    )
    p_cap.add_argument(
        "--live-file",
        type=Path,
        default=None,
        help="path to a JSON snapshot file refreshed at ~10 Hz with "
        "the current race state (position, lap times, delta vs "
        "best, fuel, traffic, radar). Consumed by the Studio "
        "Live tab to drive the in-game-style overlay. Implies "
        "InSim MCI subscription.",
    )
    p_cap.add_argument(
        "--no-csv",
        action="store_true",
        help="overlay-only mode: connect to LFS and refresh the live "
        "snapshot (requires --live-file), but do NOT buffer "
        "samples in memory and do NOT write any per-lap or "
        "aggregate CSV at the end. Useful when the user only "
        "wants the in-game overlay without recording telemetry.",
    )

    p_cal = sub.add_parser(
        "calibrate", help="auto-measure car mass + weight distribution from rest telemetry"
    )
    _add_lfs_flags(p_cal)
    p_cal.add_argument(
        "--timeout",
        type=float,
        default=120.0,
        help="give up if no rest window detected in N seconds",
    )
    p_cal.add_argument(
        "--store",
        type=Path,
        default=None,
        help="another cars.json to read and write (default: cars.json in the user data folder)",
    )
    p_cal.add_argument(
        "--show",
        action="store_true",
        help="print the cars of the store, with every value in use and where it comes from, and exit",
    )

    p_res = sub.add_parser(
        "reslice",
        help="cut a session CSV into per-lap CSVs, with the same rule and the "
        "same lap numbers as a live capture (finish crossings on the track "
        "ruler, lap times from the recorded IS_LAP).",
    )
    p_res.add_argument("input", type=Path, help="session CSV produced by `lfs-telemetry capture`")
    p_res.add_argument(
        "--out-dir", type=Path, default=None, help="output directory (default: same as input)"
    )
    p_res.add_argument("--stem", default=None, help="filename stem (default: input filename stem)")
    p_res.add_argument("--suffix", default=".csv", help="output suffix (default: .csv)")
    p_res.add_argument(
        "--session-tag", default="", help="optional tag inserted between stem and lapNN"
    )
    p_res.add_argument(
        "--include-out-lap",
        action="store_true",
        help="also write the pieces that are not complete laps: the run to "
        "the first finish crossing (_lap00) and the lap cut by the end of "
        "the capture, as `capture --include-out-lap` does.",
    )

    p_raf = sub.add_parser(
        "raf-import",
        help="convert an LFS RAF (Replay Analyser File) v2, which holds one "
        "lap, into a lap CSV in the app's standard schema, so it can be "
        "loaded by the Studio for cross-driver comparison.",
    )
    p_raf.add_argument("input", type=Path, help=".raf file produced by LFS")
    p_raf.add_argument(
        "--out-dir",
        type=Path,
        default=None,
        help="output directory (default: <input>_raf_laps next to the file)",
    )
    p_raf.add_argument(
        "--keep-outlap",
        action="store_true",
        help="also convert a file that stops before the end of the lap",
    )
    p_raf.add_argument(
        "--min-samples",
        type=int,
        default=100,
        help="write nothing when the CSV would have fewer samples than this (default 100)",
    )
    p_raf.add_argument(
        "--full-rate",
        action="store_true",
        help="keep every sample of the file (1000 per second with LFS 0.8) "
        "instead of 100 per second, the rate of a native capture",
    )
    p_raf.add_argument(
        "--inspect",
        type=int,
        default=0,
        metavar="N",
        help="diagnostic: parse but do NOT write CSVs; "
        "dump the header and the first N decoded "
        "data blocks to stdout (use 5-10 to debug "
        "a RAF that produces wrong telemetry)",
    )

    args = parser.parse_args(argv)

    if args.cmd == "capture":
        # Ctrl+C, Ctrl+Break and a termination request stop the capture
        # cleanly: its loop is told to end and its files are closed. (On
        # Windows, Python does not turn Ctrl+Break into anything by
        # itself: the process would just die.) Only this command has a
        # loop that listens; the others keep Python's own Ctrl+C.
        with stop_signals():
            return asyncio.run(_cmd_capture(args))
    try:
        if args.cmd == "calibrate":
            return asyncio.run(_cmd_calibrate(args))
        if args.cmd == "reslice":
            return _cmd_reslice(args)
        if args.cmd == "raf-import":
            return _cmd_raf_import(args)
    except KeyboardInterrupt:
        print(f"[{args.cmd}] interrupted", file=sys.stderr)
        return EXIT_INTERRUPTED
    parser.error(f"unknown command: {args.cmd}")
    return 2


if __name__ == "__main__":
    sys.exit(main())
