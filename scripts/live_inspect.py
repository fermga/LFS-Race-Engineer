"""Live inspector: print what LFS is sending, refreshed four times a second.

Shows that:
  * OutSim (basic or extended) and OutGauge decode;
  * the per-wheel data (load, slip, temperature, contact) make sense and
    the wheels are told apart correctly (LFS sends RL, RR, FL, FR);
  * the InSim race context (track, weather, players) fills in.

Run with LFS in a session:
    python scripts/live_inspect.py
    python scripts/live_inspect.py --insim 127.0.0.1

``--refreshes N`` stops after N screens and ``--timeout S`` gives up when
LFS sends nothing for S seconds (exit code 1), for use in scripts.
"""

from __future__ import annotations

import argparse
import asyncio
import math
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from lfs_telemetry.telemetry.constants import (
    INSIM_DEFAULT_PORT,
    OUTGAUGE_DEFAULT_PORT,
    OUTSIM_DEFAULT_PORT,
)
from lfs_telemetry.telemetry.frames import world_to_car
from lfs_telemetry.telemetry.live import LiveTelemetry, TelemetrySample
from lfs_telemetry.telemetry.protocol.packets import (
    OSO_ALL,
    WHEEL_ORDER,
    WHEEL_ORDER_CANON,
    decode_dash_lights,
)

#: Keys of ``RaceContext.snapshot()`` the INSIM line shows. They are read
#: with ``snap[key]``: a key the snapshot no longer has is an error, not a
#: silent zero (the line used to print ``players=0`` for ever because the
#: key is ``num_players``).
SNAPSHOT_KEYS = ("track", "weather", "wind", "race_in_progress", "num_players", "lfs_version")


def gear_name(outgauge_gear: int) -> str:
    """OutGauge gear byte (0 = reverse, 1 = neutral, 2 = first) as R, N, 1, 2..."""
    return {0: "R", 1: "N"}.get(outgauge_gear, str(outgauge_gear - 1))


def fmt_wheels(pkt2) -> str:
    if pkt2 is None or pkt2.wheels is None:
        return "  (basic OutSim: no wheel data; set OutSim Opts 1ff)"
    by_name = dict(zip(WHEEL_ORDER, pkt2.wheels, strict=True))
    lines = ["  wheel   load_N   slip_ratio  slip_angle  air_C  touch  susp_mm"]
    for name in WHEEL_ORDER_CANON:
        w = by_name[name]
        lines.append(
            f"  {name:>5}  {w.vertical_load_n:7.1f}   {w.slip_ratio:+9.3f}  "
            f"{math.degrees(math.atan(w.tan_slip_angle)):+8.2f}°   {w.air_temp_c:4d}  "
            f"{w.touching:>5}  {w.susp_deflect_m * 1000:+7.2f}"
        )
    return "\n".join(lines)


