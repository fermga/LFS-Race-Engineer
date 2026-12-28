"""The command line does what its help says (CON-10).

``--car`` was parsed and never read; ``--trim-out-lap`` and
``--warmup-laps`` were ignored in silence without ``--laps`` or
``--per-lap``; ``--no-csv`` was said to need ``--live-file`` and nothing
checked; ``--no-aggregate`` alone wrote nothing at all; an output without
an extension wrote a session file no catalog lists; three options of
``calibrate`` had no help. Options that contradict each other are now
refused with the reason, before anything is opened.
"""

from __future__ import annotations

import argparse
import re

import pytest

from lfs_telemetry.capture import CaptureOptions
from lfs_telemetry.cli import COMMANDS, build_parser, main, option_table
from lfs_telemetry.cli.capture import check_arguments
from tests._capture_sim import Drive, FakeLive, data_rows


def _subparser(command: str) -> argparse.ArgumentParser:
    parser = build_parser()
    for action in parser._actions:
        if isinstance(action, argparse._SubParsersAction):
            return action.choices[command]
    raise AssertionError("no subcommands")


def _capture(*options: str) -> argparse.Namespace:
    return build_parser().parse_args(["capture", "out.csv", *options])


@pytest.mark.parametrize("command", [["capture", "out.csv"], ["calibrate"]])
@pytest.mark.parametrize(
    ("flags", "reason"),
    [
        (["--outgauge-port", "30000", "--outsim-port", "30000"], "different UDP ports"),
        (["--outsim-port", "-1"], "--outsim-port must be between"),
        (["--outgauge-port", "65536"], "--outgauge-port must be between"),
    ],
)
def test_bad_receive_ports_are_usage_errors_before_recording(command, flags, reason, capsys):
    with pytest.raises(SystemExit) as exc:
        main([*command, *flags])
    assert exc.value.code == 2
    assert reason in capsys.readouterr().err


def test_capture_allows_auto_assigned_ports_and_separate_tcp_listener():
    assert check_arguments(_capture("--outsim-port", "0", "--outgauge-port", "0")) is None
    assert check_arguments(_capture("--insim-port", "30000", "--outsim-port", "30000")) is None


def _usage_error(capsys, *options: str) -> str:
    """Run ``capture`` with ``options``; return the usage error it ends on."""
    with pytest.raises(SystemExit) as raised:
        main(["capture", "out.csv", *options])
    assert raised.value.code == 2
    err = capsys.readouterr().err
    assert err.startswith("usage: lfs-telemetry capture"), err
    return err


# ---------------------------------------------------------------------------
# Combinations that are refused
# ---------------------------------------------------------------------------

INVALID = [
    (["--no-aggregate"], "--no-aggregate needs --per-lap"),
    (["--lap-folders"], "--lap-folders needs --per-lap"),
    (["--include-out-lap"], "--include-out-lap needs --per-lap"),
    (["--trim-out-lap"], "--trim-out-lap only acts on a capture that follows the laps"),
    (["--warmup-laps", "2"], "--warmup-laps only acts on a capture that follows the laps"),
    (
        ["--per-lap", "--include-out-lap", "--warmup-laps", "1"],
        "--include-out-lap keeps every piece that is driven and --warmup-laps discards",
    ),
    (
        ["--per-lap", "--include-out-lap", "--trim-out-lap"],
        "--include-out-lap keeps every piece that is driven and --trim-out-lap discards",
    ),
    (["--no-csv"], "--no-csv writes no file at all, so it needs --live-file"),
    (
        ["--no-csv", "--live-file", "live.json", "--per-lap"],
        "--no-csv writes no file, and --per-lap",
    ),
    (
        ["--no-csv", "--live-file", "live.json", "--per-lap", "--lap-folders", "--no-aggregate"],
        "--no-csv writes no file, and --per-lap, --lap-folders, --no-aggregate",
    ),
    (
        ["--no-csv", "--live-file", "live.json", "--laps", "3", "--warmup-laps", "1"],
        "--no-csv writes no file, and --warmup-laps",
    ),
    (["--laps", "3", "--outsim-opts", "0"], "--laps needs to know where a lap ends"),
    (["--laps", "3", "--outsim-opts", "8c"], "--laps needs to know where a lap ends"),
    (
        # Every row went to a lap that is not complete, which is removed at
        # the end: nothing on disk, and an exit code of 0.
        ["--per-lap", "--no-aggregate", "--outsim-opts", "0"],
        "--per-lap --no-aggregate needs to know where a lap ends",
    ),
    (
        ["--per-lap", "--no-aggregate", "--lap-folders", "--outsim-opts", "8c"],
        "--per-lap --no-aggregate needs to know where a lap ends",
    ),
    (["--seconds", "-1"], "--seconds cannot be negative"),
    (["--laps", "-2"], "--laps cannot be negative"),
    (["--per-lap", "--warmup-laps", "-1"], "--warmup-laps cannot be negative"),
]


