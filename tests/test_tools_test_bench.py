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


def test_the_runs_of_a_sweep_start_with_a_warm_up_and_end_with_the_control():
    variants = bench.parse_vary("brake_balance_front_pct=70,74")
    assert bench.run_order(variants) == ["warm-up", "control", "bal70", "bal74", "control"]


def test_every_run_puts_the_ai_at_its_highest_level():
    commands = bench.session_commands("XFG", "BL1", "RE_base", 3)
    assert bench.AI_LEVEL == 5 and "/aiskill 5" in commands
    assert commands.index("/aiskill 5") < commands.index("/ai")
    assert "/setup RE_base" in commands and "/laps 5" in commands, "room after the laps measured"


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
    assert text.startswith("XFG at BL1, AI level 5")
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

    thread = threading.Thread(target=stand_in, daemon=True)
    thread.start()
    link = bench.Lfs(port=server.getsockname()[1])
    try:
        assert link.command("/aiskill 5", wait_s=1.0) == ["/aiskill 5"]
        with pytest.raises(ValueError):
            link.command("/echo " + "x" * 80)
    finally:
        link.close()
        thread.join(timeout=3)
        server.close()
    assert seen["hello"][:2] == bytes((11, 1)) and len(seen["hello"]) == 44
    assert seen["command"][:2] == bytes((17, 13)) and seen["command"][4:14] == b"/aiskill 5"
    assert seen["alive"] == struct.pack("<BBBB", 1, 3, 0, 0), "the keep-alive was answered"
