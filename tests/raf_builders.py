"""Byte builders for synthetic LFS Replay Analyser Files (RAF version 2).

CI has no LFS and no real RAF, so the tests build their own files here.
The layout is written from the published format text
(https://www.lfs.net/programmer/raf), independently of the reader, so a
reader bug cannot hide behind a builder that shares its code. Every
offset below is the one of that text, with one documented exception: the
three force fields of a dynamic wheel block, whose printed offsets do not
follow the order of their rows (see ``WHEEL_FORCE_OFFSETS``).

Two levels:

* :func:`build_header` / :func:`build_block` place single values at
  explicit offsets, for tests about the layout itself;
* :func:`synthetic_lap` writes a whole, physically consistent lap (a car
  going round a circle with a varying speed) and returns the truth the
  reader must recover.
"""

from __future__ import annotations

import math
import os
import struct
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pytest

GRAVITY = 9.80665

HEADER_SIZE = 1024
BLOCK_SIZE = 192
WHEEL_BLOCK_OFFSET = 64
WHEEL_BLOCK_SIZE = 32
STATIC_WHEEL_OFFSET = 512
STATIC_WHEEL_SIZE = 128

# Order in which LFS 0.8 stores the wheels (seen in a real file; the format
# text does not state it): front left, front right, rear left, rear right.
LFS08_WHEEL_ORDER = ("FL", "FR", "RL", "RR")

# Where each wheel sits, relative to the car's reference point (m): X to
# the right, Y forwards.
WHEEL_POSITIONS = {
    "FL": (-0.70, 1.25, 0.15),
    "FR": (0.70, 1.25, 0.15),
    "RL": (-0.72, -1.15, 0.16),
    "RR": (0.72, -1.15, 0.16),
}

# Offsets of the force fields inside a dynamic wheel block.
#   "x_y_load": the order of the rows of the format text, which is the
#               order of ``struct OutSimWheel`` and what LFS 0.8 writes;
#   "load_x_y": the offsets exactly as the format text prints them.
WHEEL_FORCE_OFFSETS = {
    "x_y_load": {"x_force": 8, "y_force": 12, "vertical_load": 16},
    "load_x_y": {"vertical_load": 8, "x_force": 12, "y_force": 16},
}

# A real lap used for an extra sanity check when present. It is not part of
# the repository: tests that use it must skip without it.
_REAL_RAF = Path(
    os.environ.get(
        "LFS_RE_REAL_RAF", str(Path(__file__).resolve().parents[1] / "assets" / "BL1_LX4.raf")
    )
)


def real_raf() -> Path:
    """Path of the real RAF lap; skips the test when it is not there."""
    if _REAL_RAF.is_file():
        return _REAL_RAF
    pytest.skip(f"real RAF not available at {_REAL_RAF}")


def _text(buf: bytearray, offset: int, size: int, value: str) -> None:
    raw = value.encode("latin-1")[:size]
    buf[offset : offset + len(raw)] = raw


def build_header(
    *,
    num_blocks: int,
    update_interval_ms: int = 10,
    short_track: str = "BL1",
    track: str = "Blackwood",
    config: str = "GP TRACK",
    car: str = "XFG",
    player: str = "Tester",
    weather: str = "Clear Day",
    lfs_version: str = "0.8C",
    track_ruler_length_m: float = 1000.0,
    num_splits: int = 3,
    splits_ms: tuple[int, int, int, int] = (30000, 60000, 90000, 0),
    mass_kg: float = 1000.0,
    num_wheels: int = 4,
    wheel_order: tuple[str, ...] = LFS08_WHEEL_ORDER,
    wheel_positions: dict[str, tuple[float, float, float]] | None = None,
    raf_version: int = 2,
    header_size: int = HEADER_SIZE,
    block_size: int = BLOCK_SIZE,
    wheel_block_size: int = WHEEL_BLOCK_SIZE,
    wheel_block_offset: int = WHEEL_BLOCK_OFFSET,
) -> bytes:
    """Header block. ``wheel_order`` is the order of the wheels in the file."""
    positions = WHEEL_POSITIONS if wheel_positions is None else wheel_positions
    buf = bytearray(max(header_size, HEADER_SIZE))
    buf[0:6] = b"LFSRAF"
    buf[6] = 0  # game version: ignore
    buf[7] = 246  # game revision: ignore
    buf[8] = raf_version
    buf[9] = update_interval_ms
    struct.pack_into("<H", buf, 12, header_size)
    struct.pack_into("<H", buf, 14, block_size)
    struct.pack_into("<H", buf, 16, wheel_block_size)
    struct.pack_into("<H", buf, 18, wheel_block_offset)
    struct.pack_into("<i", buf, 20, num_blocks)
    _text(buf, 24, 4, short_track)
    struct.pack_into("<f", buf, 28, track_ruler_length_m)
    _text(buf, 32, 32, player)
    _text(buf, 64, 32, car)
    _text(buf, 96, 32, track)
    _text(buf, 128, 16, config)
    _text(buf, 144, 16, weather)
    _text(buf, 160, 8, lfs_version)
    buf[168] = 0  # player flags
    buf[169] = num_wheels
    buf[170] = 1  # HLVC legal
    buf[171] = num_splits
    struct.pack_into("<4i", buf, 172, *splits_ms)
    struct.pack_into("<f", buf, 188, mass_kg)
    struct.pack_into("<f", buf, 192, mass_kg * 0.9)  # sprung mass
    struct.pack_into("<f", buf, 196, 20000.0)  # R antiroll
    struct.pack_into("<f", buf, 200, 30000.0)  # F antiroll
    struct.pack_into("<f", buf, 204, 3.5)  # final drive
    buf[208] = 5  # forward gears
    struct.pack_into("<7f", buf, 212, 3.2, 2.1, 1.5, 1.2, 1.0, 0.0, 0.0)
    for slot, name in enumerate(wheel_order[:num_wheels]):
        off = STATIC_WHEEL_OFFSET + slot * STATIC_WHEEL_SIZE
        x, y, z = positions.get(name, (0.0, 0.0, 0.0))
        struct.pack_into("<6f", buf, off, x, y, z, 0.28, 0.20, 0.08)  # + radius, width, travel
        buf[off + 29] = 5  # tyre type: road normal
        struct.pack_into("<4f", buf, off + 32, 30000.0, 2600.0, 3800.0, 600.0)
    return bytes(buf)


