"""A scripted LFS session for capture tests: no sockets, no LFS.

:class:`Drive` writes the script of a drive on a round track: the fused
samples a capture would receive and, between them, the InSim packets LFS
would have sent (laid out as bytes with :mod:`tests._fake_insim` and parsed
by the real parsers into the real :class:`RaceContext`).

:class:`FakeLive` plays such a script in place of
:class:`~lfs_telemetry.telemetry.live.LiveTelemetry`, so the capture command
runs end to end, files included, without a network.
"""

from __future__ import annotations

import argparse
import asyncio
import math
import struct
from collections.abc import Callable
from pathlib import Path
from typing import Any, ClassVar

from lfs_telemetry.cli import _state
from lfs_telemetry.telemetry.live import TelemetrySample, snapshot_context
from lfs_telemetry.telemetry.protocol import insim as insim_module
from lfs_telemetry.telemetry.protocol.insim import RaceContext
from lfs_telemetry.telemetry.protocol.packets import (
    OutGaugePacket,
    OutSimPack2,
    OutSimPacket,
    OutSimWheel,
)
from tests._fake_insim import is_lap, is_npl, is_rst, is_sta, is_ver
from tests._wire import ISP, insim_packet

Step = Any  # a TelemetrySample, a callable run before the next sample, or an exception


def feed(ctx: RaceContext, *raws: bytes) -> None:
    """Fold InSim packets, given as wire bytes, into ``ctx``."""
    for raw in raws:
        ctx.update(insim_module._PACKET_PARSERS[raw[1]](raw))


def arrive(sample: TelemetrySample) -> TelemetrySample:
    """Freeze the context of ``sample`` now, as the listener does on arrival."""
    if sample.race_context is not None:
        sample.context = snapshot_context(sample.race_context)
    return sample


