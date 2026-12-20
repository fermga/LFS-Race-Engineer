"""The test bench of the set-up work (``tools/test_bench.py``): what it plans and how it judges.

Nothing here starts LFS or touches its folder: the link is tried against
a stand-in on a port the system picks.
"""

from __future__ import annotations

import importlib.util
import json
import socket
import struct
import sys
import threading
from pathlib import Path

import pytest

from lfs_telemetry.telemetry.setup_file import parse_setup
from tests.test_setup_file import build_setup

_SPEC = importlib.util.spec_from_file_location(
    "test_bench", Path(__file__).resolve().parents[1] / "tools" / "test_bench.py"
)
assert _SPEC is not None and _SPEC.loader is not None
bench = importlib.util.module_from_spec(_SPEC)
sys.modules["test_bench"] = bench  # dataclasses look their module up by name
_SPEC.loader.exec_module(bench)


def test_a_sweep_is_planned_as_one_variant_a_value():
    variants = bench.parse_vary("brake_balance_front_pct=68,70,74")
    assert [v.tag for v in variants] == ["bal68", "bal70", "bal74"]
    assert variants[1].values == {"brake_balance_front_pct": 70.0}
    assert bench.parse_vary("gear_3=0.9")[0].tag == "gear30p9"
    assert bench.parse_vary("front_anti_roll_n_per_m=77400")[0].tag == "farb77400"
    assert bench.parse_vary("front_camber_deg=-3.8")[0].tag == "fcamm3p8"
    (both,) = bench.parse_vary("brake_balance_front_pct=80+brake_strength_nm=800")
    assert both.tag == "bal80_brk800"
    assert both.values == {"brake_balance_front_pct": 80.0, "brake_strength_nm": 800.0}
    moved = bench.with_variant(parse_setup(build_setup()), both)
    assert (moved.brake_balance_front_pct, moved.brake_strength_nm) == (80, 800.0)
    with pytest.raises(ValueError):
        bench.parse_vary("brake_balance_front_pct=78,80+brake_strength_nm=800")
    for bad in ("camber=1", "brake_balance_front_pct", "gear_x=1"):
        with pytest.raises(ValueError):
            bench.parse_vary(bad)


def test_a_variant_is_the_base_with_that_one_value():
    base = parse_setup(build_setup())
    balance = bench.with_variant(base, bench.parse_vary("brake_balance_front_pct=70")[0])
    assert balance.brake_balance_front_pct == 70 and balance.gears() == base.gears()
    gear = bench.with_variant(base, bench.parse_vary("gear_3=1.7")[0])
    assert gear.gear_ratios[2] == pytest.approx(1.7, abs=1e-3)
    assert gear.brake_balance_front_pct == base.brake_balance_front_pct


def test_every_setting_the_bench_names_is_one_the_set_up_file_takes():
    """A sweep of any part of the garage: pressures, springs, wings, the differential..."""
    base = parse_setup(build_setup())
    for name, short in bench._SHORT.items():
        value = "0.5" if "toe" in name else "1"  # a toe of a whole degree is past its range
        (variant,) = bench.parse_vary(f"{name}={value}")
        assert variant.tag == short + value.replace(".", "p")
        bench.with_variant(base, variant)  # a setting the file does not have would raise
    (compound,) = bench.parse_vary("front_tyre_type=1+rear_tyre_type=1")
    softer = bench.with_variant(base, compound)
    assert (softer.front.tyre_type, softer.rear.tyre_type, compound.tag) == (
        "R2",
        "R2",
        "ft1_rt1",
    )
    (pressure,) = bench.parse_vary("rear_pressure_kpa=165")
    moved = bench.with_variant(base, pressure)
    assert (moved.rear.pressure_left_kpa, moved.rear.pressure_right_kpa) == (165, 165)
    assert pressure.tag == "rp165"


def test_a_set_up_goes_to_lfs_under_a_name_it_takes(tmp_path: Path):
    """LFS takes no set-up name longer than 15 characters, and says so only at the run."""
    assert bench.GAME_NAME_MAX == 15
    assert bench.game_name("bal77_brk700", 3) == "RE_bal77_brk700", "15 characters: taken"
    (pressures,) = bench.parse_vary("front_pressure_kpa=149+rear_pressure_kpa=163")
    assert bench.game_name(pressures.tag, 1) == "RE_fp149_rp163"
    (three,) = bench.parse_vary(
        "front_camber_deg=-3.8+rear_camber_deg=-2.5+brake_balance_front_pct=70"
    )
    assert three.tag == "fcamm3p8_rcamm2p5_bal70", "the results keep the whole tag"
    assert bench.game_name(three.tag, 2) == "RE_run2"

    (tmp_path / "data" / "setups").mkdir(parents=True)
    game = bench.GameSetups(tmp_path, "XFG")
    base = parse_setup(build_setup())
    names = [game.put(tag, base) for tag in ("base", three.tag, "bal70", three.tag + "_brk700")]
    assert names == ["RE_base", "RE_run1", "RE_bal70", "RE_run3"]
    assert all(len(name) <= bench.GAME_NAME_MAX for name in names)
    assert sorted(p.name for p in (tmp_path / "data" / "setups").iterdir()) == [
        "XFG_RE_bal70.set",
        "XFG_RE_base.set",
        "XFG_RE_run1.set",
        "XFG_RE_run3.set",
    ]
    game.clear()
    assert list((tmp_path / "data" / "setups").iterdir()) == []


