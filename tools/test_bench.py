"""The test bench: the LFS AI as a test driver of the set-up work.

A developer's tool, not part of the application (which reads nothing from
the game and writes nothing to it). It answers two questions with the
stopwatch, with a driver who always drives the same:

* what is one change of the set-up worth, in this car, on this track?

      python tools/test_bench.py sweep --lfs C:\\LFS --car XFG --track BL1 \\
          --base XFG_race.set --vary brake_balance_front_pct=68,70,74,76 --out bench\\brakes

* what does the application make of a set-up, taking the driver through
  its calibrations one after the other as it would a real one?

      python tools/test_bench.py develop --lfs C:\\LFS --car XFG --track BL1 \\
          --base XFG_race.set --out bench\\xfg_bl1

  ``python tools/test_bench.py table <folder>`` prints the table of either again.

Both are a row of runs, each a short race of the AI alone:

1. the base set-up, the control;
2. what is tried. In a sweep, each variant: the base with one value moved.
   In a development, the set-up of each calibration: the laps of the run
   before are given to the adviser of the application
   (``setup_advice.calibrate``), the set-up it proposes is driven, and its
   laps are read for the next step, until no step asks for anything;
3. the base again. The runs are compared with the mean of the two
   controls, and the gap between the two controls is the noise of the day.

There is no warm-up run: the driver is a machine, and of each run only
the lap from the grid, on cold tyres, is left out.

The AI is always at its highest level (:data:`AI_LEVEL`): a lesser one
leaves seconds on the table and shows nothing of the set-up, and two runs
at different levels cannot be compared.

Every run is driven without wind (:data:`WIND`), and a run LFS did not
take the wind off for is refused. LFS gives each session a wind of its
own when its wind is on, and that alone was measured to move the same
car with the same set-up from 178 to 186 km/h at the end of the straight
of Blackwood, and its lap by two to three tenths: more than any change
of the set-up tried.

What it does to LFS, and nothing else: it starts ``LFS.exe`` if it is not
running (and closes it again if it did), sends it text commands over
InSim (among them the level of the AI and no wind, which both stay as
set), and puts the set-ups of the sweep in ``data/setups`` as
``<CAR>_RE_<tag>.set`` (``<CAR>_RE_run<n>.set`` when LFS would find that
name too long), removing at the end the files it wrote. It never
writes over a file that is there. Run it only on an LFS whose owner has
agreed to that.
"""

from __future__ import annotations

import argparse
import contextlib
import json
import socket
import struct
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from statistics import mean
from typing import Any

#: The level of the AI, of the five LFS has. Not an option: see the module.
AI_LEVEL = 5
#: The wind of every run: none (LFS: 0 none, 1 low, 2 high). Not an option either.
WIND = 0
#: Flying laps measured in a run of a sweep; the lap from the grid is not one.
FLYING_LAPS = 3
#: Flying laps of a stint a calibration is read from: what the driver is asked for.
CALIBRATION_LAPS = 5
#: A difference from the controls is real from this many seconds a lap,
#: when every lap of the run is on the same side of its control lap.
REAL_GAIN_S = 0.10
#: Seconds a lap may take before a run is given up.
LAP_BUDGET_S = 240.0
INSIM_PORT = 29999
#: Seconds a link to an LFS that is starting must hold before it is trusted.
STARTING_S = 6.0
#: Name of the runs of the base set-up.
CONTROL = "control"


# ---------------------------------------------------------------------------
# What to try
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Variant:
    """The base set-up with one value moved."""

    tag: str
    #: Argument of ``setup_file.with_values`` -> value; ``gear_N`` for a gear ratio.
    values: dict[str, float]


#: Short names for the tags of the set-up files: LFS lists them by name, and takes
#: no name longer than :data:`GAME_NAME_MAX`.
_SHORT = {
    "brake_strength_nm": "brk",
    "brake_balance_front_pct": "bal",
    "steering_lock_deg": "lock",
    "front_anti_roll_n_per_m": "farb",
    "rear_anti_roll_n_per_m": "rarb",
    "front_diff_power_lock_pct": "fdiff",
    "rear_diff_power_lock_pct": "rdiff",
    "front_camber_deg": "fcam",
    "rear_camber_deg": "rcam",
    "final_drive": "final",
    "front_tyre_type": "ft",
    "rear_tyre_type": "rt",
    "front_pressure_kpa": "fp",
    "rear_pressure_kpa": "rp",
    "front_ride_height_m": "fride",
    "rear_ride_height_m": "rride",
    "front_spring_n_per_m": "fspr",
    "rear_spring_n_per_m": "rspr",
    "front_bump_damping_ns_per_m": "fbump",
    "rear_bump_damping_ns_per_m": "rbump",
    "front_rebound_damping_ns_per_m": "freb",
    "rear_rebound_damping_ns_per_m": "rreb",
    "front_toe_deg": "ftoe",
    "rear_toe_deg": "rtoe",
    "front_wing_deg": "fwing",
    "rear_wing_deg": "rwing",
    "front_diff_coast_lock_pct": "fcoast",
    "rear_diff_coast_lock_pct": "rcoast",
    "front_diff_preload_nm": "fpre",
    "rear_diff_preload_nm": "rpre",
}


