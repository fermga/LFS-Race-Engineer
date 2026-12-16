"""A capture file as the application writes it today, for tests of its readers.

:func:`write_capture` builds OutSim / OutGauge samples of a car lapping a
small circle and hands them to the project's own writer
(``replay.write_csv_replay``), so the file has whatever preamble and
columns a capture has now: a reader that only copes with an older layout
fails on it.

The motion follows the LFS conventions (world-frame vectors, heading
anticlockwise from +Y, wheels RL, RR, FL, FR with forces in car axes).
It is a clockwise circle, so every sample is a right-hand corner: the
car-frame lateral acceleration is ``speed**2 / radius`` to the right and
the longitudinal one is zero, whatever way the car points.
"""

from __future__ import annotations

import math
import struct
from pathlib import Path

from lfs_telemetry.telemetry.live import TelemetrySample
from lfs_telemetry.telemetry.protocol.insim import RaceContext
from lfs_telemetry.telemetry.protocol.packets import (
    OSO_ALL,
    WHEEL_ORDER,
    OutGaugePacket,
    OutSimPack2,
    OutSimPacket,
    OutSimWheel,
)
from lfs_telemetry.telemetry.replay import write_csv_replay

RADIUS_M = 50.0
SPEED_MS = 20.0
LATERAL_MPS2 = SPEED_MS**2 / RADIUS_M  # 8 m/s², to the right
MASS_KG = 975.0  # the XFG of the car table
STEER_RAD = -0.05  # road wheels turned to the right


def circle_samples(
    count: int = 2000, *, step_ms: int = 10, car: str = "XFG"
) -> list[TelemetrySample]:
    """``count`` samples of a car lapping a 50 m circle clockwise at 20 m/s.

    The default is 20 s at 100 Hz: a lap and a quarter, so the ruler and
    the driven distance both restart once in the capture.
    """
    context = RaceContext()
    context.track = "XX1"  # no racing-line table: the track channels stay out
    lap_m = 2.0 * math.pi * RADIUS_M
    samples = []
    for i in range(count):
        time_ms = 30_000 + i * step_ms
        seconds = i * step_ms / 1000.0
        angle = 0.3 - SPEED_MS / RADIUS_M * seconds  # where the car is on the circle
        east, north = math.cos(angle), math.sin(angle)
        vel = (SPEED_MS * north, -SPEED_MS * east, 0.0)
        basic = OutSimPacket(
            time_ms=time_ms,
            ang_vel=(0.0, 0.0, -SPEED_MS / RADIUS_M),
            heading=math.atan2(-vel[0], vel[1]),  # the nose along the velocity
            pitch=0.0,
            roll=-0.02,
            accel=(-LATERAL_MPS2 * east, -LATERAL_MPS2 * north, 0.0),  # towards the centre
            vel=vel,
            pos=(RADIUS_M * east, RADIUS_M * north, 0.0),
        )
        wheels = []
        for name in WHEEL_ORDER:
            front, left = name[0] == "F", name[1] == "L"
            load = (2900.0 if front else 1900.0) + (900.0 if left else -900.0)
            share = load / 9600.0
            wheels.append(
                OutSimWheel(
                    susp_deflect_m=load / 40_000.0,
                    steer_rad=STEER_RAD if front else 0.0,
                    x_force_n=share * MASS_KG * LATERAL_MPS2,  # to the right
                    y_force_n=150.0 if front else -20.0,  # front-wheel drive
                    vertical_load_n=load,
                    ang_vel_rads=SPEED_MS / 0.28,
                    lean_rel_road_rad=0.02,
                    air_temp_c=40 + (5 if front else 0),
                    slip_fraction_byte=120,
                    touching=1,
                    slip_ratio=0.01 if front else -0.001,
                    tan_slip_angle=0.05,
                )
            )
        extended = OutSimPack2(
            opts=OSO_ALL,
            time_ms=time_ms,
            ang_vel=basic.ang_vel,
            heading=basic.heading,
            pitch=basic.pitch,
            roll=basic.roll,
            accel=basic.accel,
            vel=basic.vel,
            pos=basic.pos,
            throttle=0.4,
            brake=0.0,
            input_steer=STEER_RAD,
            clutch=0.0,
            handbrake=0.0,
            gear=4,
            engine_ang_vel_rads=450.0,
            max_torque_at_vel_nm=120.0,
            current_lap_dist_m=(SPEED_MS * seconds) % lap_m,
            indexed_distance_m=(SPEED_MS * seconds + 7.0) % lap_m,
            wheels=wheels,
            steer_torque_nm=60.0,
        )
        gauge = OutGaugePacket(
            time_ms=time_ms,
            car=car,
            flags=0xC000,
            gear=4,
            player_id=1,
            speed_ms=SPEED_MS * 1.02,
            rpm=4300.0,
            turbo_bar=0.0,
            eng_temp_c=0.0,
            fuel=0.5 - 1e-6 * i,
            oil_pressure_bar=0.0,
            oil_temp_c=0.0,
            dash_lights=0x0766,
            show_lights=0,
            throttle=0.4,
            brake=0.0,
            clutch=0.0,
            display1="",
            display2="",
        )
        samples.append(
            TelemetrySample(
                time_ms=time_ms,
                outsim=basic,
                outgauge=gauge,
                outsim2=extended,
                race_context=context,
            )
        )
    return samples