def test_the_runs_of_a_sweep_start_and_end_with_the_control():
    variants = bench.parse_vary("brake_balance_front_pct=70,74")
    assert bench.run_order(variants) == ["control", "bal70", "bal74", "control"]


def test_every_run_puts_the_ai_at_its_highest_level():
    commands = bench.session_commands("XFG", "BL1", "RE_base", 3)
    assert bench.AI_LEVEL == 5 and "/aiskill 5" in commands
    assert bench.WIND == 0 and commands.index("/wind 0") < commands.index("/ai")
    assert commands.index("/aiskill 5") < commands.index("/ai")
    assert "/setup RE_base" in commands and "/laps 5" in commands, "room after the laps measured"


def test_a_long_race_is_how_the_ai_is_given_a_full_tank():
    """The AI takes the fuel of the race LFS is told: three laps captured of a race of forty."""
    assert "/laps 40" in bench.session_commands("FZR", "BL1", "RE_base", 3, 40)
    # A race shorter than the laps captured would end before they are driven.
    assert "/laps 5" in bench.session_commands("FZR", "BL1", "RE_base", 3, 2)


def _lap(folder: Path, index: int, **meta) -> None:
    facts = {"lap_index": index, "complete": True, "lap_time_ms": 99_000 + index}
    facts.update(meta)
    (folder / f"run_20261220-000000_XFG_BL1_lap{index:02d}.csv").write_text(
        "# lfs-telemetry telemetry schema=1.1\n# meta " + json.dumps(facts) + "\ntime_ms\n0\n",
        encoding="utf-8",
    )


def test_the_laps_of_a_run_are_its_whole_flying_laps(tmp_path: Path):
    _lap(tmp_path, 0, complete=False)  # from the grid
    _lap(tmp_path, 2)
    _lap(tmp_path, 1)
    _lap(tmp_path, 3, complete=False, lap_time_ms=None)  # cut short
    (tmp_path / "run.csv").write_text("time_ms\n0\n", encoding="utf-8")  # the session file
    assert bench.lap_times(tmp_path) == [99.001, 99.002]
    assert bench.lap_times(tmp_path / "nothing") == []


def test_a_variant_is_judged_against_the_two_controls():
    controls = [[99.00, 98.90, 98.80], [99.04, 98.94, 98.84]]  # 0.04 s of noise
    runs = {
        "better": [98.80, 98.70, 98.62],
        "worse": [99.30, 99.20, 99.10],
        "same": [99.05, 98.90, 98.85],
        "mixed": [98.70, 99.10, 98.60],  # faster on the whole, but not every lap
        "short": [98.60],
    }
    rows, noise = bench.compare(runs, controls)
    assert noise == pytest.approx(0.04)
    by = {row.tag: row for row in rows}
    assert by["better"].verdict == "faster" and by["better"].delta_s == pytest.approx(
        -0.2133, abs=1e-3
    )
    assert by["worse"].verdict == "slower" and by["worse"].delta_s > 0.25
    assert by["same"].verdict == "" and abs(by["same"].delta_s) < 0.03
    assert by["mixed"].verdict == "", "a lap on the other side: not a result"
    assert by["short"].lap_deltas == pytest.approx((-0.42,)) and by["short"].verdict == "faster"
    with pytest.raises(ValueError):
        bench.compare(runs, [])


def test_a_gain_inside_the_noise_of_the_day_is_no_result():
    controls = [[99.00, 99.00, 99.00], [99.20, 99.20, 99.20]]  # the controls disagree by 0.2 s
    rows, noise = bench.compare({"change": [98.95, 98.95, 98.95]}, controls)
    assert noise == pytest.approx(0.2)
    assert rows[0].delta_s == pytest.approx(-0.15) and rows[0].verdict == ""


