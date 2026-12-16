"""Smoke tests of the stand-alone scripts and tools (ERR-38).

Each one is run to the end, without a window, on a capture written here
with the application's own writer and on a bundled synthetic lap. They
all used to stop on the first line of a current capture: they read the
file without skipping its comment lines, so ``time_ms`` did not exist.

The plots need matplotlib (the optional ``scripts`` extra) and are
skipped without it; the report and the two live tools need nothing else.
"""

from __future__ import annotations

import contextlib
import importlib.util
import json
import socket
import struct
import sys
import threading
from pathlib import Path

import numpy as np
import pytest

from lfs_telemetry.telemetry import LapTelemetry
from lfs_telemetry.telemetry.constants import GRAVITY
from lfs_telemetry.telemetry.protocol.insim import RaceContext
from lfs_telemetry.telemetry.protocol.packets import InSimNewPlayer, InSimState
from lfs_telemetry.telemetry.replay import SCHEMA_COLUMNS
from tests._capture_file import (
    LATERAL_MPS2,
    circle_samples,
    pack_outgauge,
    pack_outsim2,
    write_capture,
)

REPO = Path(__file__).resolve().parents[1]
BUNDLED_LAP = REPO / "assets" / "synthetic_BL1_FBM_lap01.csv"
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"


def _load(relative: str):
    """Import a script of the repository by path, as ``python <path>`` would."""
    path = REPO / relative
    spec = importlib.util.spec_from_file_location(f"{path.stem}_under_test", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def capture(tmp_path_factory) -> Path:
    """A capture in today's format: a car lapping a circle clockwise."""
    return write_capture(tmp_path_factory.mktemp("capture") / "circle_XFG_lap01.csv")


@pytest.fixture(params=["capture", "bundled"])
def lap_csv(request, capture) -> Path:
    return capture if request.param == "capture" else BUNDLED_LAP


@pytest.fixture
def agg():
    """matplotlib on the backend that draws to memory; skip without matplotlib."""
    matplotlib = pytest.importorskip("matplotlib")
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    yield plt
    plt.close("all")


def _assert_pngs(folder: Path, names: list[str]) -> None:
    assert sorted(p.name for p in folder.iterdir()) == sorted(names)
    for name in names:
        data = (folder / name).read_bytes()
        assert data.startswith(PNG_MAGIC) and len(data) > 10_000, name


# ---------------------------------------------------------------------------
# The viewers
# ---------------------------------------------------------------------------


def test_capture_starts_with_comment_lines_a_plain_read_trips_on(capture):
    """What broke the scripts: the first line of a capture is not the header."""
    import pandas as pd

    assert capture.read_text(encoding="utf-8").startswith("# lfs-telemetry telemetry schema=")
    # Depending on what the comment lines contain, a plain read either fails
    # outright or returns a table without the real columns.
    try:
        columns = list(pd.read_csv(capture, nrows=5).columns)
    except pd.errors.ParserError:
        columns = []
    assert "time_ms" not in columns


def test_motec_view_writes_its_three_figures(agg, lap_csv, tmp_path, capsys):
    script = _load("scripts/motec_view.py")
    out = tmp_path / "figures"
    assert script.main([str(lap_csv), "--output", str(out / "lap"), "--no-show"]) == 0
    _assert_pngs(out, ["lap_lap.png", "lap_gg.png", "lap_map.png"])
    assert capsys.readouterr().err == ""
    assert agg.get_fignums() == []  # nothing left open


def test_motec_view_g_g_diagram_is_in_the_car_frame(agg, capture):
    script = _load("scripts/motec_view.py")
    df = LapTelemetry.from_csv(capture).enriched
    fig = script.plot_gg(agg, df, "circle")
    ax = fig.axes[0]
    points = np.asarray(ax.collections[0].get_offsets())
    # A right-hand corner at constant speed is one spot on the right of
    # the diagram; drawn from the world components it was a full circle.
    assert points[:, 0] == pytest.approx(LATERAL_MPS2 / GRAVITY, abs=1e-3)
    assert points[:, 1] == pytest.approx(0.0, abs=1e-3)
    assert "Lateral" in ax.get_xlabel() and "Longitudinal" in ax.get_ylabel()
    # The trace panel shows the same two channels, and the gear of the dashboard.
    lap = script.plot_lap(agg, df, "circle")
    accel = next(a for a in lap.axes if "Acceleration" in a.get_ylabel())
    by_label = {line.get_label(): line.get_ydata() for line in accel.lines}
    lateral = next(v for k, v in by_label.items() if k.startswith("Lateral"))
    longitudinal = next(v for k, v in by_label.items() if k.startswith("Longitudinal"))
    assert lateral == pytest.approx(LATERAL_MPS2 / GRAVITY, abs=1e-3)
    assert longitudinal == pytest.approx(0.0, abs=1e-3)
    gear = next(a for a in lap.axes if a.get_ylabel().startswith("Gear"))
    assert set(gear.lines[0].get_ydata()) == {3.0}  # OutGauge byte 4 is third gear


def test_wheel_view_writes_its_three_figures(agg, lap_csv, tmp_path, capsys):
    script = _load("scripts/wheel_view.py")
    out = tmp_path / "figures"
    assert script.main([str(lap_csv), "--output", str(out / "lap.png"), "--no-show"]) == 0
    _assert_pngs(out, ["lap_wheels.png", "lap_friction.png", "lap_balance.png"])
    assert capsys.readouterr().err == ""


def test_wheel_view_friction_circle_has_lateral_across_and_longitudinal_up(agg, capture):
    script = _load("scripts/wheel_view.py")
    df = LapTelemetry.from_csv(capture).enriched
    fig = script.plot_friction_circles(agg, df, "circle")
    panels = {ax.get_title(): ax for ax in fig.axes if ax.get_title()}
    assert list(panels) == ["FL", "FR", "RL", "RR"]
    for wheel, ax in panels.items():
        assert "Lateral" in ax.get_xlabel() and "Longitudinal" in ax.get_ylabel()
        points = np.asarray(ax.collections[0].get_offsets())
        load = df[f"wheel_{wheel}_vertical_load_n"].iloc[0]
        # Cornering to the right: each tyre pushes right (x > 0) with about
        # the car's lateral acceleration over g, and far less along itself.
        assert points[:, 0] == pytest.approx(LATERAL_MPS2 / GRAVITY, rel=0.03), wheel
        assert np.abs(points[:, 1]).max() < 0.2, wheel
        assert points[0, 0] == pytest.approx(df[f"wheel_{wheel}_tyre_lat_force_n"].iloc[0] / load)
    # The force panels are the tyre's own forces, named as the registry names them.
    wheels = script.plot_wheels(agg, df, "circle")
    labels = [ax.get_ylabel() for ax in wheels.axes]
    assert any(text.startswith("Tyre long. force [N]") for text in labels)
    assert any(text.startswith("Tyre lat. force [N]") for text in labels)
    assert script.rolling_radius_m(df) == pytest.approx(0.28, abs=0.005)


def test_full_lap_plots_writes_the_pack(agg, lap_csv, tmp_path, capsys):
    tool = _load("tools/full_lap_plots.py")
    out = tmp_path / "plots"
    assert tool.main([str(lap_csv), str(out)]) == 0
    stem = lap_csv.stem
    kinds = (
        "01_inputs",
        "02_gg",
        "03_friction",
        "04_loads",
        "05_load_transfer",
        "06_yaw",
        "07_tyre_work",
        "08_map",
        "09_steering_ffb",  # was skipped: it looked for the old ffb_load_pct
    )
    _assert_pngs(out, [f"{stem}_{kind}.png" for kind in kinds])
    assert capsys.readouterr().err == ""
    assert agg.get_fignums() == []


def test_full_lap_report_lists_every_channel(lap_csv, tmp_path, capsys):
    tool = _load("tools/full_lap_report.py")
    assert tool.main([str(lap_csv), str(tmp_path)]) == 0
    text = (tmp_path / f"{lap_csv.stem}_full_report.md").read_text(encoding="utf-8")
    data = json.loads((tmp_path / f"{lap_csv.stem}_full_report.json").read_text(encoding="utf-8"))
    lap = LapTelemetry.from_csv(lap_csv)
    # The column count comes from the schema, not from a number in the tool.
    assert data["schema_columns"] == len(SCHEMA_COLUMNS)
    assert data["capture_columns"] == len(SCHEMA_COLUMNS)
    assert f"{len(SCHEMA_COLUMNS)} of the {len(SCHEMA_COLUMNS)} in the schema" in text
    assert data["derived_columns"] == len(lap.enriched.columns) - len(lap.raw.columns)
    assert data["rows"] == len(lap.raw)
    # Every column of the capture and of the enrichment has its line and its numbers.
    for column in lap.enriched.columns:
        assert f"| `{column}` |" in text, column
        assert column in data["channel_stats"], column
    assert data["channel_stats"]["ffb_load_ratio"]["n"] == len(lap.raw)
    assert "ffb_load_pct" not in text
    # Peaks are car-frame accelerations.
    assert data["peak_lat_g"] == pytest.approx(lap.summary["peak_lat_g"])
    assert capsys.readouterr().err == ""


def test_full_lap_report_peaks_on_a_known_corner(capture, tmp_path):
    tool = _load("tools/full_lap_report.py")
    _text, data = tool.build_report(capture)
    assert data["peak_lat_g"] == pytest.approx(LATERAL_MPS2 / GRAVITY, abs=1e-3)
    assert data["peak_long_g"] == pytest.approx(0.0, abs=1e-3)
    assert data["sample_hz"] == pytest.approx(100.0)
    assert data["track_length_m"] == pytest.approx(2.0 * np.pi * 50.0, abs=0.5)


@pytest.mark.parametrize(
    "relative",
    [
        "scripts/motec_view.py",
        "scripts/wheel_view.py",
        "tools/full_lap_plots.py",
        "tools/full_lap_report.py",
    ],
)
def test_a_file_that_is_not_there_is_reported_not_raised(relative, tmp_path, capsys):
    script = _load(relative)
    missing = tmp_path / "nowhere.csv"
    args = [str(missing), str(tmp_path / "out")] if relative.startswith("tools") else [str(missing)]
    if relative.startswith("scripts"):
        args += ["--no-show"]
    assert script.main(args) == 1
    assert "nowhere.csv" in capsys.readouterr().err


# ---------------------------------------------------------------------------
# live_inspect
# ---------------------------------------------------------------------------


def _insim_state(track: bytes, weather: int, wind: int) -> bytes:
    """An IS_STA packet (28 bytes) as InSim 10 sends it."""
    body = struct.pack("<fH8B", 1.0, 0, 0, 1, 2, 2, 0, 1, 0, 5)
    return bytes([7, 5, 0, 0]) + body + struct.pack("<2B6s2B", 0, 0, track, weather, wind)


def _insim_new_player(plid: int, name: bytes) -> bytes:
    """An IS_NPL packet (76 bytes)."""
    body = struct.pack("<BBH24s8s4s16s", 0, 0, 0, name, b"", b"XFG", b"")
    # Tyres[4], H_Mass, H_TRes, Model, Pass, RWAdj, FWAdj, Sp2, Sp3, SetF,
    # NumP, Config, Fuel. NumP must not be 0: that marks a join request,
    # which is not a car on the track.
    tail = bytearray(16)
    tail[13] = plid
    return bytes([19, 21, 1, plid]) + body + bytes(tail)


def test_live_inspect_screen_reads_the_packets_as_they_are():
    script = _load("scripts/live_inspect.py")
    context = RaceContext()
    for packet in (
        InSimState.parse(_insim_state(b"BL1", 1, 2)),
        InSimNewPlayer.parse(_insim_new_player(1, b"one")),
        InSimNewPlayer.parse(_insim_new_player(2, b"two")),
    ):
        context.update(packet)
    # Every key the screen reads is one the snapshot has.
    assert set(script.SNAPSHOT_KEYS) <= set(context.snapshot())

    sample = circle_samples(1)[0]
    sample.race_context = context
    screen = script.render(sample, 7)
    assert "samples=7" in screen
    # The line used to say players=0 whatever the session: it read a key
    # the snapshot does not have.
    assert "players=2" in screen
    assert "track='BL1'" in screen and "weather=1" in screen and "wind=2" in screen
    # Acceleration in the car frame: this sample is a pure right-hander.
    assert f"long= +0.00  lat(right)= {LATERAL_MPS2:+.2f}" in screen
    assert "gear= 3" in screen and "'XFG'" in screen
    # Wheels by name, front ones first, with the loads the packet has for them.
    rows = [
        line.split() for line in screen.splitlines() if line.strip()[:2] in {"FL", "FR", "RL", "RR"}
    ]
    assert [row[0] for row in rows] == ["FL", "FR", "RL", "RR"]
    assert [float(row[1]) for row in rows] == [3800.0, 2000.0, 2800.0, 1000.0]


def test_live_inspect_screen_without_insim_or_wheel_data():
    script = _load("scripts/live_inspect.py")
    sample = circle_samples(1)[0]
    sample.race_context = None
    sample.outsim2 = None
    screen = script.render(sample, 1)
    assert "INSIM" not in screen and "basic OutSim" in screen and "ACCEL" in screen
    assert script.gear_name(0) == "R" and script.gear_name(1) == "N" and script.gear_name(2) == "1"


def _free_udp_ports(count: int) -> list[int]:
    """Ports nobody listens on right now, on the loopback interface."""
    holders = [socket.socket(socket.AF_INET, socket.SOCK_DGRAM) for _ in range(count)]
    try:
        for holder in holders:
            holder.bind(("127.0.0.1", 0))
        return [holder.getsockname()[1] for holder in holders]
    finally:
        for holder in holders:
            holder.close()


@contextlib.contextmanager
def _lfs_sending_to(outsim_port: int, outgauge_port: int):
    """Send OutSim and OutGauge datagrams of the circle until the block ends."""
    stop = threading.Event()

    def send() -> None:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            for sample in circle_samples(6000):
                if stop.wait(0.005):
                    return
                sock.sendto(pack_outsim2(sample), ("127.0.0.1", outsim_port))
                sock.sendto(pack_outgauge(sample), ("127.0.0.1", outgauge_port))

    thread = threading.Thread(target=send, daemon=True)
    thread.start()
    try:
        yield
    finally:
        stop.set()
        thread.join(timeout=5.0)


def test_live_inspect_runs_on_packets_from_the_wire(capsys):
    script = _load("scripts/live_inspect.py")
    outsim, outgauge = _free_udp_ports(2)
    args = ["--bind", "127.0.0.1", "--outsim-port", str(outsim), "--outgauge-port", str(outgauge)]
    with _lfs_sending_to(outsim, outgauge):
        assert script.main([*args, "--refreshes", "2", "--timeout", "20"]) == 0
    out = capsys.readouterr().out
    assert out.count("=== LFS live inspector") == 2
    assert "CAR  : 'XFG'" in out and "WHEELS:" in out and "lat(right)= +8.00" in out
    assert "\033[" not in out  # the screen is only cleared on a terminal


def test_live_inspect_gives_up_when_lfs_is_silent(capsys):
    script = _load("scripts/live_inspect.py")
    outsim, outgauge = _free_udp_ports(2)
    args = ["--bind", "127.0.0.1", "--outsim-port", str(outsim), "--outgauge-port", str(outgauge)]
    assert script.main([*args, "--timeout", "0.3"]) == 1
    assert "nothing from LFS" in capsys.readouterr().err


# ---------------------------------------------------------------------------
# sniff_udp
# ---------------------------------------------------------------------------


def test_sniff_udp_counts_what_arrives_on_each_port():
    script = _load("scripts/sniff_udp.py")
    sockets = {
        "OutSim": script.open_udp(0, "127.0.0.1"),
        "OutGauge": script.open_udp(0, "127.0.0.1"),
    }
    try:
        samples = circle_samples(3)
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sender:
            for sample in samples:
                sender.sendto(pack_outsim2(sample), sockets["OutSim"].getsockname())
            sender.sendto(pack_outgauge(samples[0]), sockets["OutGauge"].getsockname())
        lines: list[str] = []
        seen = script.sniff(sockets, duration_s=1.2, report=lines.append)
    finally:
        for sock in sockets.values():
            sock.close()
    assert seen == {
        "OutSim": {"count": 3, "sizes": {280}},
        "OutGauge": {"count": 1, "sizes": {92}},
    }
    assert lines and "OutSim:     3 pkts sizes=[280]" in lines[-1]


def test_sniff_udp_runs_to_the_end_and_says_when_a_port_is_taken(capsys):
    script = _load("scripts/sniff_udp.py")
    outsim, outgauge = _free_udp_ports(2)
    ports = ["--bind", "127.0.0.1", "--outsim-port", str(outsim), "--outgauge-port", str(outgauge)]
    assert script.main([*ports, "--duration", "0.2"]) == 0
    assert "total   OutSim:     0 pkts sizes=[]" in capsys.readouterr().out
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as busy:
        busy.bind(("127.0.0.1", outsim))
        assert script.main([*ports, "--duration", "0.2"]) == 1
    assert "error:" in capsys.readouterr().err