def write_capture(path: Path, count: int = 2000) -> Path:
    """Write a capture of the circle to ``path`` with the project's writer."""
    rows = write_csv_replay(path, circle_samples(count))
    assert rows == count
    return path


def pack_outsim2(sample: TelemetrySample) -> bytes:
    """The 280-byte OutSim datagram (``OutSim Opts 1ff``) LFS would send for ``sample``."""
    pkt = sample.outsim2
    assert pkt is not None and pkt.wheels is not None
    out = b"LFST" + struct.pack("<iI", 1, sample.time_ms)
    out += struct.pack(
        "<12f3i",
        *pkt.ang_vel,
        pkt.heading,
        pkt.pitch,
        pkt.roll,
        *pkt.accel,
        *pkt.vel,
        *(round(metres * 65536) for metres in pkt.pos),
    )
    out += struct.pack("<5f", pkt.throttle, pkt.brake, pkt.input_steer, pkt.clutch, pkt.handbrake)
    out += struct.pack(
        "<4B2f", pkt.gear, 0, 0, 0, pkt.engine_ang_vel_rads, pkt.max_torque_at_vel_nm
    )
    out += struct.pack("<2f", pkt.current_lap_dist_m, pkt.indexed_distance_m)
    for wheel in pkt.wheels:
        out += struct.pack(
            "<7f4B2f",
            wheel.susp_deflect_m,
            wheel.steer_rad,
            wheel.x_force_n,
            wheel.y_force_n,
            wheel.vertical_load_n,
            wheel.ang_vel_rads,
            wheel.lean_rel_road_rad,
            wheel.air_temp_c,
            wheel.slip_fraction_byte,
            wheel.touching,
            0,
            wheel.slip_ratio,
            wheel.tan_slip_angle,
        )
    out += struct.pack("<2f", pkt.steer_torque_nm, 0.0)
    assert len(out) == 280
    return out


def pack_outgauge(sample: TelemetrySample) -> bytes:
    """The 92-byte OutGauge datagram LFS would send for ``sample``."""
    og = sample.outgauge
    assert og is not None
    out = struct.pack("<I4sHBB", sample.time_ms, og.car.encode("latin-1"), og.flags, og.gear, 1)
    out += struct.pack(
        "<7f", og.speed_ms, og.rpm, og.turbo_bar, og.eng_temp_c, og.fuel, 0.0, og.oil_temp_c
    )
    out += struct.pack("<II3f", og.dash_lights, og.show_lights, og.throttle, og.brake, og.clutch)
    out += struct.pack("<16s16s", b"", b"")
    assert len(out) == 92
    return out