def parse_vary(spec: str) -> list[Variant]:
    """``name=v1,v2,...`` as one variant a value; ``a=1+b=2`` as one variant with both.

    ``name`` is an argument of ``setup_file.with_values`` or ``gear_N``.
    Values moved together are joined with ``+``, one value each: what
    belongs together is tried together (a brake balance with the brake
    strength that suits it).
    """
    if "+" in spec:
        parts = [parse_vary(part) for part in spec.split("+")]
        if any(len(part) != 1 for part in parts):
            raise ValueError(f"cannot vary {spec!r}: one value for each name joined with +")
        values_together: dict[str, float] = {}
        for part in parts:
            values_together.update(part[0].values)
        return [Variant("_".join(part[0].tag for part in parts), values_together)]
    name, _, values = spec.partition("=")
    name = name.strip()
    if not values or not (name in _SHORT or _gear_number(name)):
        raise ValueError(f"cannot vary {spec!r}: name=value[,value...] with a known name")
    short = _SHORT.get(name, name.replace("_", ""))
    found = []
    for text in values.split(","):
        value = float(text)
        shown = f"{value:g}".replace(".", "p").replace("-", "m")
        found.append(Variant(f"{short}{shown}", {name: value}))
    return found


def _gear_number(name: str) -> int:
    return int(name[5:]) if name.startswith("gear_") and name[5:].isdigit() else 0


def with_variant(setup: Any, variant: Variant) -> Any:
    """``setup`` (a ``CarSetup``) with the values of ``variant``."""
    from lfs_telemetry.telemetry.setup_file import with_values

    gears = {_gear_number(k): v for k, v in variant.values.items() if _gear_number(k)}
    rest = {k: v for k, v in variant.values.items() if not _gear_number(k)}
    return with_values(setup, gear_ratios=gears or None, **rest)


def run_order(variants: list[Variant]) -> list[str]:
    """The runs of a sweep, in order: control, the variants, control."""
    return [CONTROL, *[variant.tag for variant in variants], CONTROL]


# ---------------------------------------------------------------------------
# What came of it
# ---------------------------------------------------------------------------


def lap_times(folder: Path) -> list[float]:
    """The times of the whole flying laps captured in ``folder``, in order."""
    times: list[tuple[int, float]] = []
    for path in sorted(folder.glob("*_lap[0-9][0-9].csv")):
        meta: dict[str, Any] = {}
        with path.open(encoding="utf-8") as handle:
            for _ in range(5):
                line = handle.readline()
                if line.startswith("# meta "):
                    meta = json.loads(line[7:])
                    break
        index = int(meta.get("lap_index") or 0)
        if meta.get("complete") and index >= 1 and meta.get("lap_time_ms"):
            times.append((index, float(meta["lap_time_ms"]) / 1000.0))
    return [seconds for _index, seconds in sorted(times)]


@dataclass(frozen=True)
class Row:
    """One variant against the controls."""

    tag: str
    laps: tuple[float, ...]
    mean_s: float
    #: Mean of the run minus mean of the controls: negative is faster.
    delta_s: float
    #: Each lap minus the same lap of the controls.
    lap_deltas: tuple[float, ...]
    #: "faster", "slower" or "" (inside the noise).
    verdict: str