def test_the_table_of_a_sweep(tmp_path: Path):
    results = {
        "car": "XFG",
        "track": "BL1",
        "controls": [[99.0, 98.9, 98.8], [99.02, 98.92, 98.82]],
        "runs": {"bal74": [98.7, 98.6, 98.5]},
    }
    (tmp_path / "results.json").write_text(json.dumps(results), encoding="utf-8")
    text = bench.report(tmp_path)
    assert text.startswith("XFG at BL1, AI level 5, no wind")
    assert "| bal74 | 98.700 / 98.600 / 98.500 | 98.600 | -0.310 | faster |" in text
    assert "| control 2 | 99.020 / 98.920 / 98.820 | 98.920 | | |" in text
    assert "Noise (gap between the controls): 0.020 s a lap." in text
    assert (tmp_path / "results.md").read_text(encoding="utf-8") == text + "\n"


def test_the_ports_are_those_lfs_sends_to(tmp_path: Path):
    (tmp_path / "cfg.txt").write_text(
        "OutSim Mode 2\nOutSim Port 30002\nOutSim Opts 1ff\nOutGauge Port 30001\n",
        encoding="cp1252",
    )
    assert bench.cfg_ports(tmp_path) == (30002, 30001)
    (tmp_path / "cfg.txt").write_text("OutSim Port 0\nOutGauge Port 30001\n", encoding="cp1252")
    with pytest.raises(ValueError):
        bench.cfg_ports(tmp_path)


def test_a_command_is_sent_and_what_lfs_says_comes_back():
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.bind(("127.0.0.1", 0))
    server.listen(1)
    seen: dict[str, bytes] = {}

    def stand_in() -> None:
        peer, _address = server.accept()
        with peer:
            seen["hello"] = peer.recv(44)
            seen["command"] = peer.recv(68)
            said = b"/aiskill 5".ljust(128, b"\0")
            peer.sendall(struct.pack("<BBBBBBBB", 34, 11, 0, 0, 0, 0, 0, 0) + said)  # IS_MSO
            peer.sendall(struct.pack("<BBBB", 1, 3, 0, 0))  # keep-alive
            seen["alive"] = peer.recv(4)
            seen["state asked"] = peer.recv(4)
            state = bytearray(28)  # IS_STA: the wind is its last byte, the race its sixteenth
            state[0], state[1], state[27] = 7, 5, 2
            peer.sendall(bytes(state))
            peer.recv(4)
            peer.sendall(bytes(state))

    thread = threading.Thread(target=stand_in, daemon=True)
    thread.start()
    link = bench.Lfs(port=server.getsockname()[1])
    try:
        assert link.command("/aiskill 5", wait_s=1.0) == ["/aiskill 5"]
        assert link.wind() == 2, "the wind LFS has: a run is refused unless it is none"
        assert not link.racing(), "and no race under way"
        with pytest.raises(ValueError):
            link.command("/echo " + "x" * 80)
    finally:
        link.close()
        thread.join(timeout=3)
        server.close()
    assert seen["hello"][:2] == bytes((11, 1)) and len(seen["hello"]) == 44
    assert seen["command"][:2] == bytes((17, 13)) and seen["command"][4:14] == b"/aiskill 5"
    assert seen["alive"] == struct.pack("<BBBB", 1, 3, 0, 0), "the keep-alive was answered"
    assert seen["state asked"] == struct.pack("<BBBB", 1, 3, 2, 7)


# ---------------------------------------------------------------------------
# A development: the driver taken through the calibrations
# ---------------------------------------------------------------------------


def _stint(*, front_locks: bool = False, understeers: bool = False) -> list:
    from tests.test_setup_advice import _lap as lap
    from tests.test_setup_advice import _on, _progressive, _understeering

    built = _understeering() if understeers else lap(throttle=_progressive((600, 800), peak=1.0))
    if front_locks:
        built._enriched_cache = built._enriched_cache.assign(
            brake=_progressive((400, 500)), wheel_FR_lockup=_on((450, 480))
        )
    return [built, built, built]


def test_the_next_step_is_what_the_application_proposes_for_the_stint():
    base = parse_setup(build_setup())  # 64 % of the braking to the front
    step, first, changes = bench.next_step(_stint(front_locks=True, understeers=True), base, 0)
    assert step == 1 and first.brake_balance_front_pct == 62
    assert first.front.anti_roll_n_per_m == base.front.anti_roll_n_per_m, "left for its step"
    assert changes == ["brake balance: 64 -> 62 %"]

    step, second, changes = bench.next_step(_stint(understeers=True), first, 1)
    assert step == 2 and second.brake_balance_front_pct == 62
    assert second.front.anti_roll_n_per_m == pytest.approx(0.9 * base.front.anti_roll_n_per_m, 1e-3)
    assert len(changes) == 1 and changes[0].startswith("front anti roll: ")

    assert bench.next_step(_stint(), second, 2) is None, "nothing more to ask for"