def build_wheel(
    *,
    susp_deflect: float = 0.05,
    steer: float = 0.0,
    x_force: float = 0.0,
    y_force: float = 0.0,
    vertical_load: float = 2500.0,
    ang_vel: float = 100.0,
    lean: float = 0.0,
    air_temp: int = 25,
    slip_fraction: int = 50,
    layout: str = "x_y_load",
    size: int = WHEEL_BLOCK_SIZE,
) -> bytes:
    """One dynamic wheel block."""
    offsets = WHEEL_FORCE_OFFSETS[layout]
    buf = bytearray(size)
    struct.pack_into("<f", buf, 0, susp_deflect)
    struct.pack_into("<f", buf, 4, steer)
    struct.pack_into("<f", buf, offsets["x_force"], x_force)
    struct.pack_into("<f", buf, offsets["y_force"], y_force)
    struct.pack_into("<f", buf, offsets["vertical_load"], vertical_load)
    struct.pack_into("<f", buf, 20, ang_vel)
    struct.pack_into("<f", buf, 24, lean)
    buf[28] = air_temp
    buf[29] = slip_fraction
    return bytes(buf)


def build_block(
    *,
    throttle: float = 0.5,
    brake: float = 0.0,
    input_steer: float = 0.0,
    clutch: float = 0.0,
    handbrake: float = 0.0,
    gear: int = 3,
    lat_g20: int = 0,
    fwd_g20: int = 0,
    up_g20: int = 20,
    speed_ms: float = 40.0,
    car_distance_m: float = 0.0,
    pos_m: tuple[float, float, float] = (0.0, 0.0, 0.0),
    engine_rads: float = 500.0,
    index_distance_m: float = 0.0,
    right: tuple[float, float, float] = (1.0, 0.0, 0.0),
    forward: tuple[float, float, float] = (0.0, 1.0, 0.0),
    wheels: tuple[bytes, ...] | None = None,
    block_size: int = BLOCK_SIZE,
    wheel_block_offset: int = WHEEL_BLOCK_OFFSET,
) -> bytes:
    """One data block. ``wheels`` are dynamic wheel blocks in file order."""
    buf = bytearray(block_size)
    struct.pack_into("<f", buf, 0, throttle)
    struct.pack_into("<f", buf, 4, brake)
    struct.pack_into("<f", buf, 8, input_steer)
    struct.pack_into("<f", buf, 12, clutch)
    struct.pack_into("<f", buf, 16, handbrake)
    buf[20] = gear
    struct.pack_into("<b", buf, 21, lat_g20)
    struct.pack_into("<b", buf, 22, fwd_g20)
    struct.pack_into("<b", buf, 23, up_g20)
    struct.pack_into("<f", buf, 24, speed_ms)
    struct.pack_into("<f", buf, 28, car_distance_m)
    struct.pack_into("<3i", buf, 32, *(round(v * 65536) for v in pos_m))
    struct.pack_into("<f", buf, 44, engine_rads)
    struct.pack_into("<f", buf, 48, index_distance_m)
    struct.pack_into("<3h", buf, 52, *(round(v * 32767) for v in right))
    struct.pack_into("<3h", buf, 58, *(round(v * 32767) for v in forward))
    if wheels is None:
        wheels = tuple(build_wheel() for _ in range(4))
    offset = wheel_block_offset
    for wheel in wheels:
        buf[offset : offset + len(wheel)] = wheel
        offset += len(wheel)
    return bytes(buf)