def is_spx(plid: int, split: int, stime: int) -> bytes:
    """``struct IS_SPX`` (InSim.txt)."""
    return insim_packet(
        ("byte", "Size", 16 // 4),
        ("byte", "Type", ISP["ISP_SPX"]),
        ("byte", "ReqI", 0),
        ("byte", "PLID", plid),
        ("unsigned", "STime", stime),
        ("unsigned", "ETime", stime),
        ("byte", "Split", split),
        ("byte", "Penalty", 0),
        ("byte", "NumStops", 0),
        ("byte", "Fuel200", 100),
    )


def is_pit(plid: int, *, laps_done: int = 1) -> bytes:
    """``struct IS_PIT`` (InSim.txt)."""
    return insim_packet(
        ("byte", "Size", 24 // 4),
        ("byte", "Type", ISP["ISP_PIT"]),
        ("byte", "ReqI", 0),
        ("byte", "PLID", plid),
        ("word", "LapsDone", laps_done),
        ("word", "Flags", 0),
        ("byte", "FuelAdd", 0),
        ("byte", "Penalty", 0),
        ("byte", "NumStops", 1),
        ("byte", "Sp3", 0),
        ("byte[4]", "Tyres", (2, 2, 2, 2)),
        ("unsigned", "Work", 0),
        ("unsigned", "Spare", 0),
    )


def new_context(*, plid: int = 1, track: bytes = b"BL1", car: bytes = b"XFG") -> RaceContext:
    """A context as it is once the client has connected and the car is on track."""
    ctx = RaceContext()
    ctx.connected = True
    feed(
        ctx,
        is_ver(),
        is_sta(track=track, view_plid=plid),
        is_rst(req_i=1, track=track),
        is_npl(plid, cname=car),
    )
    return ctx


def f32(value: float) -> float:
    """``value`` as LFS would send it: the nearest 32-bit float."""
    return struct.unpack("<f", struct.pack("<f", value))[0]


def _wheel(n: int) -> OutSimWheel:
    return OutSimWheel(
        susp_deflect_m=f32(0.05 + 0.001 * n),
        steer_rad=f32(0.0125 * n),
        x_force_n=100.5 * n,
        y_force_n=-200.25 * n,
        vertical_load_n=3000.0 + n,
        ang_vel_rads=90.5,
        lean_rel_road_rad=f32(-0.02),
        air_temp_c=60 + n,
        slip_fraction_byte=10 * n,
        touching=1,
        slip_ratio=0.03125 * n,
        tan_slip_angle=-0.015625 * n,
    )


def make_sample(
    time_ms: int,
    *,
    ruler_m: float | None = 0.0,
    travelled_m: float | None = None,
    speed_ms: float = 50.0,
    ctx: RaceContext | None = None,
    car: str = "XFG",
    fuel: float = 0.5,
    extended: bool = True,
) -> TelemetrySample:
    """One complete fused sample; ``extended`` adds the OutSimPack2 part."""
    angle = (ruler_m or 0.0) / 1000.0 * math.tau
    outsim = OutSimPacket(
        time_ms=time_ms,
        ang_vel=(0.0, 0.0, 0.125),
        heading=0.25,
        pitch=0.0,
        roll=0.0,
        accel=(0.5, 1.5, 9.75),
        vel=(0.0, f32(speed_ms), 0.0),
        pos=(round(100.0 * math.cos(angle) * 65536) / 65536, 12345 / 65536, 0.0),
    )
    outgauge = OutGaugePacket(
        time_ms=time_ms,
        car=car,
        flags=0,
        gear=3,
        player_id=1,
        speed_ms=f32(speed_ms),
        rpm=5000.0,
        turbo_bar=0.0,
        eng_temp_c=85.0,
        fuel=f32(fuel),
        oil_pressure_bar=4.0,
        oil_temp_c=95.0,
        dash_lights=0,
        show_lights=0,
        throttle=0.75,
        brake=0.0,
        clutch=0.0,
        display1="",
        display2="",
    )
    outsim2 = None
    if extended:
        outsim2 = OutSimPack2(
            opts=0x1FF,
            time_ms=time_ms,
            throttle=0.75,
            brake=0.0,
            input_steer=0.125,
            clutch=0.0,
            handbrake=0.0,
            gear=3,
            engine_ang_vel_rads=523.5,
            max_torque_at_vel_nm=140.25,
            current_lap_dist_m=f32((ruler_m or 0.0) if travelled_m is None else travelled_m),
            indexed_distance_m=f32(ruler_m) if ruler_m is not None else None,
            wheels=[_wheel(n) for n in (1, 2, 3, 4)],
            steer_torque_nm=-3.5,
        )
    return TelemetrySample(
        time_ms=time_ms, outsim=outsim, outgauge=outgauge, outsim2=outsim2, race_context=ctx
    )


class Drive:
    """The script of a drive round a track ``track_m`` long.

    The car covers ``step_m`` per sample, one sample every ``dt_ms``. The
    position is the track ruler (0 at the finish line). ``ctx`` is the one
    context every sample refers to, as in a live capture; pass ``ctx=None``
    for a capture without InSim.
    """

    def __init__(
        self,
        *,
        ctx: RaceContext | None = None,
        plid: int = 1,
        track_m: float = 1000.0,
        step_m: float = 5.0,
        dt_ms: int = 100,
        start_m: float = 900.0,
        t0_ms: int = 60_000,
        extended: bool = True,
        travelled_zero: bool = False,
    ) -> None:
        self.ctx = ctx
        self.plid = plid
        self.track_m = track_m
        self.step_m = step_m
        self.dt_ms = dt_ms
        self.pos_m = start_m
        self.time_ms = t0_ms
        self.extended = extended
        self.travelled_zero = travelled_zero
        self.steps: list[Step] = []
        self.samples: list[TelemetrySample] = []
        #: index (among the samples) of the first sample after each crossing
        self.crossings: list[int] = []
        self._lap_started_ms = t0_ms
        self._pending_packets: list[tuple[int, tuple[bytes, ...]]] = []

    # -- building blocks ---------------------------------------------------

    def packets(self, *raws: bytes, after: int = 0) -> Drive:
        """LFS sends ``raws`` once ``after`` more samples have been produced."""
        if self.ctx is None:
            return self
        if after <= 0:
            ctx = self.ctx
            self.steps.append(lambda: feed(ctx, *raws))
        else:
            self._pending_packets.append((len(self.samples) + after, raws))
        return self

    def do(self, action: Callable[[], None]) -> Drive:
        self.steps.append(action)
        return self

    def sample(self, *, speed_ms: float | None = None) -> TelemetrySample:
        """Emit one sample at the current position."""
        due = [p for p in self._pending_packets if p[0] <= len(self.samples)]
        for item in due:
            self._pending_packets.remove(item)
            self.packets(*item[1])
        speed = self.step_m / (self.dt_ms / 1000.0) if speed_ms is None else speed_ms
        one = make_sample(
            self.time_ms,
            ruler_m=self.pos_m,
            travelled_m=0.0 if self.travelled_zero else None,
            speed_ms=speed,
            ctx=self.ctx,
            extended=self.extended,
        )
        self.steps.append(one)
        self.samples.append(one)
        self.time_ms += self.dt_ms
        return one

    def wait(self, samples: int) -> Drive:
        """Stand still for ``samples`` samples."""
        for _ in range(samples):
            self.sample(speed_ms=0.0)
        return self

    def run(self, metres: float, *, lap_packet_lag: int = 2, lap_packet: bool = True) -> Drive:
        """Drive ``metres``; each finish crossing is followed by its IS_LAP.

        The IS_LAP arrives ``lap_packet_lag`` samples after the first sample
        past the line, with the time since the previous crossing (or since
        the start of the script).
        """
        for _ in range(round(metres / self.step_m)):
            self.sample()
            self.pos_m += self.step_m
            if self.pos_m >= self.track_m:
                self.pos_m -= self.track_m
                self.crossings.append(len(self.samples))
                lap_ms = self.time_ms - self._lap_started_ms
                self._lap_started_ms = self.time_ms
                if lap_packet:
                    self.packets(is_lap(self.plid, ltime=lap_ms), after=lap_packet_lag)
        return self

    def teleport(self, pos_m: float) -> Drive:
        self.pos_m = pos_m
        return self

    def restart(self, *, grid_m: float | None = None) -> Drive:
        """LFS restarts the race: IS_RST, and the car is back on the grid."""
        self.packets(is_rst(req_i=0))
        self.pos_m = self.track_m - 50.0 if grid_m is None else grid_m
        self._lap_started_ms = self.time_ms
        return self

    def arrivals(self):
        """Play the script: yield each sample as it would arrive."""
        for step in self.steps:
            if callable(step):
                step()
            else:
                yield arrive(step)

    def recorded(self) -> list[TelemetrySample]:
        """Play the whole script; return the samples, contexts frozen."""
        self.flush_packets()
        return list(self.arrivals())

    def flush_packets(self) -> Drive:
        """Deliver the packets still waiting for their sample."""
        for _, raws in self._pending_packets:
            self.packets(*raws)
        self._pending_packets.clear()
        return self


class FakeLive:
    """Plays a script where the capture expects a ``LiveTelemetry``.

    ``FakeLive.install(monkeypatch, steps, ctx)`` replaces the class the
    capture command instantiates. When the script is over ``samples()``
    ends, unless ``hang`` is set: then it waits, like a silent LFS, until
    the capture is cancelled.
    """

    steps: ClassVar[list[Step]] = []
    context: RaceContext | None = None
    hang = False
    created: ClassVar[list[FakeLive]] = []

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        self.args = args
        self.kwargs = kwargs
        self.entered = False
        self.exited = False
        type(self).created.append(self)

    @classmethod
    def install(
        cls,
        monkeypatch,
        steps: list[Step],
        ctx: RaceContext | None,
        *,
        hang: bool = False,
    ) -> type[FakeLive]:
        from lfs_telemetry.cli import capture as capture_module

        script = type("ScriptedLive", (cls,), {})
        script.steps = list(steps)
        script.context = ctx
        script.hang = hang
        script.created = []
        monkeypatch.setattr(capture_module, "LiveTelemetry", script)
        monkeypatch.setattr(_state, "STOP_REQUESTED", False)
        return script

    @property
    def race_context(self) -> RaceContext | None:
        return self.context

    async def __aenter__(self) -> FakeLive:
        self.entered = True
        return self

    async def __aexit__(self, *exc: object) -> None:
        self.exited = True

    async def start(self) -> None:
        self.entered = True

    async def stop(self) -> None:
        self.exited = True

    async def samples(self):
        for step in self.steps:
            if isinstance(step, BaseException):
                raise step
            if callable(step):
                step()
                continue
            yield arrive(step)
            await asyncio.sleep(0)
        if self.hang:
            await asyncio.Event().wait()


def capture_args(output: Path, **overrides: Any) -> argparse.Namespace:
    """The namespace ``lfs-telemetry capture`` builds, with its defaults."""
    values: dict[str, Any] = {
        "cmd": "capture",
        "output": output,
        "outsim_port": 4123,
        "outgauge_port": 4124,
        "outsim_opts": 0x1FF,
        "bind_host": None,
        "insim_host": "127.0.0.1",
        "insim_port": 29999,
        "insim_admin": "",
        "seconds": 0.0,
        "laps": 0,
        "warmup_laps": 0,
        "trim_out_lap": False,
        "per_lap": False,
        "no_aggregate": False,
        "include_out_lap": False,
        "wait_on_track": False,
        "debug_insim": False,
        "stop_file": None,
        "status_events": False,
        "live_file": None,
        "no_csv": False,
    }
    values.update(overrides)
    return argparse.Namespace(**values)


def data_rows(path: Path) -> list[str]:
    """The data lines of a telemetry CSV (no preamble, no header)."""
    lines = path.read_text(encoding="utf-8").splitlines()
    body = [line for line in lines if not line.startswith("#")]
    return body[1:]


def lap_files(folder: Path) -> dict[str, int]:
    """Rows of every per-lap file in ``folder``, by the ``lapNN`` in its name."""
    return {
        path.stem.rsplit("_", 1)[-1]: len(data_rows(path))
        for path in sorted(folder.glob("*_lap*.csv"))
    }


def column(path: Path, name: str) -> list[str]:
    """One column of a telemetry CSV, as written."""
    import csv

    with path.open(encoding="utf-8", newline="") as fp:
        lines = [line for line in fp if not line.startswith("#")]
    return [row[name] for row in csv.DictReader(lines)]