def compare(runs: dict[str, list[float]], controls: list[list[float]]) -> tuple[list[Row], float]:
    """Each run against the controls, and the noise: the gap between the controls.

    ``runs`` maps the tag of a variant to its lap times; ``controls`` are
    the lap times of the base set-up, before and after.
    """
    if not controls or not all(controls):
        raise ValueError("a sweep needs its control runs")
    laps = min(len(control) for control in controls)
    reference = [mean(control[i] for control in controls) for i in range(laps)]
    noise = max(mean(c[:laps]) for c in controls) - min(mean(c[:laps]) for c in controls)
    rows = []
    for tag, times in runs.items():
        shared = min(laps, len(times))
        if not shared:
            continue
        deltas = tuple(times[i] - reference[i] for i in range(shared))
        delta = mean(times[:shared]) - mean(reference[:shared])
        one_side = all(d < 0 for d in deltas) or all(d > 0 for d in deltas)
        real = abs(delta) >= max(REAL_GAIN_S, 2.0 * noise) and one_side
        verdict = ("faster" if delta < 0 else "slower") if real else ""
        rows.append(Row(tag, tuple(times), mean(times[:shared]), delta, deltas, verdict))
    return rows, noise


def flying_laps(folder: Path) -> list[Any]:
    """The whole flying laps captured in ``folder``, as the application reads them."""
    from lfs_telemetry.telemetry import LapTelemetry

    laps = [LapTelemetry.from_csv(path) for path in sorted(folder.glob("*_lap[0-9][0-9].csv"))]
    return [lap for lap in laps if lap.facts.is_flying]


def describe(change: Any) -> str:
    """One change of the adviser (a ``setup_advice.Change``) in a line."""
    if change.gears:
        moved = [gear for gear in change.gears if gear.target != gear.current]
        return "gear ratios: " + ", ".join(
            f"{gear.gear}: {gear.current:.3f} -> {gear.target:.3f}" for gear in moved
        )
    name = change.parameter.replace("_", " ")
    return f"{name}: {change.current:g} -> {change.target:g} {change.unit}".strip()


def next_step(laps: list[Any], setup: Any, done: int) -> tuple[int, Any, list[str]] | None:
    """The set-up of the next calibration: ``(step, set-up, what changed)``.

    What the application would propose for ``laps``, driven with
    ``setup``, which has been through ``done`` calibrations; every change
    it can make is made. ``None`` when it asks for nothing more.
    """
    from lfs_telemetry.telemetry import setup_advice as sa

    calibration = sa.calibrate(laps, setup, done)
    changes = [
        item.change
        for item in calibration.advice
        if item.change is not None and item.change.has_value
    ]
    if not changes:
        return None
    for change in changes:
        setup = sa.apply_change(setup, change)
    return calibration.step, setup, [describe(change) for change in changes]


def table(rows: list[Row], controls: list[list[float]], noise: float) -> str:
    """The result of a sweep as a Markdown table."""
    out = [
        "| Run | Laps | Mean | Against the controls | Verdict |",
        "| --- | --- | --- | --- | --- |",
    ]
    for index, times in enumerate(controls, start=1):
        laps = " / ".join(f"{t:.3f}" for t in times)
        out.append(f"| control {index} | {laps} | {mean(times):.3f} | | |")
    for row in rows:
        laps = " / ".join(f"{t:.3f}" for t in row.laps)
        out.append(
            f"| {row.tag} | {laps} | {row.mean_s:.3f} | {row.delta_s:+.3f} | {row.verdict} |"
        )
    out.append("")
    out.append(f"Noise (gap between the controls): {noise:.3f} s a lap.")
    return "\n".join(out)


# ---------------------------------------------------------------------------
# LFS
# ---------------------------------------------------------------------------


def cfg_ports(lfs: Path) -> tuple[int, int]:
    """``(OutSim port, OutGauge port)`` LFS sends to, from its ``cfg.txt``."""
    ports = {"OutSim Port": 0, "OutGauge Port": 0}
    for line in (lfs / "cfg.txt").read_text(encoding="cp1252", errors="replace").splitlines():
        for name in ports:
            if line.startswith(name + " "):
                ports[name] = int(line[len(name) :].strip() or 0)
    if not all(ports.values()):
        raise ValueError(f"{lfs / 'cfg.txt'} sets no OutSim / OutGauge port: configure LFS first")
    return ports["OutSim Port"], ports["OutGauge Port"]


