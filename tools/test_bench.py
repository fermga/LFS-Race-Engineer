"""The test bench: the LFS AI as a test driver, one set-up change at a time.

A developer's tool, not part of the application (which reads nothing from
the game and writes nothing to it). It answers one question with the
stopwatch: what is a change of the set-up worth, in this car, on this
track, with a driver who always drives the same?

    python tools/test_bench.py sweep --lfs C:\\LFS --car XFG --track BL1 \\
        --base XFG_race.set --vary brake_balance_front_pct=68,70,74,76 --out bench\\brakes
    python tools/test_bench.py table bench\\brakes

A sweep is a row of runs, each a short race of the AI alone:

1. a warm-up run that is thrown away: the first run after LFS starts was
   measured 0.2 s slower than its own repetition;
2. the base set-up, the control;
3. each variant: the base with one value moved;
4. the base again. The variants are compared with the mean of the two
   controls, and the gap between the two controls is the noise of the day.

The AI is always at its highest level (:data:`AI_LEVEL`): a lesser one
leaves seconds on the table and shows nothing of the set-up, and two runs
at different levels cannot be compared.

What it does to LFS, and nothing else: it starts ``LFS.exe`` if it is not
running (and closes it again if it did), sends it text commands over
InSim, and puts the set-ups of the sweep in ``data/setups`` as
``<CAR>_RE_<tag>.set``, removing at the end the files it wrote. It never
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
#: Flying laps measured in a run; the lap from the grid is not one.
FLYING_LAPS = 3
#: A difference from the controls is real from this many seconds a lap,
#: when every lap of the run is on the same side of its control lap.
REAL_GAIN_S = 0.10
#: Seconds a lap may take before a run is given up.
LAP_BUDGET_S = 240.0
INSIM_PORT = 29999
#: Names of the runs that are not variants.
WARM_UP, CONTROL = "warm-up", "control"


# ---------------------------------------------------------------------------
# What to try
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Variant:
    """The base set-up with one value moved."""

    tag: str
    #: Argument of ``setup_file.with_values`` -> value; ``gear_N`` for a gear ratio.
    values: dict[str, float]


#: Short names for the tags of the set-up files (LFS lists them by name).
_SHORT = {
    "brake_strength_nm": "brk",
    "brake_balance_front_pct": "bal",
    "steering_lock_deg": "lock",
    "front_anti_roll_n_per_m": "farb",
    "rear_anti_roll_n_per_m": "rarb",
    "front_diff_power_lock_pct": "fdiff",
    "rear_diff_power_lock_pct": "rdiff",
    "final_drive": "final",
}


def parse_vary(spec: str) -> list[Variant]:
    """``name=v1,v2,...`` as one variant a value.

    ``name`` is an argument of ``setup_file.with_values`` or ``gear_N``.
    """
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
    """The runs of a sweep, in order: warm-up, control, the variants, control."""
    return [WARM_UP, CONTROL, *[variant.tag for variant in variants], CONTROL]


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
            return Lfs(), process
        except OSError:
            continue
    process.terminate()
    raise RuntimeError("LFS did not open InSim: is /insim allowed in this install?")


def session_commands(car: str, track: str, setup: str, laps: int) -> list[str]:
    """The commands that set up one run: the AI alone, at its highest level."""
    return [
        "/end",
        "/sp",
        f"/track {track}",
        f"/car {car}",
        f"/setup {setup}",
        f"/laps {laps + 2}",
        "/clear",
        f"/aiskill {AI_LEVEL}",
        "/ai",
    ]


def run(
    link: Lfs, lfs: Path, car: str, track: str, setup: str, laps: int, out: Path
) -> list[float]:
    """One run: set the session up, capture ``laps`` flying laps, leave. Returns their times."""
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("*.csv"):
        old.unlink()
    for command in session_commands(car, track, setup, laps):
        said = link.command(command)
        if command.startswith("/setup") and said:
            raise RuntimeError(f"LFS did not take the set-up {setup!r}: {said}")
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
    link.command("/ready")
    time.sleep(5.0)
    link.command("/view driver")
    while capture.poll() is None:
        link.listen(5.0)  # keeps the link alive while the AI drives
    link.command("/end")
    return lap_times(out)


def sweep(args: argparse.Namespace) -> int:
    from lfs_telemetry.telemetry.setup_file import read_setup, write_setup

    lfs, out = Path(args.lfs), Path(args.out)
    base = read_setup(args.base)
    variants = [variant for spec in args.vary for variant in parse_vary(spec)]
    folder = lfs / "data" / "setups"
    written: list[Path] = []

    def put(tag: str, setup: Any) -> str:
        path = folder / f"{args.car}_RE_{tag}.set"
        write_setup(path, setup)  # never over a file that is there
        written.append(path)
        return f"RE_{tag}"

    link, started = connect(lfs)
    results: dict[str, Any] = {"car": args.car, "track": args.track, "controls": [], "runs": {}}
    try:
        names = {CONTROL: put("base", base)}
        names.update({v.tag: put(v.tag, with_variant(base, v)) for v in variants})
        for index, tag in enumerate(run_order(variants)):
            setup = names[CONTROL] if tag in (WARM_UP, CONTROL) else names[tag]
            laps = 1 if tag == WARM_UP else args.laps
            times = run(link, lfs, args.car, args.track, setup, laps, out / f"{index:02d}_{tag}")
            print(f"{tag}: {[round(t, 3) for t in times]}", flush=True)
            if tag == CONTROL:
                results["controls"].append(times)
            elif tag != WARM_UP:
                results["runs"][tag] = times
            (out / "results.json").write_text(json.dumps(results, indent=1), encoding="utf-8")
    finally:
        for path in written:
            path.unlink(missing_ok=True)
        if started is not None:
            link.command("/exit")
        link.close()
    print(report(out))
    return 0


def report(out: Path) -> str:
    """The table of a sweep already run (and ``results.md`` beside its figures)."""
    results = json.loads((out / "results.json").read_text(encoding="utf-8"))
    rows, noise = compare(results["runs"], results["controls"])
    text = f"{results['car']} at {results['track']}, AI level {AI_LEVEL}\n\n"
    text += table(rows, results["controls"], noise)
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
    one.add_argument("--out", required=True)
    two = commands.add_parser("table", help="the table of a sweep already run")
    two.add_argument("out")
    args = parser.parse_args(argv)
    if args.command == "table":
        print(report(Path(args.out)))
        return 0
    return sweep(args)


if __name__ == "__main__":
    raise SystemExit(main())