@pytest.mark.parametrize(("options", "reason"), INVALID, ids=[" ".join(o) for o, _ in INVALID])
def test_options_that_contradict_each_other_are_refused_with_the_reason(
    capsys, monkeypatch, options, reason
):
    started = FakeLive.install(monkeypatch, [], None)

    assert reason in _usage_error(capsys, *options)

    assert started.created == [], "nothing was opened"


VALID = [
    [],
    ["--per-lap"],
    ["--per-lap", "--no-aggregate"],
    ["--per-lap", "--no-aggregate", "--lap-folders"],
    ["--per-lap", "--include-out-lap"],
    ["--per-lap", "--include-out-lap", "--warmup-laps", "0"],  # what Studio used to pass
    ["--per-lap", "--trim-out-lap"],
    ["--per-lap", "--warmup-laps", "2"],
    ["--laps", "3"],  # counted on the ruler of the default OutSim Opts
    ["--laps", "3", "--warmup-laps", "1", "--trim-out-lap"],
    ["--laps", "3", "--outsim-opts", "0", "--insim-host", "127.0.0.1"],
    ["--per-lap", "--outsim-opts", "0"],  # the session file is written
    ["--per-lap", "--no-aggregate", "--outsim-opts", "0", "--insim-host", "127.0.0.1"],
    ["--per-lap", "--no-aggregate", "--outsim-opts", "4c"],  # the ruler alone tells a lap
    # Every piece is kept: the whole drive is written as one.
    ["--per-lap", "--no-aggregate", "--include-out-lap", "--outsim-opts", "0"],
    ["--no-csv", "--live-file", "live.json"],
    ["--no-csv", "--live-file", "live.json", "--laps", "2", "--wait-on-track"],
    ["--seconds", "0"],
    ["--wait-on-track", "--seconds", "600", "--status-events"],
]


@pytest.mark.parametrize("options", VALID, ids=[" ".join(o) or "(none)" for o in VALID])
def test_options_that_make_sense_are_accepted(options):
    assert check_arguments(_capture(*options)) is None


def test_car_is_no_longer_an_option(capsys):
    """It was accepted and never read: a capture named after one car, of another."""
    for command in (["capture", "out.csv"], ["calibrate"]):
        with pytest.raises(SystemExit) as raised:
            main([*command, "--car", "FBM"])
        assert raised.value.code == 2
        assert "unrecognized arguments: --car FBM" in capsys.readouterr().err


# ---------------------------------------------------------------------------
# What the options do
# ---------------------------------------------------------------------------


def test_a_lap_limit_without_insim_counts_the_laps_on_the_ruler(tmp_path, monkeypatch, capsys):
    """``--laps`` used to demand InSim; the track ruler of OutSim tells a lap too."""
    drive = Drive(ctx=None)
    drive.run(100 + 5 * 1000, lap_packet=False)
    FakeLive.install(monkeypatch, drive.steps, None)
    out = tmp_path / "stint.csv"

    assert main(["capture", str(out), "--laps", "2"]) == 0

    err = capsys.readouterr().err
    assert "flying lap 2/2 complete" in err and "flying lap 3" not in err
    # The run to the line (20 samples), two laps of 200, and the sample that ended the second.
    assert len(data_rows(out)) == 20 + 2 * 200 + 1