def render(sample: TelemetrySample, count: int) -> str:
    """The screen for ``sample``, the ``count``-th one received."""
    lines = [f"=== LFS live inspector  (samples={count})  t={sample.time_ms} ms ==="]
    gauge, sim, sim2 = sample.outgauge, sample.outsim, sample.outsim2
    if gauge is not None:
        lit = ", ".join(decode_dash_lights(gauge.show_lights)) or "none"
        lines += [
            "",
            f"CAR  : {gauge.car!r:8}  gear={gear_name(gauge.gear):>2}  "
            f"speedometer={gauge.speed_ms * 3.6:6.1f} km/h  "
            f"rpm={gauge.rpm:6.0f}  fuel={gauge.fuel * 100:5.1f}%",
            f"INPUT: thr={gauge.throttle:.2f}  brk={gauge.brake:.2f}  clu={gauge.clutch:.2f}  "
            f"lamps lit: {lit}",
        ]
    if sim is not None:
        # OutSim sends world-frame vectors; the heading turns them into
        # what the car feels along its nose and to its right.
        # ("+ 0.0" keeps a rounded -0.00 from being printed with a minus sign.)
        a_long, a_lat = (
            round(float(v), 2) + 0.0 for v in world_to_car(sim.accel[0], sim.accel[1], sim.heading)
        )
        lines += [
            f"ACCEL: long={a_long:+6.2f}  lat(right)={a_lat:+6.2f}  "
            f"up={sim.accel[2]:+6.2f} m/s²   yaw_rate={sim.ang_vel[2]:+6.3f} rad/s (+ left)",
            f"POSE : heading={math.degrees(sim.heading):+6.1f}°  "
            f"pitch={math.degrees(sim.pitch):+5.2f}°  roll={math.degrees(sim.roll):+5.2f}°",
            f"POS  : x={sim.pos[0]:+8.2f}  y={sim.pos[1]:+8.2f}  z={sim.pos[2]:+7.2f} m   "
            f"ground speed={math.hypot(*sim.vel) * 3.6:6.1f} km/h",
        ]
    if sim2 is not None and sim2.current_lap_dist_m is not None:
        lines.append(
            f"DIST : driven={sim2.current_lap_dist_m:8.1f} m  "
            f"ruler={sim2.indexed_distance_m or 0.0:8.1f} m   "
            f"steer torque={sim2.steer_torque_nm or 0.0:+7.2f} Nm   "
            f"engine={(sim2.engine_ang_vel_rads or 0.0) * 60 / (2 * math.pi):6.0f} rpm"
        )
    lines += ["", "WHEELS:", fmt_wheels(sim2)]
    if sample.race_context is not None:
        snap = sample.race_context.snapshot()
        shown = {key: snap[key] for key in SNAPSHOT_KEYS}
        lines += [
            "",
            f"INSIM: track={shown['track']!r}  weather={shown['weather']}  wind={shown['wind']}  "
            f"race={shown['race_in_progress']}  players={shown['num_players']}  "
            f"lfs={shown['lfs_version']!r}",
        ]
    return "\n".join(lines)


async def run(
    insim_host: str | None,
    *,
    bind: str = "0.0.0.0",
    outsim_port: int = OUTSIM_DEFAULT_PORT,
    outgauge_port: int = OUTGAUGE_DEFAULT_PORT,
    insim_port: int = INSIM_DEFAULT_PORT,
    refreshes: int = 0,
    timeout_s: float = 0.0,
    out=None,
) -> int:
    """Print a screen every quarter of a second; 0 when stopped, 1 on a timeout."""
    out = out if out is not None else sys.stdout
    print("Waiting for LFS... (Ctrl-C to stop)", file=sys.stderr)
    async with LiveTelemetry(
        outsim_port=outsim_port,
        outgauge_port=outgauge_port,
        bind_host=bind,
        outsim_opts=OSO_ALL,
        insim_host=insim_host,
        insim_port=insim_port,
    ) as live:
        samples = live.samples()
        shown_at = 0.0
        received = shown = 0
        while True:
            try:
                sample = await asyncio.wait_for(anext(samples), timeout_s or None)
            except TimeoutError:
                print(
                    f"nothing from LFS for {timeout_s:g} s: check the OutSim and OutGauge "
                    f"settings in cfg.txt (ports {outsim_port} and {outgauge_port})",
                    file=sys.stderr,
                )
                return 1
            received += 1
            now = time.monotonic()
            if now - shown_at < 0.25:
                continue
            shown_at = now
            if out.isatty():
                print("\033[2J\033[H", end="", file=out)  # clear the screen
            print(render(sample, received), file=out, flush=True)
            shown += 1
            if refreshes and shown >= refreshes:
                return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    ap.add_argument("--insim", default=None, help="InSim host, e.g. 127.0.0.1 (off by default)")
    ap.add_argument("--insim-port", type=int, default=INSIM_DEFAULT_PORT)
    ap.add_argument("--outsim-port", type=int, default=OUTSIM_DEFAULT_PORT)
    ap.add_argument("--outgauge-port", type=int, default=OUTGAUGE_DEFAULT_PORT)
    ap.add_argument("--bind", default="0.0.0.0", help="address the UDP ports listen on")
    ap.add_argument("--refreshes", type=int, default=0, help="stop after this many screens")
    ap.add_argument("--timeout", type=float, default=0.0, help="give up after S seconds of silence")
    args = ap.parse_args(argv)
    try:
        return asyncio.run(
            run(
                args.insim,
                bind=args.bind,
                outsim_port=args.outsim_port,
                outgauge_port=args.outgauge_port,
                insim_port=args.insim_port,
                refreshes=args.refreshes,
                timeout_s=args.timeout,
            )
        )
    except KeyboardInterrupt:
        return 0
    except OSError as exc:  # port in use, InSim refused...
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