def test_a_development_drives_each_calibration_between_two_controls(tmp_path: Path, monkeypatch):
    lfs, out = tmp_path / "LFS", tmp_path / "out"
    (lfs / "data" / "setups").mkdir(parents=True)
    given = tmp_path / "XFG_mine.set"
    given.write_bytes(build_setup())
    driven: list[tuple[str, str, int, list[str]]] = []
    stints = {
        "00_control": _stint(front_locks=True, understeers=True),
        "01_step1": _stint(understeers=True),
        "02_step2": _stint(),
    }

    said: list[str] = []

    class Link:
        def command(self, text: str, wait_s: float = 1.0) -> list[str]:
            said.append(text)
            return []

        def close(self) -> None:
            said.append("closed")

    def run(link, folder, car, track, setup, laps, where):
        in_game = sorted(p.name for p in (folder / "data" / "setups").iterdir())
        driven.append((where.name, setup, laps, in_game))
        return [99.0 - 0.1 * len(driven)] * laps

    monkeypatch.setattr(bench, "connect", lambda _lfs: (Link(), object()))
    monkeypatch.setattr(bench, "run", run)
    monkeypatch.setattr(bench, "flying_laps", lambda folder: stints[folder.name])
    where = ["--lfs", str(lfs), "--base", str(given), "--out", str(out)]
    assert bench.main(["develop", "--car", "XFG", "--track", "BL1", *where]) == 0
    assert [(name, setup, laps) for name, setup, laps, _files in driven] == [
        ("00_control", "RE_base", 5),  # no warm-up run: every run counts
        ("01_step1", "RE_step1", 5),
        ("02_step2", "RE_step2", 5),
        ("03_control", "RE_base", 5),
    ]
    assert driven[2][3] == ["XFG_RE_base.set", "XFG_RE_step1.set", "XFG_RE_step2.set"]
    assert list((lfs / "data" / "setups").iterdir()) == [], "what it wrote in the game is removed"
    assert said[-2:] == ["/exit", "closed"], "it started LFS, so it closes it"

    results = json.loads((out / "results.json").read_text(encoding="utf-8"))
    assert list(results["runs"]) == ["step1", "step2"] and len(results["controls"]) == 2
    assert [step["step"] for step in results["steps"]] == [1, 2]
    kept = parse_setup((out / "XFG_RE_step2.set").read_bytes())
    assert kept.brake_balance_front_pct == 62
    text = (out / "results.md").read_text(encoding="utf-8")
    assert "- step1: brake balance: 64 -> 62 %" in text and "| step2 |" in text


def test_lfs_is_not_left_open_when_the_link_is_lost(monkeypatch):
    sent: list[tuple[int, str]] = []

    class Lost:
        port = 4242

        def command(self, text: str, wait_s: float = 1.0) -> list[str]:
            raise ConnectionAbortedError("gone")

        def close(self) -> None:
            raise OSError("gone")

    class Fresh:
        def __init__(self, port: int) -> None:
            self.port = port

        def command(self, text: str, wait_s: float = 1.0) -> list[str]:
            sent.append((self.port, text))
            return []

    monkeypatch.setattr(bench, "Lfs", Fresh)
    bench.leave(Lost(), None)  # LFS was running before: it is left as it was
    assert sent == []
    bench.leave(Lost(), object())  # the bench started it: it closes it, over a new link
    assert sent == [(4242, "/exit")]


def test_a_run_lfs_did_not_take_the_wind_off_for_is_refused(tmp_path: Path):
    class Windy:
        def command(self, text: str, wait_s: float = 1.0) -> list[str]:
            return []

        def wind(self) -> int:
            return 1

    with pytest.raises(RuntimeError, match="wind"):
        bench.run(Windy(), tmp_path, "XFG", "BL1", "RE_base", 3, tmp_path / "run")


def test_a_race_lfs_does_not_start_is_said_at_once(tmp_path: Path, monkeypatch):
    (tmp_path / "cfg.txt").write_text("OutSim Port 30002\nOutGauge Port 30001\n", encoding="cp1252")
    stopped: list[str] = []

    class Capture:
        def terminate(self) -> None:
            stopped.append("capture")

    class InTheGarage:
        def command(self, text: str, wait_s: float = 1.0) -> list[str]:
            return ["/ready: only on the set-up screen"] if text == "/ready" else []

        def wind(self) -> int:
            return 0

        def racing(self) -> bool:
            return False

    monkeypatch.setattr(bench.subprocess, "Popen", lambda *_args, **_kw: Capture())
    monkeypatch.setattr(bench.time, "sleep", lambda _s: None)
    with pytest.raises(RuntimeError, match="only on the set-up screen"):
        bench.run(InTheGarage(), tmp_path, "XFG", "BL1", "RE_base", 3, tmp_path / "run")
    assert stopped == ["capture"], "the capture is not left waiting for laps"