def heading_vectors(heading: float) -> tuple[tuple[float, float, float], tuple[float, ...]]:
    """Right and forward vectors of a level car at ``heading`` (rad, a-c from +Y)."""
    right = (math.cos(heading), math.sin(heading), 0.0)
    forward = (-math.sin(heading), math.cos(heading), 0.0)
    return right, forward


# ---------------------------------------------------------------------------
# A whole synthetic lap
# ---------------------------------------------------------------------------


@dataclass
class SyntheticLap:
    """A RAF with the truth it was built from (one value per data block)."""

    data: bytes
    block_ms: float
    lap_time_ms: int
    ruler_m: float
    radius_m: float
    mass_kg: float
    car: str
    truth: dict[str, np.ndarray] = field(default_factory=dict)

    @property
    def num_blocks(self) -> int:
        return len(self.truth["time_s"])

    def write(self, path: Path) -> Path:
        path.write_bytes(self.data)
        return path


def _put(blocks: np.ndarray, offset: int, values: np.ndarray, fmt: str) -> None:
    """Store ``values`` (one row per block) at ``offset`` with element type ``fmt``."""
    raw = np.ascontiguousarray(values, dtype=np.dtype(fmt))
    width = raw.dtype.itemsize * (raw.shape[1] if raw.ndim == 2 else 1)
    blocks[:, offset : offset + width] = raw.view(np.uint8).reshape(blocks.shape[0], width)