class Lfs:
    """Text commands to a running LFS over InSim (the few packets that takes)."""

    def __init__(self, port: int = INSIM_PORT, timeout: float = 5.0) -> None:
        self.port = port
        self.sock = socket.create_connection(("127.0.0.1", port), timeout=timeout)
        self.sock.settimeout(0.25)
        self.buffer = b""
        # IS_ISI: InSim version 9, no flags, the name of this program.
        self.sock.sendall(
            struct.pack("<BBBBHHBcH16s16s", 11, 1, 1, 0, 0, 0, 9, b"\0", 0, b"", b"test bench")
        )

    def _packets(self) -> list[bytes]:
        with contextlib.suppress(TimeoutError):
            self.buffer += self.sock.recv(4096)
        found = []
        while self.buffer and len(self.buffer) >= self.buffer[0] * 4:
            size = self.buffer[0] * 4
            found.append(self.buffer[:size])
            self.buffer = self.buffer[size:]
        return found

    def command(self, text: str, wait_s: float = 1.0) -> list[str]:
        """Send one text command; returns the messages LFS answered with."""
        raw = text.encode("cp1252")
        if len(raw) > 63:
            raise ValueError(f"command longer than 63 bytes: {text!r}")
        self.sock.sendall(struct.pack("<BBBB64s", 17, 13, 0, 0, raw))  # IS_MST
        return self.listen(wait_s)

    def listen(self, wait_s: float) -> list[str]:
        """Read for ``wait_s`` seconds, answering the keep-alive; returns the messages."""
        said: list[str] = []
        until = time.monotonic() + wait_s
        while time.monotonic() < until:
            for packet in self._packets():
                if packet[1] == 3 and packet[3] == 0:  # keep-alive: answer it
                    self.sock.sendall(struct.pack("<BBBB", 1, 3, 0, 0))
                elif packet[1] == 11:  # IS_MSO
                    said.append(packet[8:].split(b"\0", 1)[0].decode("cp1252", "replace"))
        return said

    def _state(self, wait_s: float = 3.0) -> bytes | None:
        """The state packet of LFS (IS_STA), asked for now (``None``: it did not say)."""
        self.sock.sendall(struct.pack("<BBBB", 1, 3, 2, 7))  # IS_TINY: TINY_SST, send the state
        until = time.monotonic() + wait_s
        while time.monotonic() < until:
            for packet in self._packets():
                if packet[1] == 3 and packet[3] == 0:
                    self.sock.sendall(struct.pack("<BBBB", 1, 3, 0, 0))
                elif packet[1] == 5 and len(packet) >= 28:  # IS_STA
                    return packet
        return None

    def wind(self) -> int | None:
        """The wind LFS has: 0 none, 1 low, 2 high (``None``: it did not say)."""
        state = self._state()
        return int(state[27]) if state is not None else None

    def racing(self) -> bool:
        """A race is under way."""
        state = self._state()
        return state is not None and state[15] == 1

    def close(self) -> None:
        self.sock.close()


def connect(lfs: Path, wait_s: float = 40.0) -> tuple[Lfs, subprocess.Popen[bytes] | None]:
    """A link to LFS, starting it when it is not running: ``(link, process started)``."""
    try:
        return Lfs(), None
    except OSError:
        pass
    process = subprocess.Popen([str(lfs / "LFS.exe"), f"/insim={INSIM_PORT}"], cwd=lfs)
    until = time.monotonic() + wait_s
    while time.monotonic() < until:
        time.sleep(1.0)
        try:
            link = Lfs()
        except OSError:
            continue
        # LFS takes a link while it is still starting and drops it a moment
        # later (measured: the first commands of a run were lost with it).
        # One that still answers after a few seconds is one that stays.
        try:
            link.listen(STARTING_S)
            if link.command("/aiskill"):  # it says its AI level: it is listening
                return link, process
        except OSError:
            pass
        with contextlib.suppress(OSError):
            link.close()
    process.terminate()
    raise RuntimeError("LFS did not open InSim: is /insim allowed in this install?")


def leave(link: Lfs, started: object | None) -> None:
    """Close the link, and LFS too when the bench started it (``started``)."""
    if started is not None:
        try:
            link.command("/exit")
        except OSError:
            # The link was lost on the way: a new one, so that LFS is not left open.
            with contextlib.suppress(OSError):
                Lfs(link.port).command("/exit")
    with contextlib.suppress(OSError):
        link.close()


def session_commands(
    car: str, track: str, setup: str, laps: int, race_laps: int | None = None
) -> list[str]:
    """The commands that set up one run: the AI alone, at its highest level.

    LFS is told a race two laps longer than the laps captured, or of
    ``race_laps`` when that is longer: the AI takes the fuel of the race
    it is told (measured: its laps and about two more), so a long race
    with few laps captured is how a full tank is tested.
    """
    return [
        "/end",
        "/sp",
        f"/track {track}",
        f"/wind {WIND}",
        f"/car {car}",
        f"/setup {setup}",
        f"/laps {max(laps + 2, race_laps or 0)}",
        "/clear",
        f"/aiskill {AI_LEVEL}",
        "/ai",
    ]


