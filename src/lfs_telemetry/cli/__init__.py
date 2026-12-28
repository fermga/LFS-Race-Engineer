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

The parser is the reference for what the commands accept:
:func:`build_parser` makes it, and :func:`option_table` writes the options
of a command as the Markdown table of the README, so the two cannot drift
apart unnoticed.
"""

from __future__ import annotations

import argparse
import asyncio
import sys
import textwrap
from pathlib import Path

from ._common import (
    EXIT_INTERRUPTED,
    _add_lfs_flags,
    _ResilientTextStream,
    hex_flags,
    protected_std_streams,
    stop_signals,
    udp_port_error,
)
from .calibrate import _cmd_calibrate
from .capture import _cmd_capture, check_arguments
from .raf_import import _cmd_raf_import
from .reslice import _cmd_reslice

__all__ = ["COMMANDS", "_ResilientTextStream", "build_parser", "main", "option_table"]

#: The subcommands, in the order of the help.
COMMANDS = ("capture", "calibrate", "reslice", "raf-import")

_CAPTURE_EPILOG = """\
exit codes:
  0  the capture did what it was asked (a stop with Ctrl+C or the stop file included)
  1  it ended on an error (a UDP port that is taken, InSim refusing the
     connection...); what was captured is still written
  2  these options cannot be used together
  3  the time limit (--seconds) passed and not a sample was recorded