def synthetic_lap(
    *,
    lap_time_s: float = 20.0,
    lat_accel_ms2: float = 8.0,
    speed_swing: float = 0.2,
    block_ms: float = 1.0,
    header_interval_ms: int = 10,
    finish_ruler_m: float = 7.0,
    mass_kg: float = 600.0,
    car: str = "XFG",
    short_track: str = "BL1",
    track: str = "Blackwood",
    player: str = "Tester",
    wheel_order: tuple[str, ...] = LFS08_WHEEL_ORDER,
    layout: str = "x_y_load",
    blocks_written: int | None = None,
    with_lap_time: bool = True,
    wheel_positions: dict[str, tuple[float, float, float]] | None = None,
) -> SyntheticLap:
    """One lap of a clockwise circle, finish line to finish line.

    The car goes round a circle (so the whole lap is one right-hander:
    lateral acceleration to the right, heading decreasing) at
    ``v(t) = v0 * (1 + speed_swing * sin(2 pi t / T))``, which makes it
    accelerate in the first and last quarter and brake in between while
    covering exactly one lap in ``lap_time_s``. The radius is chosen so
    that the lateral acceleration at ``v0`` is ``lat_accel_ms2``: whatever
    the lap time, the numbers stay those of a car. The road is level.

    * The ruler origin is ``finish_ruler_m`` before the finish line, as on
      real tracks, so ``index distance`` wraps inside the lap.
    * ``block_ms`` is the real time between blocks and
      ``header_interval_ms`` what the header claims (LFS 0.8: 1 and 10).
    * ``blocks_written`` cuts the file short (the header keeps announcing
      the whole lap).
    """
    period = lap_time_s
    radius_m = lat_accel_ms2 * period**2 / (4.0 * math.pi**2)
    ruler = 2.0 * math.pi * radius_m
    n_lap = round(lap_time_s * 1000.0 / block_ms)
    n = n_lap if blocks_written is None else min(blocks_written, n_lap)
    t = np.arange(n) * (block_ms / 1000.0)
    w = 2.0 * math.pi / period
    v0 = ruler / period
    speed_swing_ms = speed_swing * v0
    speed = v0 + speed_swing_ms * np.sin(w * t)
    a_long = speed_swing_ms * w * np.cos(w * t)
    travelled = v0 * t - speed_swing_ms / w * (np.cos(w * t) - 1.0)
    a_lat = speed**2 / radius_m  # to the right
    heading = math.pi / 2 - travelled / radius_m
    yaw_rate = -speed / radius_m
    right = np.column_stack([np.cos(heading), np.sin(heading), np.zeros(n)])
    forward = np.column_stack([-np.sin(heading), np.cos(heading), np.zeros(n)])
    # The centre of a right-hand bend is to the right of the car.
    pos = -radius_m * right
    pos[:, 2] = 2.5  # altitude

    wheelbase = 2.4
    track_w = 1.4
    cg_height = 0.4
    front_share = 0.45
    weight = mass_kg * GRAVITY
    d_long = mass_kg * a_long * cg_height / wheelbase  # front -> rear
    d_lat = mass_kg * a_lat * cg_height / track_w  # right -> left
    shares = {"FL": front_share / 2, "FR": front_share / 2}
    shares.update({"RL": (1 - front_share) / 2, "RR": (1 - front_share) / 2})
    loads = {
        "FL": weight * shares["FL"] - d_long / 2 + d_lat * front_share,
        "FR": weight * shares["FR"] - d_long / 2 - d_lat * front_share,
        "RL": weight * shares["RL"] + d_long / 2 + d_lat * (1 - front_share),
        "RR": weight * shares["RR"] + d_long / 2 - d_lat * (1 - front_share),
    }
    steer_front = -wheelbase / radius_m  # negative = to the right

    blocks = np.zeros((n, BLOCK_SIZE), dtype=np.uint8)
    throttle = np.clip(a_long / (speed_swing_ms * w), 0.0, 1.0)
    brake = np.clip(-a_long / (speed_swing_ms * w), 0.0, 1.0)
    _put(blocks, 0, throttle, "<f4")
    _put(blocks, 4, brake, "<f4")
    _put(blocks, 8, np.full(n, steer_front), "<f4")  # input steer
    _put(blocks, 12, np.zeros(n), "<f4")  # clutch
    _put(blocks, 16, np.zeros(n), "<f4")  # handbrake
    blocks[:, 20] = 4  # gear: third
    g20 = np.rint(np.column_stack([a_lat, a_long, np.full(n, GRAVITY)]) / GRAVITY * 20.0)
    _put(blocks, 21, g20, "i1")  # lateral, forward, upwards G * 20
    _put(blocks, 24, speed, "<f4")
    _put(blocks, 28, travelled, "<f4")  # car distance
    _put(blocks, 32, np.rint(pos * 65536.0), "<i4")
    _put(blocks, 44, speed * 20.0, "<f4")  # engine speed, rad/s
    _put(blocks, 48, (finish_ruler_m + travelled) % ruler, "<f4")  # index distance
    _put(blocks, 52, np.rint(right * 32767.0), "<i2")
    _put(blocks, 58, np.rint(forward * 32767.0), "<i2")
    offsets = WHEEL_FORCE_OFFSETS[layout]
    for slot, name in enumerate(wheel_order):
        base = WHEEL_BLOCK_OFFSET + slot * WHEEL_BLOCK_SIZE
        is_front = name.startswith("F")
        # Lateral force in proportion to the load; drive on the rear axle,
        # braking on all four.
        x_force = mass_kg * a_lat * loads[name] / weight
        drive = np.where(a_long > 0, 0.0 if is_front else 0.5, shares[name])
        y_force = mass_kg * a_long * drive
        _put(blocks, base + 0, 0.04 + loads[name] / 60000.0, "<f4")  # suspension deflect
        _put(blocks, base + 4, np.full(n, steer_front if is_front else 0.0), "<f4")
        _put(blocks, base + offsets["x_force"], x_force, "<f4")
        _put(blocks, base + offsets["y_force"], y_force, "<f4")
        _put(blocks, base + offsets["vertical_load"], loads[name], "<f4")
        _put(blocks, base + 20, speed / 0.28, "<f4")  # angular velocity
        _put(blocks, base + 24, np.full(n, -0.02 if name.endswith("L") else 0.02), "<f4")
        blocks[:, base + 28] = 25  # air temperature
        blocks[:, base + 29] = 255 if name == "FL" else 51  # slip fraction byte

    lap_time_ms = round(lap_time_s * 1000.0)
    header = build_header(
        num_blocks=n_lap,
        update_interval_ms=header_interval_ms,
        short_track=short_track,
        track=track,
        car=car,
        player=player,
        track_ruler_length_m=ruler,
        num_splits=3 if with_lap_time else 0,
        splits_ms=(lap_time_ms // 3, 2 * lap_time_ms // 3, lap_time_ms, 0)
        if with_lap_time
        else (0, 0, 0, 0),
        mass_kg=mass_kg,
        wheel_order=wheel_order,
        wheel_positions=wheel_positions,
    )
    truth = {
        "time_s": t,
        "speed": speed,
        "a_long": a_long,
        "a_lat": a_lat,
        "heading": heading,
        "yaw_rate": yaw_rate,
        "travelled": travelled,
        "ruler": (finish_ruler_m + travelled) % ruler,
        "pos": pos,
        "steer_front": np.full(n, steer_front),
        **{f"load_{name}": loads[name] for name in loads},
    }
    return SyntheticLap(
        data=header + blocks.tobytes(),
        block_ms=block_ms,
        lap_time_ms=lap_time_ms,
        ruler_m=ruler,
        radius_m=radius_m,
        mass_kg=mass_kg,
        car=car,
        truth=truth,
    )