def run(
    link: Lfs,
    lfs: Path,
    car: str,
    track: str,
    setup: str,
    laps: int,
    out: Path,
    race_laps: int | None = None,
) -> list[float]:
    """One run: set the session up, capture ``laps`` flying laps, leave. Returns their times."""
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("*.csv"):
        old.unlink()
    for command in session_commands(car, track, setup, laps, race_laps):
        said = link.command(command)
        if command.startswith("/setup") and said:
            raise RuntimeError(f"LFS did not take the set-up {setup!r}: {said}")
    if link.wind() != WIND:
        raise RuntimeError("LFS did not take the wind off: the run would not be comparable")
    outsim, outgauge = cfg_ports(lfs)
    capture = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "lfs_telemetry.cli",
            "capture",
            str(out / out.name),
            "--per-lap",
            "--include-out-lap",
            "--insim-host",
            "127.0.0.1",
            "--insim-port",
            str(INSIM_PORT),
            "--outsim-port",
            str(outsim),
            "--outgauge-port",
            str(outgauge),
            "--laps",
            str(laps),
            "--seconds",
            str(int((laps + 2) * LAP_BUDGET_S)),
        ],
        stdout=(out / "capture.log").open("w", encoding="utf-8"),
        stderr=subprocess.STDOUT,
    )
    time.sleep(4.0)
    said = link.command("/ready")
    time.sleep(5.0)
    if not link.racing():
        # LFS takes the start only on its race set-up screen: left in the garage, or in a
        # menu, it would never start, and the capture would wait for laps that do not come.
        capture.terminate()
        why = "; ".join(said) or "is it on the race set-up screen, out of the garage?"
        raise RuntimeError(f"LFS did not start the race: {why}")
    link.command("/view driver")
    while capture.poll() is None:
        link.listen(5.0)  # keeps the link alive while the AI drives
    link.command("/end")
    return lap_times(out)


#: The longest name of a set-up LFS takes: one character more and ``/setup`` answers
#: that the name is too long (measured: ``RE_bal77_brk700`` taken, ``RE_ftyre1_rtyre1`` not).
GAME_NAME_MAX = 15


def game_name(tag: str, number: int) -> str:
    """The name LFS knows a set-up of the bench by.

    ``RE_<tag>`` when LFS takes a name that long, and ``RE_run<number>``
    when it does not (several values moved together make a long tag): the
    results keep the whole tag either way.
    """
    name = f"RE_{tag}"
    return name if len(name) <= GAME_NAME_MAX else f"RE_run{number}"


class GameSetups:
    """The set-ups the bench puts in ``data/setups`` of LFS, as ``<CAR>_<name>.set``.

    ``name`` is :func:`game_name` of the tag. New files only, never over
    one that is there; :meth:`clear` removes the ones it wrote.
    """

    def __init__(self, lfs: Path, car: str) -> None:
        self.folder = lfs / "data" / "setups"
        self.car = car
        self.written: list[Path] = []

    def put(self, tag: str, setup: Any) -> str:
        """Write ``setup`` for LFS; returns the name LFS knows it by."""
        from lfs_telemetry.telemetry.setup_file import write_setup

        name = game_name(tag, len(self.written))
        path = self.folder / f"{self.car}_{name}.set"
        write_setup(path, setup)
        self.written.append(path)
        return name

    def clear(self) -> None:
        for path in self.written:
            path.unlink(missing_ok=True)


def _keep(out: Path, results: dict[str, Any]) -> None:
    out.mkdir(parents=True, exist_ok=True)
    (out / "results.json").write_text(json.dumps(results, indent=1), encoding="utf-8")


def sweep(args: argparse.Namespace) -> int:
    from lfs_telemetry.telemetry.setup_file import read_setup

    lfs, out = Path(args.lfs), Path(args.out)
    base = read_setup(args.base)
    variants = [variant for spec in args.vary for variant in parse_vary(spec)]
    game = GameSetups(lfs, args.car)
    link, started = connect(lfs)
    results: dict[str, Any] = {"car": args.car, "track": args.track, "controls": [], "runs": {}}
    try:
        names = {CONTROL: game.put("base", base)}
        names.update({v.tag: game.put(v.tag, with_variant(base, v)) for v in variants})
        for index, tag in enumerate(run_order(variants)):
            folder = out / f"{index:02d}_{tag}"
            times = run(
                link, lfs, args.car, args.track, names[tag], args.laps, folder, args.race_laps
            )
            print(f"{tag}: {[round(t, 3) for t in times]}", flush=True)
            if tag == CONTROL:
                results["controls"].append(times)
            else:
                results["runs"][tag] = times
            _keep(out, results)
    finally:
        game.clear()
        leave(link, started)
    print(report(out))
    return 0