"""


def _add_capture(sub: argparse._SubParsersAction) -> None:
    p_cap = sub.add_parser(
        "capture",
        help="record LFS UDP telemetry to CSV",
        description=textwrap.fill(
            "Record the telemetry LFS sends (OutSim and OutGauge over UDP, InSim over TCP "
            "when --insim-host is given) to a session CSV, and with --per-lap to one CSV "
            "per lap. It runs until Ctrl+C, the stop file, --seconds or --laps.",
            width=78,
        ),
        epilog=_CAPTURE_EPILOG,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p_cap.add_argument(
        "output",
        type=Path,
        help="path of the session CSV; a name without an extension gets .csv. "
        "The lap files of --per-lap go next to it. Nothing is written to it "
        "with --no-csv (or with --per-lap --no-aggregate).",
    )
    _add_lfs_flags(p_cap, insim="lap times, the race context and the traffic")
    p_cap.add_argument(
        "--seconds",
        type=float,
        default=0.0,
        metavar="N",
        help="stop N seconds after the capture starts (with --wait-on-track: "
        "after the car moves); 0 = no time limit. The limit holds even when "
        "LFS sends nothing.",
    )
    p_cap.add_argument(
        "--laps",
        type=int,
        default=0,
        metavar="N",
        help="stop after N complete laps (0 = no lap limit). A lap runs from "
        "one finish crossing to the next: the run to the first crossing does "
        "not count. Laps are counted with InSim (--insim-host) or, without "
        "it, on the track ruler of OutSim (which needs the distance block, "
        "0x40, in --outsim-opts).",
    )
    p_cap.add_argument(
        "--warmup-laps",
        type=int,
        default=0,
        metavar="N",
        help="do not record the run to the first finish crossing nor the "
        "first N laps after it (tyre warm-up): recording starts at the "
        "line. Needs --laps or --per-lap.",
    )
    p_cap.add_argument(
        "--trim-out-lap",
        action="store_true",
        default=False,
        help="do not record the run to the first finish crossing: recording "
        "starts at the line. Needs --laps or --per-lap. OFF by default: "
        "everything is kept, so the user decides later which data to use.",
    )
    p_cap.add_argument(
        "--per-lap",
        action="store_true",
        help="also write one CSV per lap next to the session CSV. "
        "Files are tagged with stint timestamp + car + track to avoid "
        "overwriting earlier sessions, e.g. "
        "stint_20260514-153012_FBM_BL1_lap01.csv. "
        "Laps are cut where the car crosses the finish line (the track "
        "ruler of OutSim); with --insim-host each lap also carries the "
        "time LFS gave it.",
    )
    p_cap.add_argument(
        "--lap-stem",
        metavar="NAME",
        help="with --per-lap, use this prefix instead of the session filename stem.",
    )
    p_cap.add_argument(
        "--lap-folders",
        action="store_true",
        help="with --per-lap, put each lap file in the folder of its circuit, its car "
        "and the start of its stint, such as BL1/XFG/2026-12-26 10-15-30, inside the "
        "folder of the session CSV (what Studio does in its workspace).",
    )
    p_cap.add_argument(
        "--no-aggregate",
        action="store_true",
        help="with --per-lap, do not write the session CSV. The lap files are "
        "then all there is: unless --include-out-lap keeps every piece, "
        "something must tell where a lap ends (InSim with --insim-host, or "
        "the distance block, 0x40, in --outsim-opts).",
    )
    p_cap.add_argument(
        "--include-out-lap",
        action="store_true",
        help="with --per-lap, also write the pieces that are not complete "
        "laps: the run from the start of the capture to the first finish "
        "crossing (_lap00.csv) and the lap cut short when the capture "
        "stops. Implies --wait-on-track; cannot be combined with "
        "--warmup-laps or --trim-out-lap.",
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
        metavar="PATH",
        help="path to a sentinel file, watched from the start of the "
        "command; when it appears, capture stops cleanly (used by the "
        "capture bar of Studio to stop the child process when the parent has "
        "no console).",
    )
    p_cap.add_argument(
        "--status-events",
        action="store_true",
        help="write one line of JSON per status event (connected, armed, "
        "lap written, stopped...) to standard output, for a program that "
        "supervises the capture (the capture bar of Studio). The text on "
        "standard error stays as it is.",
    )
    p_cap.add_argument(
        "--live-file",
        type=Path,
        default=None,
        metavar="PATH",
        help="path of a JSON snapshot rewritten ten times a second, from the "
        "start of the command to its end, with the race state (position, "
        "lap times, delta to the best lap, fuel, traffic, radar). Read by "
        "the Overlay and Observer tabs in Studio.",
    )
    p_cap.add_argument(
        "--no-csv",
        action="store_true",
        help="overlay-only mode: keep the live snapshot updated (requires "
        "--live-file) and write no CSV at all. Cannot be combined with the "
        "options about files (--per-lap, --lap-folders, --no-aggregate, "
        "--include-out-lap, --trim-out-lap, --warmup-laps).",
    )


def _add_calibrate(sub: argparse._SubParsersAction) -> None:
    p_cal = sub.add_parser(
        "calibrate",
        help="auto-measure car mass + weight distribution from rest telemetry",
        description="Measure the mass and the weight distribution of the car you drive "
        "from about a second of telemetry at rest (the wheel loads of the extended OutSim "
        "packet), and save them in cars.json, where the analysis reads them. Only OutSim "
        "and OutGauge are needed; InSim is optional.",
    )
    _add_lfs_flags(p_cal, insim="better hints when no telemetry arrives")
    p_cal.add_argument(
        "--timeout",
        type=float,
        default=120.0,
        metavar="N",
        help="give up after N seconds without a measurement, whether or not "
        "telemetry arrives (0 = wait for ever)",
    )
    p_cal.add_argument(
        "--store",
        type=Path,
        default=None,
        metavar="PATH",
        help="another cars.json to read and write (default: cars.json in the user data folder)",
    )
    p_cal.add_argument(
        "--show",
        action="store_true",
        help="print the cars of the store, with every value in use and where it comes from, and exit",
    )


def _add_reslice_and_raf(sub: argparse._SubParsersAction) -> None:
    p_res = sub.add_parser(
        "reslice",
        help="cut a session CSV into per-lap CSVs, with the same rule and the "
        "same lap numbers as a live capture (finish crossings on the track "
        "ruler, lap times from the recorded IS_LAP).",
    )
    p_res.add_argument("input", type=Path, help="session CSV produced by `lfs-telemetry capture`")
    p_res.add_argument(
        "--out-dir",
        type=Path,
        default=None,
        metavar="DIR",
        help="output directory (default: same as input)",
    )
    p_res.add_argument(
        "--stem", default=None, metavar="NAME", help="filename stem (default: input filename stem)"
    )
    p_res.add_argument(
        "--suffix", default=".csv", metavar="EXT", help="output suffix (default: .csv)"
    )
    p_res.add_argument(
        "--session-tag",
        default="",
        metavar="TAG",
        help="optional tag inserted between stem and lapNN",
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
        metavar="DIR",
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
        metavar="N",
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


def build_parser() -> argparse.ArgumentParser:
    """The parser of ``lfs-telemetry``, with its four subcommands."""
    parser = argparse.ArgumentParser(prog="lfs-telemetry")
    sub = parser.add_subparsers(dest="cmd", required=True)
    _add_capture(sub)
    _add_calibrate(sub)
    _add_reslice_and_raf(sub)
    return parser


def _subparser(parser: argparse.ArgumentParser, command: str) -> argparse.ArgumentParser:
    for action in parser._actions:
        if isinstance(action, argparse._SubParsersAction):
            return action.choices[command]
    raise KeyError(command)


# ---------------------------------------------------------------------------
# The option table of the README
# ---------------------------------------------------------------------------


def _flag_cell(action: argparse.Action) -> str:
    if not action.option_strings:
        return f"`{action.dest}` (positional)"
    flag = action.option_strings[-1]
    if action.nargs == 0:  # a switch
        return f"`{flag}`"
    metavar = action.metavar if isinstance(action.metavar, str) else action.dest.upper()
    return f"`{flag} {metavar}`"


def _default_cell(action: argparse.Action) -> str:
    default = action.default
    if not action.option_strings or default is None or default is argparse.SUPPRESS:
        return "\u2014"
    if action.nargs == 0:
        return "on" if default else "off"
    if action.type is hex_flags:
        return f"`{default:x}`"
    if default == "":
        return '`""`'
    return f"`{default}`"


def _help_cell(action: argparse.Action, prog: str) -> str:
    text = action.help or ""
    if "%" in text:
        text = text % {**vars(action), "prog": prog}
    return " ".join(text.split()).replace("|", "\\|")


def option_table(command: str) -> str:
    """The options of ``command`` as the Markdown table of the README.

    One row per argument, in the order of ``--help``, with the flag, its
    default and its help text. The text is the parser's own, so a table
    regenerated with this function says what ``--help`` says.
    """
    parser = _subparser(build_parser(), command)
    rows = ["| Flag | Default | Description |", "| --- | --- | --- |"]
    for action in parser._actions:
        if isinstance(action, argparse._HelpAction):
            continue
        rows.append(
            f"| {_flag_cell(action)} | {_default_cell(action)} | {_help_cell(action, parser.prog)} |"
        )
    return "\n".join(rows)


# ---------------------------------------------------------------------------
# Running a command
# ---------------------------------------------------------------------------


def main(argv: list[str] | None = None) -> int:
    """Run the command line ``argv`` (default: the process's); return the exit code."""
    # In every mode, not only in the packaged executable: the program that
    # started the command may close its end of the pipe at any moment.
    with protected_std_streams():
        return _main(argv)


def _main(argv: list[str] | None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.cmd == "capture":
        # Options that contradict each other are refused here, with the
        # usage of the command, before anything is opened.
        problem = check_arguments(args)
        if problem is not None:
            _subparser(parser, "capture").error(problem)
        # Ctrl+C, Ctrl+Break and a termination request stop the capture
        # cleanly: its loop is told to end and its files are closed. (On
        # Windows, Python does not turn Ctrl+Break into anything by
        # itself: the process would just die.) Only this command has a
        # loop that listens; the others keep Python's own Ctrl+C.
        with stop_signals():
            return asyncio.run(_cmd_capture(args))
    try:
        if args.cmd == "calibrate":
            problem = udp_port_error(args)
            if problem is not None:
                _subparser(parser, "calibrate").error(problem)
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