def test_a_session_file_without_an_extension_gets_csv(tmp_path, monkeypatch):
    """``capture stint`` wrote a file called ``stint`` next to ``stint_..._lap01.csv``."""
    drive = Drive(ctx=None)
    drive.run(100 + 1000 + 100, lap_packet=False)
    FakeLive.install(monkeypatch, drive.steps, None)

    assert main(["capture", str(tmp_path / "stint"), "--per-lap"]) == 0

    names = sorted(path.name for path in tmp_path.iterdir())
    assert names[0] == "stint.csv"
    assert len(names) == 2 and re.fullmatch(r"stint_\d{8}-\d{6}_XFG_unknown_lap01\.csv", names[1])


@pytest.mark.parametrize(
    ("given", "written"),
    [
        ("stint", "stint.csv"),
        ("stint.csv", "stint.csv"),
        ("stint.v2", "stint.v2"),
        ("a.b/run", "run.csv"),
    ],
)
def test_only_a_name_without_an_extension_is_completed(tmp_path, given, written):
    args = _capture()
    args.output = tmp_path / given

    assert CaptureOptions.from_args(args).output == (tmp_path / given).with_name(written)


def test_include_out_lap_waits_for_the_car(tmp_path):
    options = CaptureOptions.from_args(_capture("--per-lap", "--include-out-lap"))

    assert options.wait_on_track and options.laps_to_discard is None


# ---------------------------------------------------------------------------
# The help, and the table made from it
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("command", COMMANDS)
def test_every_option_of_every_command_has_a_help_text(command):
    """``calibrate`` took ``--outsim-port``, ``--outgauge-port`` and ``--insim-port`` unexplained."""
    for action in _subparser(command)._actions:
        assert action.help and len(action.help) > 10, f"{command} {action.dest}"


def test_calibrate_documents_every_option_it_takes():
    text = _subparser("calibrate").format_help()

    for flag in (
        "--outsim-port",
        "--outgauge-port",
        "--outsim-opts",
        "--bind-host",
        "--insim-host",
        "--insim-port",
        "--insim-admin",
        "--timeout",
        "--store",
        "--show",
    ):
        assert flag in text
    assert "Optional: without it only OutSim and OutGauge are used" in " ".join(text.split())
    assert "InSim is optional" in " ".join(text.split())


def _words(text: str) -> str:
    return " ".join(text.replace("\\|", "|").split())


@pytest.mark.parametrize("command", COMMANDS)
def test_the_option_table_says_what_help_says(command):
    """The table of the README is made from the parser: one row per option."""
    parser = _subparser(command)
    table = option_table(command).splitlines()
    actions = [a for a in parser._actions if not isinstance(a, argparse._HelpAction)]
    help_text = _words(parser.format_help())

    assert table[:2] == ["| Flag | Default | Description |", "| --- | --- | --- |"]
    assert len(table) == 2 + len(actions)
    for row, action in zip(table[2:], actions, strict=True):
        flag, default, description = (cell.strip() for cell in row.strip("|").split(" | ", 2))
        name = action.option_strings[-1] if action.option_strings else action.dest
        assert name in flag
        assert default
        # The description is the help text, word for word.
        assert _words(description) == _words(action.help % {**vars(action), "prog": parser.prog})
        assert _words(description)[:40] in help_text


def test_the_option_table_of_capture_shows_defaults_as_they_are_typed():
    rows = {row.split("|")[1].strip(): row for row in option_table("capture").splitlines()[2:]}

    assert "`output` (positional)" in rows
    assert rows["`--outsim-opts HEX`"].split("|")[2].strip() == "`1ff`"
    assert rows["`--outsim-port PORT`"].split("|")[2].strip() == "`30000`"
    assert rows["`--per-lap`"].split("|")[2].strip() == "off"
    assert rows["`--insim-host HOST`"].split("|")[2].strip() == "\u2014"
    assert rows["`--insim-admin PASSWORD`"].split("|")[2].strip() == '`""`'
    assert rows["`--seconds N`"].split("|")[2].strip() == "`0.0`"
    assert "--car" not in "".join(rows)


def test_capture_help_lists_the_exit_codes(capsys):
    with pytest.raises(SystemExit):
        main(["capture", "--help"])

    out = capsys.readouterr().out
    assert "exit codes:" in out
    assert "3  the time limit (--seconds) passed and not a sample was recorded" in out