def develop(args: argparse.Namespace) -> int:
    """The AI taken through the calibrations of the application, one stint each."""
    from lfs_telemetry.telemetry.setup_file import read_setup, write_setup

    lfs, out = Path(args.lfs), Path(args.out)
    setup = read_setup(args.base)
    game = GameSetups(lfs, args.car)
    link, started = connect(lfs)
    results: dict[str, Any] = {
        "car": args.car,
        "track": args.track,
        "controls": [],
        "runs": {},
        "steps": [],
    }

    def drive(index: int, tag: str, name: str, laps: int) -> tuple[Path, list[float]]:
        folder = out / f"{index:02d}_{tag}"
        times = run(link, lfs, args.car, args.track, name, laps, folder)
        print(f"{tag}: {[round(t, 3) for t in times]}", flush=True)
        return folder, times

    try:
        base = game.put("base", setup)
        stint, times = drive(0, CONTROL, base, args.laps)
        results["controls"].append(times)
        _keep(out, results)
        done, index = 0, 1
        while (following := next_step(flying_laps(stint), setup, done)) is not None:
            done, setup, changes = following
            tag = f"step{done}"
            with contextlib.suppress(FileExistsError):
                write_setup(out / f"{args.car}_RE_{tag}.set", setup)  # kept with the results
            stint, times = drive(index, tag, game.put(tag, setup), args.laps)
            results["runs"][tag] = times
            results["steps"].append({"tag": tag, "step": done, "changes": changes})
            _keep(out, results)
            index += 1
            if done >= 3:  # the last calibration is driven once
                break
        _stint, times = drive(index, CONTROL, base, args.laps)
        results["controls"].append(times)
        _keep(out, results)
    finally:
        game.clear()
        leave(link, started)
    print(report(out))
    return 0


def report(out: Path) -> str:
    """The table of a sweep or a development already run (and ``results.md`` beside it)."""
    results = json.loads((out / "results.json").read_text(encoding="utf-8"))
    rows, noise = compare(results["runs"], results["controls"])
    text = f"{results['car']} at {results['track']}, AI level {AI_LEVEL}, no wind\n\n"
    text += table(rows, results["controls"], noise)
    steps = results.get("steps") or []
    if steps:
        text += "\n\nWhat each calibration changed, on the set-up of the one before:\n"
        for step in steps:
            text += f"\n- {step['tag']}: " + "; ".join(step["changes"])
    (out / "results.md").write_text(text + "\n", encoding="utf-8")
    return text


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    commands = parser.add_subparsers(dest="command", required=True)
    one = commands.add_parser("sweep", help="run a sweep of set-up variants")
    one.add_argument("--lfs", required=True, help="the LFS folder (its owner has agreed)")
    one.add_argument("--car", required=True)
    one.add_argument("--track", required=True)
    one.add_argument("--base", required=True, help="the set-up file the variants are made from")
    one.add_argument("--vary", action="append", required=True, help="name=value[,value...]")
    one.add_argument("--laps", type=int, default=FLYING_LAPS)
    one.add_argument(
        "--race-laps",
        type=int,
        default=None,
        help="laps of the race LFS is told, when more than those captured: the fuel of a long race",
    )
    one.add_argument("--out", required=True)
    two = commands.add_parser("develop", help="take the AI through the calibrations")
    two.add_argument("--lfs", required=True, help="the LFS folder (its owner has agreed)")
    two.add_argument("--car", required=True)
    two.add_argument("--track", required=True)
    two.add_argument("--base", required=True, help="the set-up file the work starts from")
    two.add_argument("--laps", type=int, default=CALIBRATION_LAPS)
    two.add_argument("--out", required=True)
    three = commands.add_parser("table", help="the table of a sweep or a development already run")
    three.add_argument("out")
    args = parser.parse_args(argv)
    if args.command == "table":
        print(report(Path(args.out)))
        return 0
    return develop(args) if args.command == "develop" else sweep(args)


if __name__ == "__main__":
    raise SystemExit(main())
